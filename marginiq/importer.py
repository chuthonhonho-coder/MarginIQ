"""Import/Profile service: signature check, workbook inspection, header candidates, lineage, no execution of formulas/macros."""
from __future__ import annotations
import csv, hashlib, io, re, zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from openpyxl import load_workbook

from .messages import UserMessage, new_error_id

MAX_UNCOMPRESSED = 300 * 1024 * 1024

_PII_HEADER_RE = re.compile(
    r"(recipient|buyer|customer|phone|tel|mobile|email|address|street|ward|district|province|"
    r"người nhận|khách hàng|sđt|điện thoại|địa chỉ|họ tên|tên người)",
    re.I,
)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[\d\s\-\(\)]{8,15}$")


@dataclass
class SheetInfo:
    name: str
    visible: bool
    n_rows: int
    n_cols: int
    header_candidates: list = field(default_factory=list)   # 1-based row numbers

    @property
    def header_ambiguous(self) -> bool:
        return len(self.header_candidates) != 1


@dataclass
class FileInspection:
    file_name: str
    file_hash: str
    kind: Optional[str]
    status: str                                   # PASS | WARNING | BLOCKED
    sheets: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    message: Optional[UserMessage] = None
    detected_encoding: Optional[str] = None
    detected_delimiter: Optional[str] = None


@dataclass
class Table:
    headers: list
    rows: list                                    # dicts: header -> raw value (+ "__row__")
    sheet: str
    file_hash: str


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _blocked(name, h, why):
    return FileInspection(name, h, None, "BLOCKED", message=UserMessage(
        "Không đọc được tệp này", why, "Xuất lại tệp từ Seller Center ở định dạng .xlsx hoặc .csv.", "FILE-01 / " + new_error_id()))


def _is_textlike(v) -> bool:
    if v is None or str(v).strip() == "":
        return False
    if isinstance(v, (int, float)):
        return False
    try:
        float(str(v).replace(",", ""))
        return False
    except ValueError:
        return True


def _header_candidates(rows: list, limit: int = 15) -> list:
    out = []
    for i, row in enumerate(rows[:limit], start=1):
        cells = [c for c in row if c is not None and str(c).strip() != ""]
        if len(cells) >= 3 and all(_is_textlike(c) for c in cells) and len({str(c).strip() for c in cells}) == len(cells):
            out.append(i)
    return out


def sniff_kind(path) -> Optional[str]:
    """Extension AND signature must agree (FILE-01)."""
    p = Path(path)
    ext = p.suffix.lower()
    with open(p, "rb") as f:
        head = f.read(4096)
    is_zip = head[:2] == b"PK"
    if ext == ".xlsx":
        return "xlsx" if is_zip else None
    if ext == ".csv":
        return "csv" if (not is_zip and b"\x00" not in head) else None
    return None


def _read_csv_raw(p, limit=None, encoding=None, delimiter=None, return_meta=False):
    raw = Path(p).read_bytes()
    text = None
    used_enc = None
    for enc in ([encoding] if encoding else ["utf-8-sig", "utf-8", "cp1258", "cp1252"]):
        try:
            text = raw.decode(enc)
            used_enc = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("encoding_ambiguous")
    used_delim = delimiter
    if used_delim is None:
        try:
            used_delim = csv.Sniffer().sniff(text[:4096], delimiters=",;\t").delimiter
        except csv.Error:
            raise ValueError("delimiter_ambiguous")
    out = []
    for i, row in enumerate(csv.reader(io.StringIO(text), delimiter=used_delim)):
        out.append(row)
        if limit and i + 1 >= limit:
            break
    return (out, used_enc, used_delim) if return_meta else out


