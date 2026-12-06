"""Channel Comparison Gate (CMP-01..04). Never ranks when the gate fails; per-channel views remain valid."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from .models import Period


class CompareStatus(str, Enum):
    COMPARABLE = "COMPARABLE"
    PARTIAL = "PARTIALLY_COMPARABLE"
    NOT_COMPARABLE = "NOT_COMPARABLE"


@dataclass(frozen=True)
class ChannelScope:
    platform: str
    period: Period
    metric_definition: str
    currency: str
    cost_method: str = "CURRENT_COST"
    fee_coverage_confirmed: bool = False
    grain: str = "SKU"


@dataclass
class ComparisonResult:
    status: CompareStatus
    reasons: list = field(default_factory=list)
    pairs: dict = field(default_factory=dict)         # internal_product_id -> (SkuProfit a, SkuProfit b)


def compare_channels(a: ChannelScope, b: ChannelScope, results_a: list, results_b: list) -> ComparisonResult:
    hard = []
    if (a.period.start, a.period.end) != (b.period.start, b.period.end):
        hard.append("Kỳ phân tích khác nhau (CMP-01).")
    if a.period.date_basis != b.period.date_basis:
        hard.append("Date basis khác nhau.")
    if not (a.period.coverage_confirmed and b.period.coverage_confirmed):
        hard.append("Coverage kỳ chưa được xác nhận ở cả hai kênh.")
    if a.metric_definition != b.metric_definition:
        hard.append("Định nghĩa metric khác nhau (CMP-02).")
    if a.currency != b.currency:
        hard.append("Currency khác nhau và chưa có FX policy.")
    if a.grain != b.grain:
        hard.append("Grain khác nhau.")
    if hard:
        return ComparisonResult(CompareStatus.NOT_COMPARABLE, hard)
    soft = []
    if a.cost_method != b.cost_method:
        soft.append("Cost method khác nhau (CMP-04).")
    if not (a.fee_coverage_confirmed and b.fee_coverage_confirmed):
        soft.append("Fee coverage chưa đủ ở ít nhất một kênh.")
    ia = {r.internal_product_id: r for r in results_a if r.eligible and r.internal_product_id}
    ib = {r.internal_product_id: r for r in results_b if r.eligible and r.internal_product_id}
    pairs = {k: (ia[k], ib[k]) for k in ia.keys() & ib.keys() if ia[k].margin is not None and ib[k].margin is not None}
    if not pairs:
        return ComparisonResult(CompareStatus.NOT_COMPARABLE, ["Không có SKU chung được crosswalk và đủ điều kiện (CMP-03)."] + soft)
    if soft or len(pairs) < max(len(ia), len(ib)):
        if len(pairs) < max(len(ia), len(ib)):
            soft.append("Chỉ một phần SKU có crosswalk/đủ điều kiện ở cả hai kênh.")
        return ComparisonResult(CompareStatus.PARTIAL, soft, pairs)
    return ComparisonResult(CompareStatus.COMPARABLE, [], pairs)
