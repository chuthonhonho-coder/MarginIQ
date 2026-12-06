"""Safe parsing: no guessing on ambiguity (DQ-06, DATA-06), Missing != Zero, IDs stay text (DQ-01)."""
from __future__ import annotations
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional


@dataclass(frozen=True)
class Parsed:
    value: object = None
    issue: Optional[str] = None        # non-None => NEEDS_REVIEW / BLOCKED_SCOPE for this field/row


_NUM = re.compile(r"^[+-]?[\d.,]+$")
_CURR_PREFIX = re.compile(
    r"^(?:VND|USD|SGD|THB|MYR|IDR|PHP|EUR|JPY|CNY|\u20ab|\$|\u20ac|\u00a5)\s*|"
    r"\s*(?:VND|USD|SGD|THB|MYR|IDR|PHP|EUR|JPY|CNY|\u20ab|\$|\u20ac|\u00a5)$",
    re.I,
)
_ISO_CURR = re.compile(r"^[A-Z]{3}$")


def parse_decimal(raw, locale: Optional[str] = None) -> Parsed:
    """locale: 'vi' ('.' thousands, ',' decimal) | 'en' (',' thousands, '.' decimal) | None (must be unambiguous)."""
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return Parsed(None)                                   # Missing, not zero
    if isinstance(raw, bool):
        return Parsed(None, "bool_not_amount")
    if isinstance(raw, int):
        return Parsed(Decimal(raw))
    if isinstance(raw, float):
        if raw != raw or raw in (float("inf"), float("-inf")):
            return Parsed(None, "not_a_number")
        return Parsed(Decimal(str(raw)))
    txt = str(raw).replace("\u00a0", " ").strip()
    if not txt:
        return Parsed(None)
    # Only strip standard currency symbol at edges; never strip arbitrary trailing text like "250.000,50 ABC"
    s = _CURR_PREFIX.sub("", txt).replace(" ", "")
    if not s or not _NUM.match(s):
        return Parsed(None, "not_a_number")
    sign = ""
    if s[0] in "+-":
        sign, s = s[0], s[1:]
    if "-" in s or "+" in s or not s:
        return Parsed(None, "not_a_number")
    if locale in ("vi", "en"):
        thou, dec = (".", ",") if locale == "vi" else (",", ".")
        if dec in s and s.count(dec) > 1:
            return Parsed(None, "multiple_decimal_separators")
        if thou in s:
            int_part = s.split(dec)[0] if dec in s else s
            groups = int_part.split(thou)
            if len(groups[0]) > 3 or any(len(g) != 3 for g in groups[1:]):
                return Parsed(None, "locale_separator_mismatch")
        s = s.replace(thou, "").replace(dec, ".")
    else:
        has_dot, has_com = "." in s, "," in s
        if has_dot and has_com:
            dec = "." if s.rfind(".") > s.rfind(",") else ","
            thou = "," if dec == "." else "."
            s = s.replace(thou, "").replace(dec, ".")
        elif has_dot or has_com:
            sep = "." if has_dot else ","
            parts = s.split(sep)
            if len(parts) > 2:                                # 1.234.567 -> thousands
                s = "".join(parts)
            elif len(parts[1]) == 3:                          # 1,234 / 1.234 -> ambiguous
                return Parsed(None, "ambiguous_separator")
            else:
                s = s.replace(sep, ".")
    try:
        return Parsed(Decimal(sign + s))
    except InvalidOperation:
        return Parsed(None, "not_a_number")


def parse_currency(raw) -> Parsed:
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return Parsed(None)
    s = str(raw).strip().upper()
    if s == "₫":
        return Parsed("VND")
    if not _ISO_CURR.match(s):
        return Parsed(None, "invalid_currency_code")
    return Parsed(s)


def parse_id(raw) -> Parsed:
    """IDs/SKUs are text. Float IDs have already lost precision/leading zeros upstream -> DQ-01."""
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return Parsed(None)
    if isinstance(raw, bool):
        return Parsed(None, "bool_not_id")
    if isinstance(raw, int):
        return Parsed(str(raw))
    if isinstance(raw, float):
        return Parsed(None, "numeric_id_precision_risk")
    return Parsed(str(raw).strip())


def parse_date(raw, fmt: Optional[str] = None, unix_unit: Optional[str] = None) -> Parsed:
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return Parsed(None)
    if isinstance(raw, datetime):
        return Parsed(raw.date())
    if isinstance(raw, date):
        return Parsed(raw)
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        if unix_unit not in ("seconds", "milliseconds"):
            return Parsed(None, "unix_unit_undeclared")
        ts = raw / (1000 if unix_unit == "milliseconds" else 1)
        return Parsed(datetime.fromtimestamp(ts, tz=timezone.utc).date())
    s = str(raw).strip()
    if fmt:
        try:
            return Parsed(datetime.strptime(s, fmt).date())
        except ValueError:
            return Parsed(None, "date_format_mismatch")
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})([T ].*)?$", s)
    if m:
        try:
            return Parsed(date(int(m[1]), int(m[2]), int(m[3])))
        except ValueError:
            return Parsed(None, "invalid_date")
    m = re.match(r"^(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", s)
    if m:
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        if a <= 12 and b <= 12 and a != b:
            return Parsed(None, "ambiguous_dd_mm")            # never guess DD/MM vs MM/DD
        d, mo = (a, b) if a > 12 or a == b else (b, a)
        if a > 12:
            d, mo = a, b
        elif b > 12:
            d, mo = b, a
        try:
            return Parsed(date(y, mo, d))
        except ValueError:
            return Parsed(None, "invalid_date")
    return Parsed(None, "unrecognized_date")