def inspect_file(path, encoding=None, delimiter=None) -> FileInspection:
    p = Path(path)
    h = sha256_file(p)
    kind = sniff_kind(p)
    if kind is None:
        return _blocked(p.name, h, "Phần mở rộng và nội dung tệp không khớp hoặc tệp bị hỏng.")
    if kind == "csv":
        try:
            rows, used_enc, used_delim = _read_csv_raw(p, limit=40, encoding=encoding, delimiter=delimiter, return_meta=True)
        except ValueError as ex:
            code = str(ex)
            why = ("Không nhận diện được bảng mã ký tự CSV (hãy chọn Encoding thủ công)."
                   if code == "encoding_ambiguous" else
                   "Không nhận diện được dấu phân cách cột CSV (hãy chọn Delimiter thủ công).")
            return FileInspection(p.name, h, kind, "BLOCKED", message=UserMessage(
                "Không đọc được cấu trúc tệp CSV", why, "Chọn lại Bảng mã ký tự (Encoding) hoặc Dấu phân cách cột (Delimiter) ở phía trên.", "FILE-02 / " + new_error_id()))
        n = len(rows)
        info = SheetInfo("csv", True, n, max((len(r) for r in rows), default=0), _header_candidates(rows))
        return FileInspection(p.name, h, kind, "PASS" if not info.header_ambiguous else "WARNING", [info],
                              detected_encoding=used_enc, detected_delimiter=used_delim)
    try:
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            if "xl/workbook.xml" not in names:
                return _blocked(p.name, h, "Không phải workbook Excel hợp lệ.")
            if sum(i.file_size for i in z.infolist()) > MAX_UNCOMPRESSED:
                return _blocked(p.name, h, "Tệp giải nén quá lớn.")
        warnings = []
        if any(n.lower().endswith("vbaproject.bin") for n in names):
            warnings.append("Workbook chứa macro; macro không bao giờ được thực thi.")
        if any(n.startswith("xl/externalLinks/") for n in names):
            warnings.append("Workbook có liên kết ngoài; liên kết ngoài không được nạp.")
        wb = load_workbook(p, read_only=True, data_only=True)
        sheets = []
        for ws in wb.worksheets:
            sample = [list(r) for r in ws.iter_rows(min_row=1, max_row=40, values_only=True)]
            sheets.append(SheetInfo(ws.title, ws.sheet_state == "visible", ws.max_row or len(sample),
                                    ws.max_column or 0, _header_candidates(sample)))
        wb.close()
        wbf = load_workbook(p, read_only=True, data_only=False)
        if any(isinstance(c, str) and c.startswith("=") for ws in wbf.worksheets
               for r in ws.iter_rows(min_row=1, max_row=200, values_only=True) for c in r):
            warnings.append("Có ô công thức; chỉ dùng giá trị đã lưu (cached), không thực thi công thức.")
        wbf.close()
    except Exception:
        return _blocked(p.name, h, "Workbook không đọc được.")
    status = "WARNING" if warnings or any(s.header_ambiguous for s in sheets) else "PASS"
    return FileInspection(p.name, h, kind, status, sheets, warnings)


def _mask_pii_cell(val, col_is_pii: bool):
    if val is None or str(val).strip() == "":
        return val
    s = str(val).strip()
    if col_is_pii or _EMAIL_RE.match(s) or (_PHONE_RE.match(s) and len(re.sub(r"\D", "", s)) >= 9):
        return "***"
    return val


def top_rows(path, sheet: Optional[str] = None, limit: int = 15, encoding=None, delimiter=None) -> list:
    """Return top raw rows with PII columns/cells masked for safe preview (DQ-05)."""
    p = Path(path)
    kind = sniff_kind(p)
    if kind == "csv":
        grid = _read_csv_raw(p, limit=limit, encoding=encoding, delimiter=delimiter)
    elif kind == "xlsx":
        wb = load_workbook(p, read_only=True, data_only=True)
        ws = wb[sheet] if sheet and sheet in wb.sheetnames else wb.worksheets[0]
        grid = [list(r) for r in ws.iter_rows(min_row=1, max_row=limit, values_only=True)]
        wb.close()
    else:
        return []
    if not grid:
        return []
    max_c = max((len(r) for r in grid), default=0)
    pii_cols = set()
    for r in grid[:5]:
        for idx, cell in enumerate(r):
            if cell is not None and _PII_HEADER_RE.search(str(cell)):
                pii_cols.add(idx)
    masked = []
    for r in grid[:limit]:
        padded = list(r) + [None] * (max_c - len(r))
        masked.append([_mask_pii_cell(v, idx in pii_cols) for idx, v in enumerate(padded)])
    return masked


def read_table(path, sheet: Optional[str], header_row: int, encoding=None, delimiter=None) -> Table:
    """header_row is 1-based and must be user/profile-confirmed. Raw values are preserved; source row kept."""
    p = Path(path)
    h = sha256_file(p)
    kind = sniff_kind(p)
    if kind == "csv":
        grid = _read_csv_raw(p, encoding=encoding, delimiter=delimiter)
        sheet = "csv"
    elif kind == "xlsx":
        wb = load_workbook(p, read_only=True, data_only=True)
        grid = [list(r) for r in wb[sheet].iter_rows(values_only=True)]
        wb.close()
    else:
        raise ValueError("unsupported_file")
    if header_row < 1 or header_row > len(grid):
        raise ValueError("invalid_header_row")
    headers = [str(c).strip() if c is not None else "" for c in grid[header_row - 1]]
    non_empty = [x for x in headers if x]
    if len(set(non_empty)) != len(non_empty):
        raise ValueError("duplicate_headers")               # FILE-02 -> NEEDS_REVIEW
    rows = []
    for idx, r in enumerate(grid[header_row:], start=header_row + 1):
        if all(c is None or str(c).strip() == "" for c in r):
            continue
        d = {hd: (r[i] if i < len(r) else None) for i, hd in enumerate(headers) if hd}
        d["__row__"] = idx
        rows.append(d)
    return Table([x for x in headers if x], rows, sheet, h)