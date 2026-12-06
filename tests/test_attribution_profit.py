from datetime import date
from decimal import Decimal as D
import pytest
from marginiq.attribution import AllocationPolicy, allocate, attribute_events, dedupe_events
from marginiq.models import *
from marginiq.profit import compute_profit
from tests.helpers import *

PKG_POLICY = AllocationPolicy("carrier_shipping", "chargeable_weight", True, "pol-1")


def run(lines, events=(), cat=None, policies=(), cfg=CFG, period=PERIOD, tracked=None):
    res, attr = compute_profit(list(lines), list(events), cat or catalog(), list(policies), period, cfg, tracked)
    return {r.key[2]: r for r in res}, attr


# ---- allocation (IH-06, EV-01, FIELD-19) ----
def test_allocation_reconciles_with_residual():
    alloc, resid = allocate(D("10000"), {0: D(1), 1: D(1), 2: D(1)}, 0)
    assert sum(alloc.values()) + resid == D("10000") and resid == 0
    alloc, resid = allocate(D("-100.01"), {0: D(1), 1: D(2)}, 2)
    assert sum(alloc.values()) + resid == D("-100.01")


def test_package_shipping_allocated_by_chargeable_weight():
    lines = [line("A", pkg="PK1", lid="1"), line("B", pkg="PK1", lid="2")]
    e = ev("E1", EventType.SHIPPING, Grain.PACKAGE, "30000", component="carrier_shipping", order_id="O1", package_id="PK1")
    cat = catalog(weights={"PA": "100", "PB": "200"})
    r, attr = run(lines, [e], cat, [PKG_POLICY])
    assert r["A"].event_costs["carrier_shipping"] == D("10000") and r["B"].event_costs["carrier_shipping"] == D("20000")
    assert r["A"].status == ResultStatus.ALLOCATED
    assert sum(i.amount for i in attr.items) == D("30000")


# ---- IH-28 / EV-02 / FIELD-20: no driver => UNALLOCATED, no equal/revenue split ----
@pytest.mark.parametrize("policies,weights", [([], {}), ([PKG_POLICY], {"PA": "100"})])
def test_unallocated_without_policy_or_driver(policies, weights):
    lines = [line("A", pkg="PK1", lid="1"), line("B", pkg="PK1", lid="2")]
    e = ev("E1", EventType.SHIPPING, Grain.PACKAGE, "30000", component="carrier_shipping", order_id="O1", package_id="PK1")
    r, attr = run(lines, [e], catalog(weights=weights), policies)
    assert not attr.items and len(attr.unallocated) == 1
    for sku in "AB":
        assert r[sku].status == ResultStatus.INCOMPLETE and r[sku].scoped_profit is None
        assert r[sku].partial_contribution == D("100000") - D("40000" if sku == "A" else "60000")
        assert "E1" in r[sku].unallocated_event_ids


def test_buyer_and_platform_shipping_excluded_and_payer_unknown_unallocated():   # EV-03 / IH-29
    lines = [line("A", lid="1")]
    evs = [ev("E1", EventType.SHIPPING, Grain.ORDER_LINE, "15000", Party.BUYER, order_id="O1", order_line_id="1"),
           ev("E2", EventType.SHIPPING, Grain.ORDER_LINE, "9000", Party.PLATFORM, order_id="O1", order_line_id="1")]
    r, attr = run(lines, evs)
    assert r["A"].scoped_profit == D("60000") and len(attr.excluded) == 2
    r, _ = run(lines, [ev("E3", EventType.SHIPPING, Grain.ORDER_LINE, "1", Party.UNKNOWN, order_id="O1", order_line_id="1")])
    assert r["A"].status == ResultStatus.INCOMPLETE


def test_shop_level_marketing_stays_shared_unallocated():                      # EV-11
    e = ev("M1", EventType.MARKETING, Grain.SHOP, "500000", component="ads")
    r, attr = run([line("A")], [e])
    assert r["A"].scoped_profit == D("60000") and len(attr.shared_unallocated) == 1


def test_event_dedupe_and_actual_beats_estimate():                              # EV-12 / IH-19
    e = ev("E1", EventType.FEE, Grain.ORDER_LINE, "5000", order_id="O1", order_line_id="1")
    kept, dups = dedupe_events([e, e])
    assert len(kept) == 1 and len(dups) == 1
    est = ev("E2", EventType.FEE, Grain.ORDER_LINE, "9999", order_id="O1", order_line_id="1", estimate_basis="user")
    r, attr = run([line("A", lid="1")], [e, est])
    assert r["A"].event_costs["commission"] == D("5000") and attr.excluded[0][1] == "superseded_by_actual"


def test_estimate_only_marks_estimated():                                       # IH-36
    est = ev("E2", EventType.FEE, Grain.ORDER_LINE, "7000", order_id="O1", order_line_id="1", estimate_basis="user-confirmed")
    r, _ = run([line("A", lid="1")], [est])
    assert r["A"].status == ResultStatus.ESTIMATED and Attribution.ESTIMATED in r["A"].provenance


