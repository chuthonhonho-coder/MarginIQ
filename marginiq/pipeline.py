"""Table + confirmed Mapping -> canonical SaleLine facts. Refuses to run on an unconfirmed/invalid mapping."""
from __future__ import annotations
from .mapping import Mapping, validate_mapping
from .models import SaleLine
from .parsing import parse_date, parse_decimal, parse_id
from .validation import Issue, check_duplicate_keys


def build_sale_lines(table, mapping: Mapping, *, locale="vi", date_fmt=None, revenue_net_of_refund=False) -> tuple:
    blocking = [i for i in validate_mapping(mapping) if i[1] == "BLOCKED" or i[1] == "NEEDS_REVIEW"]
    if blocking:
        return [], [Issue(i[0], i[1], "metric", f"{i[2]}: {i[3]}") for i in blocking]
    a, lines, issues = mapping.assignments, [], []
    for r in table.rows:
        row = r["__row__"]
        sku, oid = parse_id(r.get(a["platform_sku_id"])), parse_id(r.get(a["order_id"]))
        qty, rev = parse_decimal(r.get(a["quantity"]), locale), parse_decimal(r.get(a["approved_revenue"]), locale)
        cur = r.get(a["currency"])
        dt = parse_date(r.get(a["order_created_at"]), date_fmt) if "order_created_at" in a else None
        for name, p in (("platform_sku_id", sku), ("order_id", oid), ("quantity", qty), ("approved_revenue", rev), ("date", dt)):
            if p is not None and p.issue:
                issues.append(Issue("DQ-06", "NEEDS_REVIEW", "sku", f"{name}: {p.issue}", (f"{table.sheet}:{row}",)))
        if sku.value is None or oid.value is None:
            issues.append(Issue("VAL-MAP-01", "BLOCKED", "sku", "Thiếu SKU/Order ID", (f"{table.sheet}:{row}",)))
            continue
        lid = parse_id(r.get(a["order_line_id"])).value if "order_line_id" in a else None
        lines.append(SaleLine(mapping.platform, mapping.shop_id, oid.value, sku.value, lid,
                              parse_id(r.get(a["package_id"])).value if "package_id" in a else None,
                              qty.value, rev.value, (str(cur).strip().upper() if cur else None), revenue_net_of_refund,
                              dt.value if dt else None, f"{table.file_hash[:8]}:{table.sheet}:{row}"))
    issues += check_duplicate_keys([{"o": l.order_id, "l": l.order_line_id or l.platform_sku_id} for l in lines], ["o", "l"])
    return lines, issues
