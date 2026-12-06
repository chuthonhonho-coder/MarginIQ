"""Facts <-> JSON. Decimal as string (no float), dates ISO, enums by value."""
from __future__ import annotations
from dataclasses import fields
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional

from .models import EconomicEvent, EventType, Grain, Party, Restock, SaleLine


def _enc(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, Enum):
        return v.value
    return v


def to_dict(o) -> dict:
    return {f.name: _enc(getattr(o, f.name)) for f in fields(o)}


def _d(x) -> Optional[Decimal]:
    return None if x is None else Decimal(x)


def _dt(x) -> Optional[date]:
    return None if x is None else date.fromisoformat(x)


def sale_from(d: dict) -> SaleLine:
    return SaleLine(d["platform"], d["shop_id"], d["order_id"], d["platform_sku_id"], d.get("order_line_id"), d.get("package_id"),
                    _d(d.get("quantity")), _d(d.get("approved_revenue")), d.get("currency"), bool(d.get("revenue_net_of_refund")),
                    _dt(d.get("ordered_at")), d.get("source", ""))


def event_from(d: dict) -> EconomicEvent:
    return EconomicEvent(d["event_id"], EventType(d["event_type"]), Grain(d["grain"]), d["platform"], d["shop_id"], _d(d.get("amount")), d.get("currency"),
                         Party(d.get("party", "UNKNOWN")), d.get("component", "generic"), d.get("order_id"), d.get("order_line_id"), d.get("package_id"),
                         d.get("platform_sku_id"), _d(d.get("quantity")), Restock(d["restock"]) if d.get("restock") else None, _dt(d.get("event_at")),
                         d.get("estimate_basis"), d.get("raw"), d.get("source", ""))
