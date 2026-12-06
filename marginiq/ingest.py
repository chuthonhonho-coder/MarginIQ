"""Raw table + confirmed mapping -> normalized facts for one role. Missing != 0; ambiguity -> issue; nothing is guessed silently.
Row-level problems are scoped (affected row/SKU only); file-level problems block only this import."""
from __future__ import annotations
import hashlib, re
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal as D
from typing import Optional

from .mapping import Mapping, validate_mapping
from .parsing import parse_date, parse_decimal, parse_id
from .roles import labels, spec
from .validation import Issue

_SUMMARY_FEE_RE = re.compile(r"(total|tổng|tong|payout|settlement|quyết toán|quyet toan|net\s*amount)", re.I)


def is_summary_fee_label(label: str) -> bool:
    return bool(_SUMMARY_FEE_RE.search(label or ""))


@dataclass
class RowError:
    source_file: str
    sheet: str
    source_row: int
    source_column: str
    canonical_field: str
    raw_value: str
    expected_type: str
    error_category: str
    actual_result: str
    why_it_matters: str
    what_to_do: str
    fix_target: str  # "mapping" | "source_file" | "both"
    status: str      # "WARNING" | "NEEDS_REVIEW" | "BLOCKED"
    row_context: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "source_file": self.source_file,
            "sheet": self.sheet,
            "source_row": self.source_row,
            "source_column": self.source_column,
            "canonical_field": self.canonical_field,
            "raw_value": self.raw_value,
            "expected_type": self.expected_type,
            "error_category": self.error_category,
            "actual_result": self.actual_result,
            "why_it_matters": self.why_it_matters,
            "what_to_do": self.what_to_do,
            "fix_target": self.fix_target,
            "status": self.status,
            "row_context": self.row_context,
        }


class _Collector:
    def __init__(self, table=None, file_name: str = "", role: str = ""):
        self.g = defaultdict(list)
        self.row_errors: list[RowError] = []
        self.table = table
        self.file_name = file_name
        self.role = role
        self._field_labels = labels(role) if role else {}

    def add(
        self,
        rule,
        status,
        scope,
        detail,
        ref=None,
        *,
        row_obj: dict | None = None,
        field_key: str = "",
        src_col: str = "",
        expected_type: str = "",
        category: str = "",
        why: str = "",
        action: str = "",
        fix_target: str = "source_file",
    ):
        self.g[(rule, status, scope, detail)].append(ref)
        if row_obj is not None:
            row_num = int(row_obj.get("__row__", 0))
            clean_ctx = {k: ("" if v is None else str(v)) for k, v in row_obj.items() if not str(k).startswith("__")}
            raw_val = "" if not src_col else str(row_obj.get(src_col, "") or "")
            canon_lbl = self._field_labels.get(field_key, field_key) or "—"
            self.row_errors.append(
                RowError(
                    source_file=self.file_name or "(uploaded file)",
                    sheet=getattr(self.table, "sheet", "") or "Sheet1",
                    source_row=row_num,
                    source_column=src_col or "—",
                    canonical_field=canon_lbl,
                    raw_value=raw_val if raw_val != "" else "(trống)",
                    expected_type=expected_type or "Giá trị hợp lệ",
                    error_category=category or f"[{rule}] Lỗi dữ liệu dòng",
                    actual_result=detail,
                    why_it_matters=why or "Dòng hoặc SKU bị ảnh hưởng sẽ bị khóa khỏi kết quả tổng hợp để tránh sai lệch lợi nhuận.",
                    what_to_do=action or "Kiểm tra lại giá trị tại dòng nguồn hoặc chỉnh lại cột ánh xạ ở Bước 3.",
                    fix_target=fix_target,
                    status=status,
                    row_context=clean_ctx,
                )
            )

    def issues(self):
        return [
            Issue(r, st, sc, f"{d} ({len(refs)} dòng)" if len(refs) > 1 else d, tuple(x for x in refs[:10] if x))
            for (r, st, sc, d), refs in self.g.items()
        ]


@dataclass
class IngestResult:
    facts: list = field(default_factory=list)        # (kind, key, body)
    issues: list = field(default_factory=list)
    row_errors: list = field(default_factory=list)
    n_rows: int = 0
    blocked: bool = False
    reconciliation_status: str = "RECONCILED"        # "RECONCILED" | "PARTIAL_SCOPED" | "STAGED_BLOCKED"
    summary_text: str = ""
    stats: dict = field(default_factory=dict)


def slug(s) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(s).strip().lower()).strip("_") or "generic"


def satisfied(m: Mapping) -> set:
    return {"currency"} if m.params.get("fixed_currency") else set()


def distinct_values(table, header: str, limit=200) -> list:
    vals = []
    for r in table.rows:
        v = r.get(header)
        if v is not None and str(v).strip() != "" and str(v).strip() not in vals:
            vals.append(str(v).strip())
        if len(vals) >= limit:
            break
    return vals


