"""Product & Cost Catalog: crosswalk, Current Cost with effective date + currency, optional physical attributes."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class CostRecord:
    internal_product_id: str
    unit_cost: Optional[Decimal]
    currency: str
    effective_from: date
    method: str = "CURRENT_COST"           # BIZ-02: never labelled historical cost-at-sale


@dataclass
class CostCatalog:
    crosswalk: dict = field(default_factory=dict)   # (platform, shop, platform_sku) -> internal_product_id
    costs: dict = field(default_factory=dict)       # internal_product_id -> [CostRecord]
    chargeable_weight: dict = field(default_factory=dict)  # internal_product_id -> Decimal per unit (optional)

    def link(self, platform, shop, sku, internal_id):
        self.crosswalk[(platform, shop, sku)] = internal_id   # only via user-confirmed mapping, never by name

    def add_cost(self, rec: CostRecord):
        self.costs.setdefault(rec.internal_product_id, []).append(rec)

    def resolve(self, platform, shop, sku, as_of: date):
        iid = self.crosswalk.get((platform, shop, sku))
        if iid is None and shop != "*":
            iid = self.crosswalk.get((platform, "*", sku))
        if iid is None:
            return None, None
        valid = [c for c in self.costs.get(iid, []) if c.effective_from <= as_of]
        return iid, (max(valid, key=lambda c: c.effective_from) if valid else None)

    def tracked(self, platform, shop) -> list:
        seen = set()
        out = []
        for k in self.crosswalk:
            if k[0] == platform and k[1] in (shop, "*"):
                norm = (platform, shop, k[2])
                if norm not in seen:
                    seen.add(norm)
                    out.append(norm)
        return out