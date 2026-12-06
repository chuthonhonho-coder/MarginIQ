"""Economic Event & Cost Attribution (Appendix F). Order: direct -> approved allocation -> estimate -> UNALLOCATED.
No equal-split / revenue-share defaults. Allocation preserves the source total (residual stored)."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_FLOOR
from typing import Optional

from .models import (Attribution, COST_EVENT_TYPES, EconomicEvent, EventType, Grain, Party, Restock)

MONEY_EVENT_TYPES = COST_EVENT_TYPES | {EventType.REFUND}
ZERO_DECIMAL_CURRENCIES = {"VND", "JPY", "KRW"}


@dataclass(frozen=True)
class AllocationPolicy:
    component: str
    driver: str            # 'chargeable_weight' | 'quantity' | 'revenue' — chosen per component, never global
    approved: bool
    version: str


@dataclass
class AttributedItem:
    sku_key: tuple
    event: EconomicEvent
    amount: Decimal
    attribution: Attribution
    method: str = "DIRECT_SOURCE"
    version: str = ""
    source_total: Optional[Decimal] = None
    residual: Decimal = Decimal(0)


@dataclass
class Unallocated:
    event: EconomicEvent
    reason: str
    affected_skus: list


@dataclass
class AttributedReturn:
    sku_key: tuple
    quantity: Optional[Decimal]
    restock: Optional[Restock]
    event_id: str


@dataclass
class AttributionResult:
    items: list = field(default_factory=list)
    unallocated: list = field(default_factory=list)
    excluded: list = field(default_factory=list)      # (event, reason)
    returns: list = field(default_factory=list)
    duplicates: list = field(default_factory=list)

    @property
    def shared_unallocated(self) -> list:
        return [u for u in self.unallocated if not u.affected_skus]


def allocate(total: Decimal, drivers: dict, exponent: int) -> tuple:
    """Largest-remainder allocation. Returns (allocations, residual); sum(alloc)+residual == total."""
    if not drivers or any(v is None or v < 0 for v in drivers.values()) or sum(drivers.values()) <= 0:
        raise ValueError("invalid_drivers")
    q = Decimal(1).scaleb(-exponent)
    sign = -1 if total < 0 else 1
    units = int((abs(total) / q).to_integral_value(rounding=ROUND_FLOOR))
    s = sum(drivers.values())
    shares = {k: Decimal(units) * v / s for k, v in drivers.items()}
    base = {k: int(sh.to_integral_value(rounding=ROUND_FLOOR)) for k, sh in shares.items()}
    left = units - sum(base.values())
    for k in sorted(drivers, key=lambda k: (-(shares[k] - base[k]), str(k)))[:left]:
        base[k] += 1
    alloc = {k: sign * Decimal(v) * q for k, v in base.items()}
    return alloc, total - sum(alloc.values())


def dedupe_events(events: list) -> tuple:
    """EV-12: same source event imported through overlapping files is counted once."""
    seen, kept, dups = set(), [], []
    for e in events:
        k = (e.platform, e.shop_id, e.event_id)
        (dups if k in seen else kept).append(e)
        seen.add(k)
    return kept, dups


def _ekey(e):
    return (e.platform, e.shop_id, e.event_type, e.component, e.order_id, e.order_line_id, e.platform_sku_id, e.package_id)


def attribute_events(events: list, lines: list, catalog, policies: list) -> AttributionResult:
    res = AttributionResult()
    events, res.duplicates = dedupe_events(events)
    pol = {p.component: p for p in policies if p.approved}
    by_order, by_line = defaultdict(list), {}
    for l in lines:
        by_order[(l.platform, l.shop_id, l.order_id)].append(l)
        if l.order_line_id:
            by_line[(l.platform, l.shop_id, l.order_id, l.order_line_id)] = l
    actual = {_ekey(e) for e in events if e.estimate_basis is None and e.amount is not None}

    def unalloc(e, reason, affected=()):
        res.unallocated.append(Unallocated(e, reason, sorted({l.sku_key for l in affected})))

    for e in events:
        if e.event_type == EventType.RETURN:
            _handle_return(e, by_order, by_line, res)
            continue
        if e.event_type not in MONEY_EVENT_TYPES:
            continue                                        # SALE/CANCELLATION/EXCHANGE/RESTOCK: informational here
        if e.estimate_basis and _ekey(e) in actual:
            res.excluded.append((e, "superseded_by_actual"))   # IH-19: never add actual + estimate
            continue
        order_lines = by_order.get((e.platform, e.shop_id, e.order_id), [])
        if e.party in (Party.BUYER, Party.PLATFORM):
            res.excluded.append((e, "not_seller_borne"))      # EV-03 / IH-29
            continue
        if e.party in (Party.UNKNOWN,):
            unalloc(e, "payer_unknown", order_lines)
            continue
        if e.amount is None:
            unalloc(e, "amount_missing", order_lines)         # Missing != 0
            continue
        att = Attribution.ESTIMATED if e.estimate_basis else Attribution.ACTUAL_DIRECT
        # 1) direct
        if e.grain in (Grain.SKU, Grain.ORDER_LINE):
            line = by_line.get((e.platform, e.shop_id, e.order_id, e.order_line_id)) if e.order_line_id else None
            sku = line.sku_key if line else ((e.platform, e.shop_id, e.platform_sku_id) if e.platform_sku_id else None)
            if sku is None:
                unalloc(e, "no_sku_link", order_lines)
            else:
                res.items.append(AttributedItem(sku, e, e.amount, att, "ESTIMATE" if e.estimate_basis else "DIRECT_SOURCE"))
            continue
        # 2) package / order-linked: needs explicit membership AND an approved component-specific driver
        if e.grain == Grain.PACKAGE:
            members = [l for l in order_lines if e.package_id and l.package_id == e.package_id]
        elif e.grain == Grain.ORDER:
            members = list(order_lines)
        else:                                               # SHOP / CAMPAIGN / TRANSACTION / ACCOUNT -> shared cost
            unalloc(e, "shared_cost_no_attribution")        # EV-11: never spread evenly across SKUs
            continue
        if not members:
            unalloc(e, "no_relationship_to_sku", order_lines)
            continue
        p = pol.get(e.component)
        if p is None:
            unalloc(e, "no_approved_allocation_basis", members)
            continue
        drivers = _drivers(p.driver, members, catalog)
        if drivers is None:
            unalloc(e, f"driver_{p.driver}_unavailable", members)
            continue
        cur = e.currency or members[0].currency or ""
        exp = 0 if cur in ZERO_DECIMAL_CURRENCIES else 2
        alloc, residual = allocate(e.amount, drivers, exp)
        per_sku: dict = defaultdict(Decimal)
        for lk, amt in alloc.items():
            per_sku[members[lk].sku_key] += amt
        first = True
        for sku, amt in per_sku.items():
            res.items.append(AttributedItem(sku, e, amt, Attribution.ESTIMATED if e.estimate_basis else Attribution.ALLOCATED,
                                            f"ALLOCATED:{p.driver}", p.version, e.amount, residual if first else Decimal(0)))
            first = False
    return res


def _drivers(driver: str, members: list, catalog) -> Optional[dict]:
    out = {}
    for i, l in enumerate(members):
        if driver == "quantity":
            v = l.quantity
        elif driver == "revenue":
            v = l.approved_revenue
        elif driver == "chargeable_weight":
            iid, _ = catalog.resolve(l.platform, l.shop_id, l.platform_sku_id, __import__("datetime").date.max)
            w = catalog.chargeable_weight.get(iid)
            v = (w * l.quantity) if (w is not None and l.quantity is not None) else None
        else:
            return None
        if v is None or v <= 0:
            return None                                     # missing driver => UNALLOCATED, not a guess
        out[i] = v
    return out


def _handle_return(e, by_order, by_line, res):
    line = by_line.get((e.platform, e.shop_id, e.order_id, e.order_line_id)) if e.order_line_id else None
    sku = line.sku_key if line else ((e.platform, e.shop_id, e.platform_sku_id) if e.platform_sku_id else None)
    if sku is None:
        res.unallocated.append(Unallocated(e, "return_no_sku_link", sorted({l.sku_key for l in by_order.get((e.platform, e.shop_id, e.order_id), [])})))
        return
    res.returns.append(AttributedReturn(sku, e.quantity, e.restock, e.event_id))