def preflight_column_check(table, role: str, m: Mapping, sample_limit: int = 30) -> list[dict]:
    """Kiểm tra nhanh kiểu dữ liệu và ngữ nghĩa cơ bản trên mẫu dòng trước khi qua bước đối soát."""
    warnings: list[dict] = []
    rows = (table.rows or [])[:sample_limit]
    if not rows:
        return warnings

    a, p = m.assignments, m.params
    loc = p.get("locale")
    lab = labels(role)

    # 1. Kiểm tra các trường kiểu Số / Tiền tệ / Số lượng
    numeric_fields = [
        f for f in ("quantity", "approved_revenue", "canceled_quantity", "fee_amount", "unit_cost", "chargeable_weight")
        if f in a
    ]
    for f in numeric_fields:
        col = a[f]
        non_empty = [r.get(col) for r in rows if r.get(col) not in (None, "")]
        if not non_empty:
            continue
        bad = sum(1 for v in non_empty if parse_decimal(v, loc).issue is not None)
        ratio = bad / len(non_empty)
        sample_ex = ", ".join(repr(str(v)) for v in non_empty[:2])
        if ratio >= 0.5:
            warnings.append({
                "severity": "BLOCKED_SCOPE",
                "field_key": f,
                "column": col,
                "message": (
                    f"Trường <b>{lab.get(f, f)}</b> đang ánh xạ tới cột <code>{col}</code> (mẫu: {sample_ex}) "
                    f"nhưng có <b>{bad}/{len(non_empty)}</b> dòng không phải giá trị số hợp lệ."
                ),
            })
        elif bad > 0:
            warnings.append({
                "severity": "WARNING",
                "field_key": f,
                "column": col,
                "message": (
                    f"Trường <b>{lab.get(f, f)}</b> (cột <code>{col}</code>) có {bad}/{len(non_empty)} dòng mẫu "
                    f"sai định dạng số (kiểm tra dấu thập phân hoặc ký tự lạ)."
                ),
            })

    # 2. Kiểm tra các trường kiểu Ngày / Giờ
    date_fields = [f for f in ("order_created_at", "event_at", "effective_date") if f in a]
    for f in date_fields:
        col = a[f]
        non_empty = [r.get(col) for r in rows if r.get(col) not in (None, "")]
        if not non_empty:
            continue
        bad = 0
        for v in non_empty:
            dt = parse_date(v, p.get("date_format") or None, p.get("unix_unit"))
            if dt.issue is not None or dt.value is None:
                bad += 1
        ratio = bad / len(non_empty)
        sample_ex = ", ".join(repr(str(v)) for v in non_empty[:2])
        if ratio >= 0.5:
            warnings.append({
                "severity": "BLOCKED_SCOPE",
                "field_key": f,
                "column": col,
                "message": (
                    f"Trường <b>{lab.get(f, f)}</b> đang ánh xạ tới cột <code>{col}</code> (mẫu: {sample_ex}) "
                    f"nhưng có <b>{bad}/{len(non_empty)}</b> dòng không đọc được ngày tháng (hãy chọn đúng cột ngày hoặc đổi định dạng ngày)."
                ),
            })
        elif bad > 0:
            warnings.append({
                "severity": "WARNING",
                "field_key": f,
                "column": col,
                "message": (
                    f"Trường <b>{lab.get(f, f)}</b> (cột <code>{col}</code>) có {bad}/{len(non_empty)} dòng mẫu "
                    f"lỗi định dạng ngày tháng."
                ),
            })

    return warnings


