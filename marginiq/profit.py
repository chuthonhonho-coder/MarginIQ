"""Calculation Eligibility + Profit Engine (Phase: Validation -> Eligibility -> Profit). Deterministic, versioned."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal
from typing import Optional

from .attribution import AttributionResult, attribute_events
from .models import (Attribution, COST_EVENT_TYPES, EventType, Period, ProfitConfig, ResultStatus, Restock, SkuProfit)

Z = Decimal(0)


def compute_profit(lines, events, catalog, policies, period: Period, cfg: ProfitConfig, tracked=None, review_flags=None) -> tuple:
    attr = attribute_events(events, lines, catalog, policies)
    groups = defaultdict(list)
    for l in lines:
        groups[l.sku_key].append(l)
    items, unal, rets = defaultdict(list), defaultdict(list), defaultdict(list)
    for it in attr.items:
        items[it.sku_key].append(it)
    for u in attr.unallocated:
        for s in u.affected_skus:
            unal[s].append(u)
    for r in attr.returns:
        rets[r.sku_key].append(r)
    flags = review_flags or {}
    results = [_one(k, ls, items[k], unal[k], rets[k], catalog, period, cfg, flags.get(k)) for k, ls in groups.items()]
    for k in (tracked if tracked is not None else []):
        if k not in groups:
            results.append(_no_sales(k, catalog, period, cfg))
    return results, attr


def _no_sales(k, catalog, period, cfg):
    if period.coverage_confirmed:                               # SKU-02 / IH-15
        r = SkuProfit(k, ResultStatus.NO_SALES, calculation_version=cfg.calculation_version)
        r.limitations.append("Không có giao dịch trong kỳ (coverage đã xác nhận); không phải lợi nhuận = 0.")
    else:                                                       # SKU-01 / IH-26
        r = SkuProfit(k, ResultStatus.NEEDS_REVIEW, calculation_version=cfg.calculation_version)
        r.limitations.append("Không có dòng dữ liệu nhưng coverage kỳ chưa xác nhận; không kết luận không có giao dịch.")
    r.internal_product_id = catalog.crosswalk.get(k)
    return r


def _one(key, ls, its, unalloc, rets, catalog, period, cfg, flag=None) -> SkuProfit:
    platform, shop, sku = key
    r = SkuProfit(key, ResultStatus.INCOMPLETE, calculation_version=cfg.calculation_version)
    blockers, reviews, missing = [], [], []
    if flag:
        reviews.append(flag)
    if not cfg.revenue_basis_approved:
        blockers.append("Revenue basis chưa được PO/Finance duyệt (FIN-01).")
    curs = {l.currency for l in ls}
    if None in curs:
        missing.append("currency")
    curs.discard(None)
    if len(curs) > 1:
        blockers.append("Nhiều currency trong cùng SKU.")
    r.currency = next(iter(curs)) if len(curs) == 1 else None
    r.quantity = None if any(l.quantity is None for l in ls) else sum((l.quantity for l in ls), Z)
    if r.quantity is None:
        missing.append("quantity")
    r.revenue = None if any(l.approved_revenue is None for l in ls) else sum((l.approved_revenue for l in ls), Z)
    if r.revenue is None:
        missing.append("approved_revenue")
    r.order_count = len({l.order_id for l in ls})
    r.active_days = len({l.ordered_at for l in ls if l.ordered_at})
    if not cfg.fee_coverage_confirmed:
        missing.append("fee coverage chưa xác nhận")

    iid, cost = catalog.resolve(platform, shop, sku, period.end)
    r.internal_product_id = iid
    unit_cost = None
    if iid is None:
        reviews.append("SKU chưa được map tới sản phẩm nội bộ.")
    elif cost is None or cost.unit_cost is None:
        missing.append("unit_cost")                              # never defaults to 0
    elif r.currency and cost.currency != r.currency:
        blockers.append("Currency giá vốn khác currency doanh thu (FIELD-10).")
    else:
        unit_cost = cost.unit_cost
        r.evidence["unit_cost"] = str(unit_cost)
        r.evidence["cost_effective_from"] = str(cost.effective_from)
        r.evidence["cost_method"] = cost.method

    net_flags = {l.revenue_net_of_refund for l in ls}
    if len(net_flags) > 1:
        reviews.append("Revenue basis net-of-refund không nhất quán giữa các dòng.")
    net_of_refund = net_flags == {True}

    # returns: COGS reversal only for confirmed resalable quantity (IH-31/32/33)
    reversal_qty = Z
    for rt in rets:
        r.returned_qty += rt.quantity or Z
        if rt.restock == Restock.RESTOCKED_RESALABLE and rt.quantity:
            reversal_qty += rt.quantity
        elif rt.restock in (None, Restock.NOT_RECEIVED, Restock.RECEIVED_UNCONFIRMED):
            r.provenance.add(Attribution.PENDING)
            r.limitations.append("Có return chưa xác nhận nhập kho/bán lại; không đảo COGS.")
    if r.quantity is not None and reversal_qty > r.quantity:
        reviews.append("Số lượng trả lại có thể bán lớn hơn số lượng đã bán.")

    for it in its:
        r.provenance.add(it.attribution)
        if it.event.event_type in COST_EVENT_TYPES:
            r.event_costs[it.event.component] = r.event_costs.get(it.event.component, Z) + it.amount
        elif it.event.event_type == EventType.REFUND:
            if net_of_refund:
                r.limitations.append("Refund đã nằm trong Approved Revenue; không trừ lần hai.")   # IH-30
            else:
                r.refund_adjustment += it.amount
    for u in unalloc:
        r.unallocated_event_ids.append(u.event.event_id)
    if r.unallocated_event_ids:
        r.limitations.append(f"{len(r.unallocated_event_ids)} khoản chi phí/sự kiện ở cấp Order/Package chưa quy thuộc (UNALLOCATED).")

    if unit_cost is not None and r.quantity is not None:
        r.cogs = r.quantity * unit_cost
        r.cogs_reversal = reversal_qty * unit_cost
    costs = sum(r.event_costs.values(), Z)
    have_core = r.revenue is not None and r.cogs is not None
    net_cogs = (r.cogs - r.cogs_reversal) if r.cogs is not None else None

    if blockers:
        r.status = ResultStatus.BLOCKED
        r.limitations += blockers
    elif reviews:
        r.status = ResultStatus.NEEDS_REVIEW
        r.limitations += reviews
    elif missing or r.unallocated_event_ids:
        r.status = ResultStatus.INCOMPLETE
        if missing:
            r.limitations.append("Thiếu: " + ", ".join(missing))
        if have_core:
            r.partial_contribution = r.revenue - r.refund_adjustment - net_cogs - costs   # "before unallocated/missing"
    else:
        r.scoped_profit = r.revenue - r.refund_adjustment - net_cogs - costs
        if r.revenue > 0:
            r.margin = r.scoped_profit / r.revenue
            r.status = (ResultStatus.ESTIMATED if Attribution.ESTIMATED in r.provenance else
                        ResultStatus.ALLOCATED if Attribution.ALLOCATED in r.provenance else ResultStatus.CALCULABLE)
        else:
            r.status = ResultStatus.NOT_DEFINED                  # IH-09: margin never shown as 0%
            r.limitations.append("Revenue ≤ 0: Margin không xác định.")
    r.evidence.update({"revenue": str(r.revenue), "quantity": str(r.quantity), "cogs": str(r.cogs),
                       "event_costs": {k: str(v) for k, v in r.event_costs.items()}})
    return r