# ---- Profit statuses ----
def test_profitable_loss_incomplete_flow():                                     # IH-07 + MVP demo cases
    lines = [line("A", "O1", "2", "200000"), line("B", "O2", "1", "50000"), line("C", "O3", "1", "100000")]
    cat = catalog([("A", "PA", "40000"), ("B", "PB", "60000"), ("C", "PC", None)])
    r, _ = run(lines, [], cat)
    assert r["A"].status == ResultStatus.CALCULABLE and r["A"].scoped_profit == D("120000") and r["A"].margin == D("0.6")
    assert r["B"].scoped_profit == D("-10000")
    assert r["C"].status == ResultStatus.INCOMPLETE and r["C"].cogs is None and r["C"].scoped_profit is None


def test_missing_values_never_filled_with_zero():                                # IH-08
    r, _ = run([line("A", qty=None)])
    assert r["A"].status == ResultStatus.INCOMPLETE and r["A"].cogs is None
    r, _ = run([line("A", rev=None)])
    assert r["A"].status == ResultStatus.INCOMPLETE and r["A"].revenue is None
    r, _ = run([line("A")], cfg=ProfitConfig(True, False))
    assert r["A"].status == ResultStatus.INCOMPLETE and "fee coverage" in " ".join(r["A"].limitations)


def test_revenue_zero_margin_not_defined_and_costs_stay_visible():             # IH-09 / FIELD-24
    e = ev("E1", EventType.FEE, Grain.ORDER_LINE, "5000", order_id="O1", order_line_id="1")
    r, _ = run([line("A", rev="0", lid="1")], [e])
    assert r["A"].status == ResultStatus.NOT_DEFINED and r["A"].margin is None and r["A"].event_costs["commission"] == D("5000")


def test_revenue_basis_not_approved_blocks():                                   # VAL-MAP-03 / FIN-01
    r, _ = run([line("A")], cfg=ProfitConfig(False, True))
    assert r["A"].status == ResultStatus.BLOCKED and r["A"].scoped_profit is None


def test_currency_mismatch_blocks():                                            # FIELD-10
    r, _ = run([line("A", cur="USD")])
    assert r["A"].status == ResultStatus.BLOCKED


def test_unmapped_sku_needs_review():
    r, _ = run([line("Z")])
    assert r["Z"].status == ResultStatus.NEEDS_REVIEW


# ---- Refund / return (IH-17, IH-30, IH-31..33, FIELD-07/21) ----
def test_refund_netted_not_deducted_twice():
    e = ev("R1", EventType.REFUND, Grain.ORDER_LINE, "30000", component="refund", order_id="O1", order_line_id="1")
    r, _ = run([line("A", lid="1", net=True)], [e])
    assert r["A"].scoped_profit == D("60000") and r["A"].refund_adjustment == 0
    r, _ = run([line("A", lid="1", net=False)], [e])                              # gross basis: deduct once
    assert r["A"].scoped_profit == D("30000")


def test_order_level_refund_not_spread_to_skus():                               # IH-17 / FIELD-07
    lines = [line("A", lid="1"), line("B", lid="2")]
    e = ev("R1", EventType.REFUND, Grain.ORDER, "50000", component="refund", order_id="O1")
    r, attr = run(lines, [e])
    assert not attr.items and r["A"].status == ResultStatus.INCOMPLETE and r["B"].status == ResultStatus.INCOMPLETE


@pytest.mark.parametrize("restock,reversal", [(Restock.RESTOCKED_RESALABLE, D("40000")), (Restock.DAMAGED, D(0)),
                                              (Restock.RECEIVED_UNCONFIRMED, D(0)), (Restock.NOT_RECEIVED, D(0)), (None, D(0))])
def test_cogs_reversal_only_for_confirmed_resalable(restock, reversal):         # IH-31/32/33
    e = ev("T1", EventType.RETURN, Grain.ORDER_LINE, None, order_id="O1", order_line_id="1", quantity=D(1), restock=restock)
    r, _ = run([line("A", lid="1")], [e])
    assert r["A"].cogs_reversal == reversal and r["A"].returned_qty == D(1)


def test_refund_only_does_not_reverse_cogs():                                   # EV-05
    e = ev("R1", EventType.REFUND, Grain.ORDER_LINE, "100000", component="refund", order_id="O1", order_line_id="1")
    r, _ = run([line("A", lid="1")], [e])
    assert r["A"].cogs_reversal == 0 and r["A"].cogs == D("40000")


# ---- No sales / coverage (IH-15, IH-26, FIELD-13) ----
def test_no_sales_only_when_coverage_confirmed():
    cat = catalog()
    r, _ = run([line("A")], [], cat, tracked=[(P, S, "A"), (P, S, "B")])
    assert r["B"].status == ResultStatus.NO_SALES and r["B"].scoped_profit is None
    unconfirmed = Period(PERIOD.start, PERIOD.end, "ORDER_DATE", coverage_confirmed=False)
    r, _ = run([line("A")], [], cat, tracked=[(P, S, "A"), (P, S, "B")], period=unconfirmed)
    assert r["B"].status == ResultStatus.NEEDS_REVIEW


def test_deterministic():
    a, _ = run([line("A")]); b, _ = run([line("A")])
    assert a["A"] == b["A"]