def process(
    table,
    role: str,
    m: Mapping,
    platform: str,
    shop: str,
    period: tuple | None = None,
    file_name: str = "",
) -> IngestResult:
    res = IngestResult(n_rows=len(table.rows))
    if role == "EXCLUDED":
        res.blocked = True
        res.reconciliation_status = "STAGED_BLOCKED"
        res.summary_text = "Nhóm EXCLUDED-07 chỉ dùng đối chiếu tham chiếu, không nhập làm dữ liệu tính lợi nhuận SKU."
        res.issues = [Issue("EXCLUDED-07", "BLOCKED", "file", res.summary_text)]
        return res

    bad = [i for i in validate_mapping(m, spec(role), satisfied(m)) if i[1] in ("BLOCKED", "NEEDS_REVIEW")]
    if role == "FEE_EVENTS" and m.params.get("fee_layout") == "wide":
        bad = [i for i in bad if i[2] != "fee_type" and i[2] != "fee_amount"]
        if not m.params.get("fee_columns"):
            bad.append(("MAP-CON-01", "NEEDS_REVIEW", "fee_amount", "Chưa chọn các cột phí"))
    if role == "RETURN_EVENTS" and not ({"platform_sku_id", "order_line_id"} & set(m.assignments)):
        bad.append(("MAP-CON-01", "NEEDS_REVIEW", "platform_sku_id", "Cần SKU ID hoặc Order line ID để gắn hàng trả về SKU"))
    if bad:
        res.blocked = True
        res.reconciliation_status = "STAGED_BLOCKED"
        res.issues = [Issue(i[0], i[1], "file", f"{i[2]}: {i[3]}") for i in bad]
        res.summary_text = f"Ánh xạ cột chưa hợp lệ ({len(bad)} lỗi cấu hình). Vui lòng quay lại Bước 3 để bổ sung."
        return res

    col = _Collector(table=table, file_name=file_name, role=role)
    {
        "SALES_LINES": lambda: _sales(table, m, platform, shop, res, col, period=period),
        "FEE_EVENTS": lambda: _fees(table, m, platform, shop, res, col),
        "RETURN_EVENTS": lambda: _returns(table, m, platform, shop, res, col),
        "SHIPPING_EVENTS": lambda: _shipping(table, m, platform, shop, res, col),
        "COST_CATALOG": lambda: _catalog(table, m, platform, shop, res, col),
    }[role]()

    res.issues = col.issues()
    res.row_errors = col.row_errors

    blocked_rows = {e.source_row for e in res.row_errors if e.status == "BLOCKED"}
    review_rows = {e.source_row for e in res.row_errors if e.status == "NEEDS_REVIEW"} - blocked_rows
    warn_rows = {e.source_row for e in res.row_errors if e.status == "WARNING"} - blocked_rows - review_rows

    res.stats["facts"] = len(res.facts)
    res.stats["valid_rows"] = len(res.facts)
    res.stats["blocked_rows"] = len(blocked_rows)
    res.stats["review_rows"] = len(review_rows)
    res.stats["warning_rows"] = len(warn_rows)

    if not res.facts:
        res.blocked = True
        res.reconciliation_status = "STAGED_BLOCKED"
        res.issues.append(Issue("VAL-IMPORT-01", "BLOCKED", "file", "Không có dòng hợp lệ nào để nhập"))
        res.summary_text = "Không có bản ghi hợp lệ nào sau khi đối soát. Hệ thống chặn lưu nguồn này."
    elif blocked_rows or review_rows:
        res.reconciliation_status = "PARTIAL_SCOPED"
        res.summary_text = (
            f"Có {len(res.facts)} bản ghi hợp lệ sẵn sàng lưu; "
            f"{len(blocked_rows)} dòng bị loại và {len(review_rows)} dòng cần rà soát sẽ bị khóa phạm vi (không tự suy diễn về 0)."
        )
    else:
        res.reconciliation_status = "RECONCILED"
        res.summary_text = f"Toàn bộ {len(res.facts)} bản ghi hợp lệ đã vượt qua kiểm tra đối soát và sẵn sàng lưu vào không gian phân tích."

    return res


def _get(r, a, f):
    return r.get(a[f]) if f in a else None


def _currency(r, a, p):
    if "currency" in a:
        v = r.get(a["currency"])
        return str(v).strip().upper() if v is not None and str(v).strip() else None
    return (p.get("fixed_currency") or "").strip().upper() or None


def _src(table, r):
    return f"{table.file_hash[:8]}:{table.sheet}:{r['__row__']}"


