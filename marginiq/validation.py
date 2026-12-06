"""Structural checks & row-level error contract (DQ-02/03, FIN-03, RowErrorDetail)."""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal


_PHONE_RE = re.compile(r"\b0\d{8,10}\b")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def mask_pii(val) -> str:
    if val is None:
        return ""
    s = str(val)
    s = _PHONE_RE.sub(lambda m: m.group(0)[:3] + "****" + m.group(0)[-2:], s)
    s = _EMAIL_RE.sub("***@***", s)
    return s


@dataclass(frozen=True)
class Issue:
    rule_id: str
    status: str            # PASS | WARNING | NEEDS_REVIEW | BLOCKED | BLOCKED_SCOPE
    scope: str             # file | sheet | field | row | metric | sku | order | comparison
    detail: str
    refs: tuple = ()


@dataclass(frozen=True)
class RowErrorDetail:
    rule_id: str
    error_description: str
    error_category: str
    source_file: str
    sheet: str
    source_row: int
    source_column: str
    canonical_field: str
    raw_value: str
    expected_type: str
    actual_result: str
    why_it_matters: str
    what_to_do: str
    status: str            # WARNING | NEEDS_REVIEW | BLOCKED_SCOPE
    scope: str             # file | sheet | field | row | metric | sku | order | comparison
    sku_id: str = ""
    fix_target: str = "source_file"   # source_file | mapping | both
    row_context: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "error_description": self.error_description,
            "error_category": self.error_category,
            "source_file": self.source_file,
            "sheet": self.sheet,
            "source_row": self.source_row,
            "source_column": self.source_column,
            "canonical_field": self.canonical_field,
            "raw_value": self.raw_value,
            "expected_type": self.expected_type,
            "actual_result": self.actual_result,
            "why_it_matters": self.why_it_matters,
            "what_to_do": self.what_to_do,
            "status": self.status,
            "scope": self.scope,
            "sku_id": self.sku_id,
            "fix_target": self.fix_target,
            "row_context": {k: mask_pii(v) for k, v in (self.row_context or {}).items()},
        }


def check_duplicate_keys(rows: list, key_fields: list, rule_id="DQ-02") -> list:
    cnt = Counter(tuple(r.get(k) for k in key_fields) for r in rows)
    dups = [k for k, c in cnt.items() if c > 1]
    if not dups:
        return []
    return [Issue(rule_id, "NEEDS_REVIEW", "sku", f"{len(dups)} nh\u00f3m tr\u00f9ng kh\u00f3a {key_fields}", tuple(dups[:20]))]


def check_join_cardinality(left_keys: list, right_rows: list, right_key: str) -> list:
    """Joining many right rows per key onto left rows multiplies amounts (IH-05 / DQ-03)."""
    per_key = Counter(r.get(right_key) for r in right_rows)
    multi = {k: c for k, c in per_key.items() if c > 1 and k in set(left_keys)}
    if multi:
        return [Issue("DQ-03", "BLOCKED", "metric",
                      f"{len(multi)} kh\u00f3a c\u00f3 nhi\u1ec1u d\u00f2ng ph\u00ed; c\u1ea7n g\u1ed9p (pre-aggregate) tr\u01b0\u1edbc khi join", tuple(list(multi)[:20]))]
    return []


def aggregate_order_fees(fee_rows: list, key="order_id", amount="amount") -> dict:
    """Pre-aggregate to exactly one group per order BEFORE joining; missing amounts are not treated as 0."""
    out: dict = defaultdict(lambda: Decimal(0))
    missing = set()
    for r in fee_rows:
        if r[amount] is None:
            missing.add(r[key])
            continue
        out[r[key]] += r[amount]
    return {"totals": dict(out), "orders_with_missing_amount": sorted(missing)}
