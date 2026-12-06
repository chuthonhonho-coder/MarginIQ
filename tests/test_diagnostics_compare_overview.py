from datetime import date
from decimal import Decimal as D
from marginiq.comparison import ChannelScope, CompareStatus, compare_channels
from marginiq.diagnostics import Thresholds, diagnose
from marginiq.models import *
from marginiq.overview import overview
from marginiq.profit import compute_profit
from tests.helpers import *


def results(lines, cat=None, cfg=CFG, period=PERIOD, events=()):
    res, attr = compute_profit(lines, list(events), cat or catalog(), [], period, cfg)
    return res, attr


def rules(out, rid):
    return [f for f in out.findings if f.rule_id == rid]


def test_negative_profit_flagged_regardless_of_threshold():                     # IH-10
    res, _ = results([line("B", rev="50000")])
    out = diagnose(res, Thresholds(target_margin=D("-100")), PERIOD)
    assert len(rules(out, "R01")) == 1 and rules(out, "R01")[0].evidence


def test_threshold_change_does_not_change_profit():                             # IH-11 / FIELD-16
    res, _ = results([line("A", rev="100000")])
    before = (res[0].scoped_profit, res[0].margin)
    lo, hi = diagnose(res, Thresholds(target_margin=D("0.1")), PERIOD), diagnose(res, Thresholds(target_margin=D("0.9")), PERIOD)
    assert not rules(lo, "R02") and len(rules(hi, "R02")) == 1
    assert (res[0].scoped_profit, res[0].margin) == before


def test_incomplete_results_not_diagnosed_and_r07_not_duplicated():            # IH-12 / FIELD-25
    cat = catalog([("A", "PA", None)])
    res, _ = results([line("A")], cat)
    out = diagnose(res, Thresholds(fee_share_warning=D("0.1"), low_obs_min_days=5), PERIOD)
    assert not out.findings and any("INCOMPLETE" in n[2] for n in out.not_evaluated)


def test_r07_low_observation_on_valid_result_only_with_threshold():            # FIELD-26
    res, _ = results([line("A")])
    assert not rules(diagnose(res, Thresholds(), PERIOD), "R07")                  # no invented threshold
    f = rules(diagnose(res, Thresholds(low_obs_min_days=3), PERIOD), "R07")
    assert len(f) == 1 and f[0].metric["active_days"] == 1 and f[0].versions["thresholds"] == "th-1"
    unconf = Period(PERIOD.start, PERIOD.end, coverage_confirmed=False)
    assert not rules(diagnose(res, Thresholds(low_obs_min_days=3), unconf), "R07")


def test_r03_fee_share_with_component_mix():
    e = ev("E1", EventType.FEE, Grain.ORDER_LINE, "30000", order_id="O1", order_line_id="1")
    res, _ = results([line("A", lid="1")], events=[e])
    f = rules(diagnose(res, Thresholds(fee_share_warning=D("0.2")), PERIOD), "R03")
    assert f and "commission" in f[0].evidence["component_mix"]


def test_finding_without_evidence_has_no_recommendation():                      # IH-22
    from marginiq.diagnostics import _finding
    r = results([line("A")])[0][0]
    f = _finding("R01", r, "x", {}, {}, "causal story", "do this", Thresholds(), PERIOD)
    assert f.suggested_action is None and "Chưa đủ bằng chứng" in f.interpretation


def test_r09_requires_mature_cohort_and_threshold_and_no_causal_claim():       # IH-35 / EV-09
    e = ev("T1", EventType.RETURN, Grain.ORDER_LINE, None, order_id="O1", order_line_id="1", quantity=D(1), restock=Restock.RECEIVED_UNCONFIRMED)
    res, _ = results([line("A", qty="2", lid="1")], events=[e])
    th = Thresholds(return_rate_threshold=D("0.3"))
    assert not rules(diagnose(res, th, PERIOD, return_cohort_mature=False), "R09")
    f = rules(diagnose(res, th, PERIOD, return_cohort_mature=True), "R09")
    assert len(f) == 1 and "không suy ra nguyên nhân" in f[0].interpretation