def _sales(table, m, platform, shop, res, col, period=None):
    a, p = m.assignments, m.params
    loc, seen = p.get("locale"), {}
    qty_mode = p.get("quantity_mode", "NET_EFFECTIVE")
    status_map = p.get("status_map") or {}
    p_start, p_end = period if period and len(period) == 2 else (None, None)

    order_skus = defaultdict(set)
    parsed_rows = []
    for r in table.rows:
        src = _src(table, r)
        sku, oid = parse_id(_get(r, a, "platform_sku_id")), parse_id(_get(r, a, "order_id"))
        if sku.value is None or oid.value is None:
            miss_f = "platform_sku_id" if sku.value is None else "order_id"
            col.add(
                "VAL-MAP-01", "BLOCKED", "sku", "Dòng thiếu SKU hoặc Order ID bị loại", src,
                row_obj=r, field_key=miss_f, src_col=a.get(miss_f, ""),
                expected_type="Mã định danh không rỗng", category="Thiếu định danh bắt buộc (VAL-MAP-01)",
                why="Không thể gắn doanh thu về đúng đơn hàng hoặc SKU nên bản ghi bị loại.",
                action="Bổ sung mã SKU / Order ID trong tệp nguồn hoặc kiểm tra lại cột ánh xạ.",
                fix_target="both",
            )
            continue
        order_skus[oid.value].add(sku.value)
        parsed_rows.append((r, src, sku, oid))

    for r, src, sku, oid in parsed_rows:
        lid = parse_id(_get(r, a, "order_line_id")).value
        pk = parse_id(_get(r, a, "package_id")).value
        qty, rev = parse_decimal(_get(r, a, "quantity"), loc), parse_decimal(_get(r, a, "approved_revenue"), loc)
        c_qty = parse_decimal(_get(r, a, "canceled_quantity"), loc) if "canceled_quantity" in a else None
        raw_dt = _get(r, a, "order_created_at")
        dt = parse_date(raw_dt, p.get("date_format") or None, p.get("unix_unit"))

        date_issue = dt.issue
        if date_issue is None and dt.value is None and raw_dt is not None and str(raw_dt).strip() != "":
            date_issue = "Ngày không đọc được"
        if date_issue:
            col.add(
                "DQ-06", "NEEDS_REVIEW", "sku", f"order_created_at: {date_issue}", src,
                row_obj=r, field_key="order_created_at", src_col=a.get("order_created_at", ""),
                expected_type="Ngày giờ hợp lệ", category="Lỗi định dạng ngày tháng (DQ-06)",
                why="Không xác định được ngày phát sinh đơn nên không thể lọc đúng kỳ phân tích.",
                action="Chọn lại định dạng ngày ở Bước 3 hoặc chuẩn hóa cột ngày trong tệp nguồn.",
                fix_target="both",
            )
        elif dt.value is not None and p_start and p_end:
            d_only = dt.value.date() if hasattr(dt.value, "date") else dt.value
            if d_only < p_start or d_only > p_end:
                col.add(
                    "PER-02", "WARNING", "sku", f"Ngày đơn ({d_only}) nằm ngoài kỳ báo cáo đã khai báo ({p_start} → {p_end})", src,
                    row_obj=r, field_key="order_created_at", src_col=a.get("order_created_at", ""),
                    expected_type=f"Từ {p_start} đến {p_end}", category="Ngoài kỳ phân tích (PER-02)",
                    why="Bản ghi ngoài kỳ sẽ không được tính vào tổng hợp của kỳ đang chọn.",
                    action="Kiểm tra lại khoảng ngày khai báo ở Bước 1 nếu tệp bao gồm nhiều tháng.",
                    fix_target="source_file",
                )

        for nm, x in (("platform_sku_id", sku), ("order_id", oid), ("quantity", qty), ("approved_revenue", rev)):
            if x.issue:
                col.add(
                    "DQ-06", "NEEDS_REVIEW", "sku", f"{nm}: {x.issue}", src,
                    row_obj=r, field_key=nm, src_col=a.get(nm, ""),
                    expected_type="Số/mã hợp lệ", category="Lỗi kiểu dữ liệu (DQ-06)",
                    why="Giá trị lỗi được giữ là Missing (không tự đổi thành 0), khiến SKU bị đánh dấu INCOMPLETE.",
                    action="Kiểm tra dấu phân cách thập phân (1,234.5 vs 1.234,5) hoặc sửa giá trị gốc.",
                    fix_target="both",
                )
        if c_qty and c_qty.issue:
            col.add(
                "DQ-06", "NEEDS_REVIEW", "sku", f"canceled_quantity: {c_qty.issue}", src,
                row_obj=r, field_key="canceled_quantity", src_col=a.get("canceled_quantity", ""),
                expected_type="Số lượng hủy hợp lệ", category="Lỗi kiểu dữ liệu (DQ-06)",
                why="Không xác định được số lượng hủy thực tế của dòng hàng.",
                action="Sửa giá trị số lượng hủy trong tệp nguồn.",
            )

        raw_line_st = str(_get(r, a, "line_status") or "").strip() if "line_status" in a else ""
        raw_ord_st = str(_get(r, a, "order_status") or "").strip() if "order_status" in a else ""
        line_st = status_map.get(raw_line_st) if raw_line_st else None
        ord_st = status_map.get(raw_ord_st) if raw_ord_st else None

        if raw_line_st and line_st in (None, "UNKNOWN"):
            col.add("STAT-CLASS", "WARNING", "sku", f"Trạng thái dòng '{raw_line_st}' chưa phân loại", src,
                    row_obj=r, field_key="line_status", src_col=a.get("line_status", ""),
                    category="Trạng thái đơn/dòng chưa phân loại")
        if raw_ord_st and ord_st in (None, "UNKNOWN"):
            col.add("STAT-CLASS", "WARNING", "sku", f"Trạng thái đơn '{raw_ord_st}' chưa phân loại", src,
                    row_obj=r, field_key="order_status", src_col=a.get("order_status", ""),
                    category="Trạng thái đơn/dòng chưa phân loại")

        eff_qty = qty.value
        eff_rev = rev.value
        cancel_ambiguous = None

        if line_st == "CANCELED":
            eff_qty = D(0)
            eff_rev = D(0)
        elif ord_st == "CANCELED":
            if len(order_skus[oid.value]) <= 1:
                eff_qty = D(0)
                eff_rev = D(0)
            elif c_qty is None or c_qty.value is None:
                cancel_ambiguous = "Đơn nhiều SKU có trạng thái hủy ở cấp đơn nhưng thiếu trạng thái/số lượng hủy từng dòng (FIELD-09)."
                col.add(
                    "FIELD-09", "NEEDS_REVIEW", "sku", cancel_ambiguous, src,
                    row_obj=r, field_key="order_status", src_col=a.get("order_status", ""),
                    category="Mơ hồ hủy đơn nhiều SKU (FIELD-09)",
                    why="Không rõ dòng SKU này bị hủy toàn bộ hay một phần nên không tự trừ doanh thu.",
                    action="Bổ sung cột trạng thái từng dòng hoặc số lượng hủy từng dòng.",
                )

        if cancel_ambiguous is None and eff_qty is not None and c_qty is not None and c_qty.value is not None:
            if c_qty.value < 0:
                col.add("DQ-08", "NEEDS_REVIEW", "sku", "Số lượng hủy âm", src,
                        row_obj=r, field_key="canceled_quantity", src_col=a.get("canceled_quantity", ""),
                        category="Giá trị âm bất thường (DQ-08)")
            elif qty_mode == "ORDERED_GROSS":
                if c_qty.value > eff_qty:
                    cancel_ambiguous = "Số lượng hủy lớn hơn số lượng đặt hàng."
                    col.add("DQ-08", "NEEDS_REVIEW", "sku", cancel_ambiguous, src,
                            row_obj=r, field_key="canceled_quantity", src_col=a.get("canceled_quantity", ""),
                            category="Mâu thuẫn số lượng hủy (DQ-08)")
                else:
                    eff_qty = eff_qty - c_qty.value

        if eff_qty is not None and eff_qty < 0:
            col.add("DQ-08", "NEEDS_REVIEW", "sku", "Số lượng âm", src,
                    row_obj=r, field_key="quantity", src_col=a.get("quantity", ""),
                    category="Giá trị âm bất thường (DQ-08)")

        cur = _currency(r, a, p)
        body = dict(
            platform=platform, shop_id=shop, order_id=oid.value, platform_sku_id=sku.value, order_line_id=lid, package_id=pk,
            quantity=None if eff_qty is None else str(eff_qty),
            approved_revenue=None if eff_rev is None else str(eff_rev),
            currency=cur, revenue_net_of_refund=False,
            ordered_at=dt.value.isoformat() if dt.value else None,
            date_issue=date_issue,
            cancel_ambiguous=cancel_ambiguous,
            source=src,
            name=(str(_get(r, a, "product_name")).strip() if _get(r, a, "product_name") not in (None, "") else None),
        )
        key = f"{platform}|{shop}|{oid.value}|{lid or sku.value}"
        sig = (body["quantity"], body["approved_revenue"], cur)
        if key in seen:
            is_diff = seen[key] != sig
            col.add(
                "DQ-02", "NEEDS_REVIEW" if is_diff else "WARNING", "sku",
                "Trùng khóa đơn/dòng với giá trị KHÁC nhau" if is_diff else "Trùng khóa đơn/dòng, giá trị giống nhau (sẽ giữ một)", src,
                row_obj=r, field_key="order_id", src_col=a.get("order_id", ""),
                category="Trùng lặp bản ghi (DQ-02)",
                why="Tránh cộng trùng doanh thu nhiều lần cho cùng một dòng đơn hàng." if not is_diff else "Cùng mã đơn/SKU nhưng số liệu khác nhau gây mơ hồ tính toán.",
                action="Xóa dòng trùng hoặc kiểm tra lại mã dòng đơn hàng (order_line_id).",
            )
        seen[key] = sig
        res.facts.append(("sale", key, body))


