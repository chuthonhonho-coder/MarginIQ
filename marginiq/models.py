"""Canonical models. Money is always Decimal; None means Missing (never 0) — DQ-03."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional

SkuKey = tuple  # (platform, shop_id, platform_sku_id)


class ResultStatus(str, Enum):
    CALCULABLE = "CALCULABLE"
    ALLOCATED = "ALLOCATED"
    ESTIMATED = "ESTIMATED"
    INCOMPLETE = "INCOMPLETE"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    BLOCKED = "BLOCKED"
    NOT_DEFINED = "NOT_DEFINED"
    NO_SALES = "NO_SALES_IN_PERIOD"


PUBLISHABLE = {ResultStatus.CALCULABLE, ResultStatus.ALLOCATED, ResultStatus.ESTIMATED}


class Attribution(str, Enum):
    ACTUAL_DIRECT = "ACTUAL_DIRECT"
    ALLOCATED = "ALLOCATED"
    ESTIMATED = "ESTIMATED"
    UNALLOCATED = "UNALLOCATED"
    EXCLUDED = "EXCLUDED"
    PENDING = "PENDING_EVENT"


class Party(str, Enum):
    SELLER = "SELLER"
    PLATFORM = "PLATFORM"
    BUYER = "BUYER"
    CARRIER = "CARRIER"
    UNKNOWN = "UNKNOWN"


class EventType(str, Enum):
    SALE = "SALE"
    CANCELLATION = "CANCELLATION"
    REFUND = "REFUND"
    RETURN = "RETURN"
    EXCHANGE = "EXCHANGE"
    SHIPPING = "SHIPPING"
    RETURN_SHIPPING = "RETURN_SHIPPING"
    FEE = "FEE"
    MARKETING = "MARKETING"
    ADJUSTMENT = "ADJUSTMENT"
    RESTOCK = "RESTOCK"


COST_EVENT_TYPES = {EventType.FEE, EventType.SHIPPING, EventType.RETURN_SHIPPING,
                    EventType.MARKETING, EventType.ADJUSTMENT}


class Grain(str, Enum):
    SKU = "SKU"
    ORDER_LINE = "ORDER_LINE"
    ORDER = "ORDER"
    PACKAGE = "PACKAGE"
    TRANSACTION = "TRANSACTION"
    CAMPAIGN = "CAMPAIGN"
    SHOP = "SHOP"


class Restock(str, Enum):
    NOT_RECEIVED = "NOT_RECEIVED"
    RECEIVED_UNCONFIRMED = "RECEIVED_UNCONFIRMED"
    RESTOCKED_RESALABLE = "RESTOCKED_RESALABLE"
    DAMAGED = "DAMAGED_NON_RESALABLE"


@dataclass(frozen=True)
class SaleLine:
    """One OrderLine/SKU fact with already-approved revenue metric (profile-level decision)."""
    platform: str
    shop_id: str
    order_id: str
    platform_sku_id: str
    order_line_id: Optional[str] = None
    package_id: Optional[str] = None
    quantity: Optional[Decimal] = None          # eligible qty after cancel; None = unknown
    approved_revenue: Optional[Decimal] = None
    currency: Optional[str] = None
    revenue_net_of_refund: bool = False
    ordered_at: Optional[date] = None
    source: str = ""                            # lineage: batch:sheet:row

    @property
    def sku_key(self) -> SkuKey:
        return (self.platform, self.shop_id, self.platform_sku_id)


@dataclass(frozen=True)
class EconomicEvent:
    """amount = seller-cost effect already normalized by the profile's sign rule (raw kept in `raw`).
    For REFUND: positive = refunded value. For ADJUSTMENT: positive = cost, negative = credit."""
    event_id: str
    event_type: EventType
    grain: Grain
    platform: str
    shop_id: str
    amount: Optional[Decimal] = None
    currency: Optional[str] = None
    party: Party = Party.UNKNOWN
    component: str = "generic"
    order_id: Optional[str] = None
    order_line_id: Optional[str] = None
    package_id: Optional[str] = None
    platform_sku_id: Optional[str] = None
    quantity: Optional[Decimal] = None          # for RETURN
    restock: Optional[Restock] = None
    event_at: Optional[date] = None
    estimate_basis: Optional[str] = None        # set => user-confirmed/approved ESTIMATE
    raw: Optional[str] = None
    source: str = ""


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    date_basis: str = "ORDER_DATE"
    coverage_confirmed: bool = False            # PER-01/PER-04: never inferred from min/max dates


@dataclass(frozen=True)
class ProfitConfig:
    revenue_basis_approved: bool = False        # PO/Finance gate (BIZ-01)
    fee_coverage_confirmed: bool = False        # profile says fee data exists for the scope (BIZ-03)
    metric_definition: str = "SCOPED_PROFIT_V1"
    calculation_version: str = "p0-1"


@dataclass
class SkuProfit:
    key: SkuKey
    status: ResultStatus
    currency: Optional[str] = None
    internal_product_id: Optional[str] = None
    quantity: Optional[Decimal] = None
    revenue: Optional[Decimal] = None
    refund_adjustment: Decimal = Decimal(0)
    cogs: Optional[Decimal] = None
    cogs_reversal: Decimal = Decimal(0)
    event_costs: dict = field(default_factory=dict)      # component -> amount
    scoped_profit: Optional[Decimal] = None              # only when publishable/NOT_DEFINED
    partial_contribution: Optional[Decimal] = None       # INCOMPLETE: before unallocated/missing parts
    margin: Optional[Decimal] = None
    provenance: set = field(default_factory=set)
    limitations: list = field(default_factory=list)
    unallocated_event_ids: list = field(default_factory=list)
    active_days: int = 0
    order_count: int = 0
    returned_qty: Decimal = Decimal(0)
    evidence: dict = field(default_factory=dict)
    calculation_version: str = ""

    @property
    def eligible(self) -> bool:
        return self.status in PUBLISHABLE and self.scoped_profit is not None

class Provenance(str, Enum):
    ACTUAL = "ACTUAL"
    ESTIMATED = "ESTIMATED"
    DERIVED = "DERIVED"


@dataclass
class RawEvent:
    event_id: str = ""
    event_type: EventType = EventType.FEE
    grain: Grain = Grain.SKU
    platform: str = ""
    shop_id: str = ""
    amount: Optional[D] = None
    currency: str = "VND"
    party: Party = Party.SELLER
    component: str = ""
    platform_sku_id: Optional[str] = None
    order_id: Optional[str] = None
    event_at: Optional[date] = None
    provenance: Provenance = Provenance.ACTUAL
    source_ref: str = ""