def test_r05_needs_population():
    lines = [line(s, order=f"O{i}", rev="200000" if s == "E" else "100000") for i, s in enumerate("ABCDE")]
    cat = catalog([(s, "P" + s, c) for s, c in zip("ABCDE", ["10000", "20000", "30000", "40000", "95000"])])
    res, _ = results(lines, cat)
    assert rules(diagnose(res, Thresholds(), PERIOD), "R05")                       # population 5 ≥ heuristic min
    assert not rules(diagnose(res[:3], Thresholds(), PERIOD), "R05")


def _scope(p, cur="VND", start=1, end=30, conf=True, metric="SCOPED_PROFIT_V1", fee=True):
    return ChannelScope(p, Period(date(2026, 11, start), date(2026, 11, end), "ORDER_DATE", conf), metric, cur, fee_coverage_confirmed=fee)


def test_comparison_gate_period_mismatch_and_identity():                       # IH-13 / IH-14 / FIELD-12
    a, b = results([line("A")])[0], results([line("A")])[0]
    assert compare_channels(_scope("S"), _scope("T", end=2), a, b).status == CompareStatus.NOT_COMPARABLE
    # same names but no crosswalk to a shared internal product -> not comparable
    cat_a, cat_b = catalog([("A", "P1", "40000")]), catalog([("A", "P2", "40000")])
    ra, rb = results([line("A")], cat_a)[0], results([line("A")], cat_b)[0]
    assert compare_channels(_scope("S"), _scope("T"), ra, rb).status == CompareStatus.NOT_COMPARABLE
    ok = compare_channels(_scope("S"), _scope("T"), results([line("A")])[0], results([line("A")])[0])
    assert ok.status == CompareStatus.COMPARABLE and "PA" in ok.pairs
    assert compare_channels(_scope("S"), _scope("T", fee=False), results([line("A")])[0], results([line("A")])[0]).status == CompareStatus.PARTIAL


def test_r06_only_when_comparable():
    ra = results([line("A", rev="100000")])[0]
    rb = results([line("A", rev="60000")])[0]
    cmp = compare_channels(_scope("S"), _scope("T"), ra, rb)
    out = diagnose(ra + rb, Thresholds(channel_gap=D("0.1")), PERIOD, comparison=cmp)
    assert len(rules(out, "R06")) == 2
    bad = compare_channels(_scope("S"), _scope("T", end=2), ra, rb)
    assert not rules(diagnose(ra + rb, Thresholds(channel_gap=D("0.1")), PERIOD, comparison=bad), "R06")


def test_overview_weighted_margin_is_ratio_of_sums_not_average():              # IH-40 / FIELD-27
    cat = catalog([("A", "PA", "40000"), ("B", "PB", "60000"), ("C", "PC", None)])
    lines = [line("A", "O1", "1", "100000"), line("B", "O2", "1", "900000"), line("C", "O3", "1", "70000")]
    res, attr = results(lines, cat)
    ov = overview(res, attr)
    vnd = ov["by_currency"]["VND"]
    assert vnd["weighted_margin"] == D("900000") / D("1000000")                  # (60k+840k)/(100k+900k) ≠ avg(0.6,0.9333)
    assert vnd["eligible_skus"] == 2 and vnd["excluded_skus"] == 1
    assert vnd["revenue_coverage"] == D("1000000") / D("1070000")
    assert ov["status_counts"] == {"profitable": 2, "incomplete": 1}


def test_overview_does_not_mix_currencies():
    c = catalog([("A", "PA", "40000")])
    res, attr = results([line("A")], c)
    from dataclasses import replace
    usd = SkuProfit(("T", "s", "X"), ResultStatus.CALCULABLE, "USD", None, D(1), D(100), cogs=D(10), scoped_profit=D(50), margin=D("0.5"))
    ov = overview(res + [usd], attr)
    assert set(ov["by_currency"]) == {"VND", "USD"}