def _fee_class(p, raw):
    fmap = p.get("fee_type_map") or {}
    if raw in fmap:
        e = fmap[raw] or {}
        return e.get("event_type", "FEE"), e.get("party", "UNKNOWN"), (e.get("component") or slug(raw))
    if is_summary_fee_label(raw):
        return "IGNORE", "UNKNOWN", slug(raw)
    return "FEE", "UNKNOWN", slug(raw)


def _fees(table, m, platform, shop, res, col):
    a, p = m.assignments, m.params
    loc, sign = p.get("locale"), p.get("sign", "cost_positive")
    wide = p.get("fee_layout") == "wide"
    cols = p.get("fee_columns", []) if wide else [None]
    ordinals = defaultdict(int)
    unclassified = set()
    order_has_summary = set()
    order_has_component = set()
    tax_ref_count = 0

    for r in table.rows:
        src = _src(table, r)
        oid = parse_id(_get(r, a, "order_id")).value
        sku = parse_id(_get(r, a, "platform_sku_id")).value
        lid = parse_id(_get(r, a, "order_line_id")).value
        pk = parse_id(_get(r, a, "package_id")).value
        cid = parse_id(_get(r, a, "campaign_id")).value
        raw_dt = _get(r, a, "event_at")
        dt = parse_date(raw_dt, p.get("date_format") or None, p.get("unix_unit"))
        date_issue = dt.issue
        if date_issue is None and dt.value is None and raw_dt is not None and str(raw_dt).strip() != "":
            date_issue = "Ngày không đọc được"
        if date_issue:
            col.add("DQ-06", "NEEDS_REVIEW", "metric", f"event_at: {date_issue}", src,
                    row_obj=r, field_key="event_at", src_col=a.get("event_at", ""),
                    category="Lỗi định dạng ngày tháng (DQ-06)")
        eid_raw = parse_id(_get(r, a, "event_id")).value
        for fc in cols:
            raw_type = str(fc if wide else (_get(r, a, "fee_type") or "")).strip()
            raw_amt = r.get(fc) if wide else _get(r, a, "fee_amount")
            if not raw_type:
                col.add("VAL-MAP-01", "BLOCKED", "metric", "Dòng thiếu loại phí bị loại", src,
                        row_obj=r, field_key="fee_type", src_col=a.get("fee_type", ""),
                        category="Thiếu thông tin bắt buộc (VAL-MAP-01)")
                continue
            et, party, comp = _fee_class(p, raw_type)
            is_sum_lbl = is_summary_fee_label(raw_type)
            if oid:
                if is_sum_lbl:
                    order_has_summary.add(oid)
                elif et not in ("IGNORE", "TAX_REFERENCE"):
                    order_has_component.add(oid)
            if et == "IGNORE":
                continue
            if et == "TAX_REFERENCE":
                tax_ref_count += 1
                continue
            if (p.get("fee_type_map") or {}).get(raw_type) is None:
                unclassified.add(raw_type)
            amt = parse_decimal(raw_amt, loc)
            if wide and amt.value is None and amt.issue is None:
                continue
            if amt.issue:
                col.add("DQ-06", "NEEDS_REVIEW", "metric", f"fee_amount: {amt.issue}", src,
                        row_obj=r, field_key="fee_amount", src_col=fc if wide else a.get("fee_amount", ""),
                        category="Lỗi kiểu dữ liệu số tiền phí (DQ-06)")
            eff = None if amt.value is None else (amt.value if sign == "cost_positive" else -amt.value)
            grain = "ORDER_LINE" if (lid and oid) else "SKU" if sku else "PACKAGE" if (pk and oid) else "ORDER" if oid else "CAMPAIGN" if cid else "SHOP"
            content = f"{oid}|{sku}|{lid}|{pk}|{cid}|{raw_type}|{raw_amt}|{dt.value}"
            ordinals[content] += 1
            eid = f"{eid_raw}:{slug(raw_type)}" if eid_raw and wide else eid_raw or f"h{hashlib.sha1(content.encode()).hexdigest()[:16]}#{ordinals[content]}"
            res.facts.append(("event", f"{platform}|{shop}|{eid}", dict(
                event_id=eid, event_type=et, grain=grain, platform=platform, shop_id=shop, amount=None if eff is None else str(eff),
                currency=_currency(r, a, p), party=party, component=comp, order_id=oid, order_line_id=lid, package_id=pk, platform_sku_id=sku,
                event_at=dt.value.isoformat() if dt.value else None, date_issue=date_issue, raw=str(raw_amt), source=src)))

    if tax_ref_count:
        col.add("LOCK-16", "WARNING", "metric", f"Đã lưu {tax_ref_count} dòng thuế ở chế độ tham chiếu (không cộng trừ vào Scoped Profit).", None)

    overlap_orders = order_has_summary & order_has_component
    if overlap_orders:
        col.add("FIN-03", "WARNING", "metric",
                f"Có {len(overlap_orders)} đơn vừa có dòng phí tổng (Total/Settlement) vừa có dòng phí thành phần; hãy đảm bảo dòng tổng được đặt IGNORE để tránh đếm trùng.",
                None)

    if unclassified:
        col.add("FEE-CLASS", "WARNING", "metric", f"Loại phí chưa phân loại (coi là 'chưa rõ bên chịu', không tính vào lợi nhuận): {', '.join(sorted(unclassified)[:6])}", None)
        res.stats["unclassified_fee_types"] = sorted(unclassified)


