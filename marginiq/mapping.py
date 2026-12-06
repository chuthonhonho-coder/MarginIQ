"""Column mapping contract (MAP-CON-01..10). Suggest only; exact normalized alias match; no silent fuzzy."""
from __future__ import annotations
import unicodedata
from dataclasses import dataclass, field, replace
from typing import Optional

# canonical -> (required_for_sku_profit, high_impact)
CANONICAL = {
    "platform_sku_id": (True, True), "order_id": (True, True), "order_line_id": (False, True),
    "quantity": (True, True), "approved_revenue": (True, True), "currency": (True, True),
    "order_created_at": (False, True), "settlement_at": (False, False), "package_id": (False, False),
    "seller_discount": (False, False), "platform_discount": (False, False),
    "refund_amount": (False, True), "fee_type": (False, True), "fee_amount_raw": (False, True),
    "shipping_seller_borne": (False, True), "adjustment_amount": (False, True),
}
REQUIRED = [k for k, (req, _) in CANONICAL.items() if req]

# FIN-01 / MAP-CON-03: headers that signal a different financial concept than Revenue.
REVENUE_FORBIDDEN_HINTS = ("settlement", "payout", "quyết toán", "quyet toan", "rút tiền", "số tiền thanh toán",
                           "buyer paid", "order amount", "số tiền đặt hàng", "gmv", "tổng tiền người mua")


def norm(h: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", h or "").casefold().split())


@dataclass(frozen=True)
class Mapping:
    platform: str
    shop_id: str
    report_family: str
    profile_version: str
    version: int = 1
    assignments: dict = field(default_factory=dict)       # canonical -> source header
    confirmed: frozenset = frozenset()                    # canonical fields confirmed by the user
    exceptions: dict = field(default_factory=dict)        # canonical -> approval note (semantic guard override)
    source_headers: tuple = ()
    params: dict = field(default_factory=dict)            # locale, fixed_currency, sign, fee maps... (role-specific)

    @property
    def profile_key(self):
        return (self.platform, self.shop_id, self.report_family, self.profile_version)


@dataclass
class Suggestion:
    assignments: dict
    unmapped: list
    ambiguous: list


def suggest(headers: list, aliases: dict) -> Suggestion:
    """aliases: canonical -> list of source headers evidenced by profile/user. Exact normalized match only (IH-02)."""
    by_norm: dict = {}
    for h in headers:
        by_norm.setdefault(norm(h), []).append(h)
    assignments, ambiguous, used = {}, [], {}
    for canon, alist in aliases.items():
        hits = {h for a in alist for h in by_norm.get(norm(a), [])}
        if len(hits) == 1:
            h = next(iter(hits))
            if h in used:
                ambiguous.append(h)                       # one source column -> one canonical (MAP-CON-04)
                continue
            assignments[canon] = h
            used[h] = canon
        elif len(hits) > 1:
            ambiguous.extend(sorted(hits))
    mapped = set(assignments.values())
    return Suggestion(assignments, [h for h in headers if h not in mapped and h not in ambiguous], sorted(set(ambiguous)))


def validate_mapping(m: Mapping, spec: Optional[dict] = None, satisfied=()) -> list:
    """Returns list of (rule, status, canonical_field, reason). spec: role field spec {field: (required, high_impact)}."""
    spec = spec or CANONICAL
    issues = []
    for canon in [k for k, (req, _) in spec.items() if req and k not in satisfied]:
        if canon not in m.assignments:
            issues.append(("MAP-CON-01", "NEEDS_REVIEW", canon, "Chưa map trường bắt buộc"))
    seen: dict = {}
    for canon, h in m.assignments.items():
        if canon not in spec:
            issues.append(("MAP-CON-02", "BLOCKED", canon, "Canonical field không tồn tại"))
        if h not in m.source_headers:
            issues.append(("MAP-CON-05", "BLOCKED", canon, "Cột nguồn không có trong tệp"))
        if h in seen:
            issues.append(("MAP-CON-04", "BLOCKED", canon, f"Cột '{h}' đã map cho {seen[h]}"))
        seen[h] = canon
        if spec.get(canon, (0, 0))[1] and canon not in m.confirmed:
            issues.append(("MAP-CON-02", "NEEDS_REVIEW", canon, "Trường trọng yếu cần người dùng xác nhận"))
    rev = m.assignments.get("approved_revenue")
    if rev and any(k in norm(rev) for k in REVENUE_FORBIDDEN_HINTS) and "approved_revenue" not in m.exceptions:
        issues.append(("VAL-MAP-03", "BLOCKED", "approved_revenue", "Cột có ngữ nghĩa settlement/payout/buyer-total, không phải Revenue"))
    return issues


def revise(m: Mapping, changes: dict, confirm: bool = True) -> tuple:
    """MAP-CON-08 / IH-03: new version + the dependent stages that must re-run."""
    new = dict(m.assignments)
    new.update(changes)
    conf = set(m.confirmed) | (set(changes) if confirm else set())
    stages = {"validation"}
    if set(changes) & {"quantity", "approved_revenue", "currency", "fee_amount_raw", "fee_type", "shipping_seller_borne",
                       "refund_amount", "adjustment_amount", "platform_sku_id"}:
        stages |= {"calculation", "diagnostics"}
    return replace(m, version=m.version + 1, assignments=new, confirmed=frozenset(conf)), sorted(stages)


def reuse(saved: Mapping, headers: list) -> tuple:
    """MAP-CON-06: reuse only if the header set is compatible; else re-review."""
    cur, old = {norm(h) for h in headers}, {norm(h) for h in saved.source_headers}
    missing = [c for c, h in saved.assignments.items() if norm(h) not in cur]
    jaccard = len(cur & old) / max(len(cur | old), 1)
    if missing or jaccard < 0.9:
        return None, "NEEDS_REVIEW"
    return saved, "PASS"


def to_json(m: Mapping) -> dict:
    return dict(platform=m.platform, shop_id=m.shop_id, report_family=m.report_family, profile_version=m.profile_version, version=m.version,
                assignments=m.assignments, confirmed=sorted(m.confirmed), exceptions=m.exceptions, source_headers=list(m.source_headers), params=m.params)


def from_json(d: dict) -> Mapping:
    return Mapping(d["platform"], d["shop_id"], d["report_family"], d["profile_version"], d.get("version", 1), dict(d["assignments"]),
                   frozenset(d.get("confirmed", [])), dict(d.get("exceptions", {})), tuple(d.get("source_headers", [])), dict(d.get("params", {})))