def _shipping(table, m, platform, shop, res, col):
    """SHIP-06: Package-to-line membership, chargeable weight driver, and/or seller-borne package shipping charge."""
    a, p = m.assignments, m.params
    loc, sign = p.get("locale"), p.get("sign", "cost_positive")
    ordinals = defaultdict(int)
    for r in table.rows:
        src = _src(table, r)
        oid = parse_id(_get(r, a, "order_id")).value
        if not oid:
            col.add("VAL-MAP-01", "BLOCKED", "metric", "Dòng SHIP-06 thiếu Order ID bị loại", src,
                    row_obj=r, field_key="order_id", src_col=a.get("order_id", ""),
                    category="Thiếu thông tin bắt buộc (VAL-MAP-01)")
            continue
        pk = parse_id(_get(r, a, "package_id")).value
        sku = parse_id(_get(r, a, "platform_sku_id")).value
        lid = parse_id(_get(r, a, "order_line_id")).value
        raw_dt = _get(r, a, "event_at")
        dt = parse_date(raw_dt, p.get("date_format") or None, p.get("unix_unit"))
        date_issue = dt.issue
        if date_issue:
            col.add("DQ-06", "NEEDS_REVIEW", "metric", f"event_at: {date_issue}", src,
                    row_obj=r, field_key="event_at", src_col=a.get("event_at", ""),
                    category="Lỗi định dạng ngày tháng (DQ-06)")
        eid_raw = parse_id(_get(r, a, "event_id")).value

        if pk and sku:
            w = parse_decimal(_get(r, a, "chargeable_weight"), loc) if "chargeable_weight" in a else None
            if w and w.issue:
                col.add("DQ-06", "NEEDS_REVIEW", "sku", f"chargeable_weight: {w.issue}", src,
                        row_obj=r, field_key="chargeable_weight", src_col=a.get("chargeable_weight", ""),
                        category="Lỗi kiểu dữ liệu trọng lượng (DQ-06)")
            res.facts.append(("pkg_link", f"{platform}|{shop}|{oid}|{pk}|{lid or sku}", dict(
                platform=platform, shop_id=shop, order_id=oid, package_id=pk, platform_sku_id=sku, order_line_id=lid,
                weight=None if (w is None or w.value is None) else str(w.value), source=src,
            )))

        if "fee_amount" in a and _get(r, a, "fee_amount") not in (None, ""):
            amt = parse_decimal(_get(r, a, "fee_amount"), loc)
            if amt.issue:
                col.add("DQ-06", "NEEDS_REVIEW", "metric", f"fee_amount: {amt.issue}", src,
                        row_obj=r, field_key="fee_amount", src_col=a.get("fee_amount", ""),
                        category="Lỗi kiểu dữ liệu phí vận chuyển (DQ-06)")
            eff = None if amt.value is None else (amt.value if sign == "cost_positive" else -amt.value)
            grain = "ORDER_LINE" if (lid and oid) else "SKU" if sku else "PACKAGE" if pk else "ORDER"
            content = f"ship|{oid}|{pk}|{sku}|{lid}|{amt.value}|{dt.value}"
            ordinals[content] += 1
            eid = eid_raw or f"h{hashlib.sha1(content.encode()).hexdigest()[:16]}#{ordinals[content]}"
            res.facts.append(("event", f"{platform}|{shop}|{eid}", dict(
                event_id=eid, event_type="SHIPPING", grain=grain, platform=platform, shop_id=shop,
                amount=None if eff is None else str(eff), currency=_currency(r, a, p),
                party="SELLER", component="shipping", order_id=oid, order_line_id=lid, package_id=pk, platform_sku_id=sku,
                event_at=dt.value.isoformat() if dt.value else None, date_issue=date_issue, raw=str(_get(r, a, "fee_amount")), source=src,
            )))


def _returns(table, m, platform, shop, res, col):
    a, p = m.assignments, m.params
    loc, rmap = p.get("locale"), p.get("restock_map") or {}
    ordinals = defaultdict(int)
    for r in table.rows:
        src = _src(table, r)
        oid = parse_id(_get(r, a, "order_id")).value
        sku = parse_id(_get(r, a, "platform_sku_id")).value
        lid = parse_id(_get(r, a, "order_line_id")).value
        if not oid or not (sku or lid):
            col.add("VAL-MAP-01", "BLOCKED", "sku", "Dòng trả hàng thiếu Order ID hoặc SKU/line bị loại", src,
                    row_obj=r, field_key="order_id" if not oid else "platform_sku_id",
                    src_col=a.get("order_id" if not oid else "platform_sku_id", ""),
                    category="Thiếu thông tin bắt buộc (VAL-MAP-01)")
            continue
        q = parse_decimal(_get(r, a, "quantity"), loc)
        if q.issue or q.value is None:
            col.add("DQ-06", "NEEDS_REVIEW", "sku", f"quantity trả hàng: {q.issue or 'trống'}", src,
                    row_obj=r, field_key="quantity", src_col=a.get("quantity", ""),
                    category="Lỗi số lượng trả hàng (DQ-06)")
        raw_rs = str(_get(r, a, "restock_status") or "").strip()
        rs = rmap.get(raw_rs)
        if raw_rs and (rs is None or rs == "(không rõ)"):
            col.add("RET-CLASS", "WARNING", "sku", "Tình trạng nhập kho chưa phân loại (không đảo giá vốn)", src,
                    row_obj=r, field_key="restock_status", src_col=a.get("restock_status", ""),
                    category="Tình trạng nhập kho chưa phân loại")
        rs = None if rs in (None, "(không rõ)") else rs
        raw_dt = _get(r, a, "event_at")
        dt = parse_date(raw_dt, p.get("date_format") or None, p.get("unix_unit"))
        date_issue = dt.issue
        if date_issue is None and dt.value is None and raw_dt is not None and str(raw_dt).strip() != "":
            date_issue = "Ngày không đọc được"
        content = f"{oid}|{sku}|{lid}|{q.value}|{raw_rs}|{dt.value}"
        ordinals[content] += 1
        eid = parse_id(_get(r, a, "event_id")).value or f"h{hashlib.sha1(content.encode()).hexdigest()[:16]}#{ordinals[content]}"
        res.facts.append(("event", f"{platform}|{shop}|{eid}", dict(
            event_id=eid, event_type="RETURN", grain="ORDER_LINE" if lid else "SKU", platform=platform, shop_id=shop, amount=None, currency=None,
            party="SELLER", component="return", order_id=oid, order_line_id=lid, platform_sku_id=sku, quantity=None if q.value is None else str(q.value),
            restock=rs, event_at=dt.value.isoformat() if dt.value else None, date_issue=date_issue, source=src)))


def _norm_platform(v, default):
    s = str(v or "").strip().upper()
    if not s:
        return default
    return "TIKTOK" if "TIKTOK" in s else "SHOPEE" if "SHOPEE" in s else None


def _catalog(table, m, platform, shop, res, col):
    a, p = m.assignments, m.params
    loc = p.get("locale")
    if shop == "*" and "shop" not in a:
        col.add("CAT-SCOPE", "WARNING", "file", "Danh mục được nhập với mã shop '*' (dùng chung cho mọi shop trên cùng nền tảng).", None)
    for r in table.rows:
        src = _src(table, r)
        iid, sku = parse_id(_get(r, a, "internal_product_id")).value, parse_id(_get(r, a, "platform_sku_id")).value
        if not iid or not sku:
            miss_f = "internal_product_id" if not iid else "platform_sku_id"
            col.add("VAL-MAP-01", "BLOCKED", "sku", "Dòng danh mục thiếu mã nội bộ hoặc SKU bị loại", src,
                    row_obj=r, field_key=miss_f, src_col=a.get(miss_f, ""),
                    category="Thiếu định danh danh mục (VAL-MAP-01)")
            continue
        plat = _norm_platform(_get(r, a, "platform"), platform) if "platform" in a else platform
        if plat is None:
            col.add("DQ-09", "NEEDS_REVIEW", "sku", "Nền tảng không nhận diện được (chỉ TikTok/Shopee)", src,
                    row_obj=r, field_key="platform", src_col=a.get("platform", ""),
                    category="Nền tảng không hợp lệ (DQ-09)")
            continue
        sh = str(_get(r, a, "shop")).strip() if _get(r, a, "shop") not in (None, "") else shop
        uc = parse_decimal(_get(r, a, "unit_cost"), loc)
        ed = parse_date(_get(r, a, "effective_date"), p.get("date_format") or None, p.get("unix_unit"))
        w = parse_decimal(_get(r, a, "chargeable_weight"), loc)
        for nm, x in (("unit_cost", uc), ("effective_date", ed), ("chargeable_weight", w)):
            if x.issue:
                col.add("DQ-06", "NEEDS_REVIEW", "sku", f"{nm}: {x.issue}", src,
                        row_obj=r, field_key=nm, src_col=a.get(nm, ""),
                        category="Lỗi kiểu dữ liệu danh mục (DQ-06)")
        if uc.value is not None and uc.value < 0:
            col.add("DQ-08", "NEEDS_REVIEW", "sku", "Giá vốn âm bị loại", src,
                    row_obj=r, field_key="unit_cost", src_col=a.get("unit_cost", ""),
                    category="Giá vốn âm bất thường (DQ-08)")
            continue
        if ed.value is None:
            col.add("DQ-06", "NEEDS_REVIEW", "sku", "Thiếu ngày hiệu lực: dòng bị loại", src,
                    row_obj=r, field_key="effective_date", src_col=a.get("effective_date", ""),
                    category="Thiếu ngày hiệu lực giá vốn (DQ-06)")
            continue
        res.facts.append(("cost", f"{plat}|{sh}|{sku}|{ed.value}", dict(
            internal_id=iid, platform=plat, shop=sh, sku=sku, name=(str(_get(r, a, "product_name")).strip() if _get(r, a, "product_name") else None),
            unit_cost=None if uc.value is None else str(uc.value), currency=_currency(r, a, p), effective_from=ed.value.isoformat(),
            weight=None if w.value is None else str(w.value), source=src)))