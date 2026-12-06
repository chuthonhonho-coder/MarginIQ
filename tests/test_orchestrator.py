"""Golden Tests for MarginIQ Multi-Rule Recommendation Orchestration (12 scenarios)."""
from datetime import date
from decimal import Decimal as D

from marginiq.diagnostics import Finding, Thresholds, diagnose
from marginiq.models import Period, ResultStatus, SkuProfit
from marginiq.orchestrator import orchestrate_all, orchestrate_sku_plan


def _make_sku(
    sku="SKU-01",
    platform="shopee",
    shop="shop-a",
    revenue="1000000",
    cogs="700000",
    profit="-150000",
    margin="-0.15",
    event_costs=None,
    order_count=12,
    eligible=True,
    status=ResultStatus.CALCULABLE,
    limitations=(),
):
    return SkuProfit(
        key=(platform, shop, sku),
        internal_product_id=f"INT-{sku}",
        status=status,
        currency="VND",
        revenue=D(revenue) if revenue is not None else None,
        quantity=D("10"),
        order_count=order_count,
        cogs=D(cogs) if cogs is not None else None,
        cogs_reversal=D("0"),
        event_costs={k: D(str(v)) for k, v in (event_costs or {}).items()},
        scoped_profit=D(profit) if profit is not None else None,
        partial_contribution=D(profit) if profit is not None else None,
        margin=D(margin) if margin is not None else None,
        calculation_version="SCOPED_PROFIT_V1",
        limitations=tuple(limitations),
    )


def test_01_r01_r02_r03_r04_no_duplicate_actions():
    """1. R01 + R02 + R03 + R04: hợp nhất hành động kiểm tra giá vốn & phí, không lặp."""
    r = _make_sku(
        revenue="1000000",
        cogs="720000",
        profit="-40000",
        margin="-0.04",
        event_costs={"commission": "200000", "shipping_seller": "120000"},
    )
    th = Thresholds(target_margin=D("0.20"), high_cogs_share=D("0.65"), high_fee_share=D("0.22"))
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    diag = diagnose([r], th, per)
    # Bổ sung R02 giả lập cùng trigger để kiểm tra deduplication qua cả 4 rule
    diag.findings.append(
        Finding(
            rule_id="R02",
            sku_key=r.key,
            issue="Biên lợi nhuận thấp hơn mục tiêu 24,0 điểm %",
            evidence={"So sánh với mục tiêu": "Thực tế -4,0% vs 20,0%"},
            interpretation="Biên thấp hơn mục tiêu.",
            suggested_action="Kiểm tra giá vốn.",
        )
    )
    plan = orchestrate_sku_plan(r, diag.findings, period=per, th=th)
    unit_cost_actions = [a for a in plan.actions if a.action_type == "VERIFY_UNIT_COST"]
    assert len(unit_cost_actions) == 1
    assert set(unit_cost_actions[0].supporting_findings) >= {"R01", "R04"}
    assert len({a.action_type for a in plan.actions}) == len(plan.actions)


def test_02_r01_r05_r07_no_unfounded_volume_push():
    """2. R01 + R05 + R07: không khuyến nghị tăng volume/quảng cáo thiếu căn cứ."""
    r = _make_sku(
        revenue="5000000",
        cogs="3500000",
        profit="-250000",
        margin="-0.05",
        order_count=2,
        event_costs={"shipping_seller": "750000", "commission": "1000000"},
    )
    th = Thresholds(low_obs_min_orders=5, high_shipping_share=D("0.10"))
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r], th, per).findings + [
        Finding(
            rule_id="R05",
            sku_key=r.key,
            issue="Doanh thu cao nhưng lợi nhuận âm",
            evidence={"Doanh thu": "5.000.000đ"},
            interpretation="Doanh thu cao nhưng lỗ.",
            suggested_action=None,
        )
    ]
    plan = orchestrate_sku_plan(r, findings, period=per, th=th)
    full_text = " ".join([a.why + " " + " ".join(a.steps) for a in plan.actions]).lower()
    assert "tăng ngân sách quảng cáo" not in full_text or "không coi" in full_text
    assert any(a.action_type == "MONITOR_LOW_OBSERVATION" for a in plan.actions)
    assert any("hạn chế" in c.lower() for c in plan.resolved_conflicts)


def test_03_r05_r09_no_unverified_return_attribution():
    """3. R05 + R09: ưu tiên kiểm tra hoàn trả, không suy diễn nguyên nhân marketing/chất lượng."""
    r = _make_sku(revenue="4000000", cogs="2000000", profit="200000", margin="0.05")
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = [
        Finding("R05", r.key, "Doanh thu cao nhưng lợi nhuận thấp", {"Doanh thu": "4.000.000đ"}, "Biên mỏng.", None),
        Finding("R09", r.key, "Tỷ lệ hoàn trả tăng cao (18%)", {"Tỷ lệ hoàn": "18%"}, "Hoàn hàng cao.", None),
    ]
    plan = orchestrate_sku_plan(r, findings, period=per)
    assert plan.actions[0].action_type == "REVIEW_RETURN_COHORT"
    assert plan.actions[0].priority_label == "Ưu tiên xác minh"
    assert any("không gán nguyên nhân hoàn hàng" in c.lower() for c in plan.resolved_conflicts)


def test_04_r06_r01_no_automatic_channel_shift():
    """4. R06 + R01: phân tích chênh lệch kênh nhưng không tự đề xuất chuyển volume."""
    r = _make_sku(platform="tiktok", revenue="1000000", cogs="700000", profit="-50000", margin="-0.05")
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r], Thresholds(), per).findings + [
        Finding("R06", r.key, "Biên lợi nhuận trên Tiktok thấp hơn Shopee 15,0 điểm %", {"Chênh lệch": "15,0 điểm %"}, "Lệch biên kênh.", None)
    ]
    plan = orchestrate_sku_plan(r, findings, period=per)
    ch_actions = [a for a in plan.actions if a.action_type == "REVIEW_CHANNEL_FEE_MIX"]
    assert len(ch_actions) == 1
    assert "chưa tự động chuyển dịch sản lượng" in " ".join(ch_actions[0].steps).lower()


def test_05_r08_r03_suspends_fee_actions_until_verified():
    """5. R08 + R03: tạm dừng hành động dựa trên fee data chưa xác minh."""
    r = _make_sku(revenue="1000000", cogs="500000", profit="100000", margin="0.10", event_costs={"commission": "400000"})
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = [
        Finding("R08", r.key, "Bất thường dấu/trùng lặp dữ liệu phí", {"Nguồn": "Trùng bản ghi"}, "Dữ liệu phí lỗi.", None),
        Finding("R03", r.key, "Tỷ trọng phí vượt ngưỡng (40%)", {"Phí": "400.000đ"}, "Phí cao.", None),
    ]
    plan = orchestrate_sku_plan(r, findings, period=per)
    assert plan.has_unreliable_data is True
    assert len(plan.actions) == 1
    assert plan.actions[0].action_type == "VERIFY_REVENUE_BASIS"


def test_06_r01_r09_no_double_refund_or_invalid_cogs_reversal():
    """6. R01 + R09: kiểm tra hoàn trả và điều kiện hoàn nhập COGS."""
    r = _make_sku(revenue="1000000", cogs="750000", profit="-100000", margin="-0.10", event_costs={"commission": "350000"})
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r], Thresholds(), per).findings + [
        Finding("R09", r.key, "Tỷ lệ hoàn trả vượt ngưỡng", {"Hoàn trả": "15%"}, "Hoàn hàng cao.", None)
    ]
    plan = orchestrate_sku_plan(r, findings, period=per)
    ret_act = next(a for a in plan.actions if a.action_type == "REVIEW_RETURN_COHORT")
    assert any("chỉ hoàn nhập giá vốn" in s.lower() for s in ret_act.steps)


def test_07_r03_r04_separate_clear_directions():
    """7. R03 + R04: giữ hai nhóm hành động rõ ràng, không gộp mất bằng chứng."""
    r = _make_sku(revenue="1000000", cogs="680000", profit="20000", margin="0.02", event_costs={"commission": "300000"})
    th = Thresholds(high_cogs_share=D("0.65"), high_fee_share=D("0.22"), target_margin=D("0.15"))
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r], th, per).findings
    plan = orchestrate_sku_plan(r, findings, period=per, th=th)
    types = [a.action_type for a in plan.actions]
    assert "VERIFY_UNIT_COST" in types
    assert "INSPECT_COMMISSION" in types


def test_08_multiple_findings_requiring_unit_cost_merge_into_one():
    """8. Nhiều findings cùng yêu cầu kiểm tra Unit Cost -> chỉ sinh đúng 1 action."""
    r = _make_sku(revenue="1000000", cogs="750000", profit="-50000", margin="-0.05", event_costs={"commission": "300000"})
    th = Thresholds(high_cogs_share=D("0.65"), target_margin=D("0.20"))
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r], th, per).findings
    plan = orchestrate_sku_plan(r, findings, period=per, th=th)
    uc_acts = [a for a in plan.actions if a.action_type == "VERIFY_UNIT_COST"]
    assert len(uc_acts) == 1
    assert set(uc_acts[0].supporting_findings) == {"R01", "R04"}


def test_09_findings_from_different_periods_not_merged():
    """9. Findings từ hai kỳ khác nhau không hợp nhất action."""
    r = _make_sku(revenue="1000000", cogs="750000", profit="-50000", margin="-0.05")
    f = Finding("R04", r.key, "Giá vốn cao", {"COGS": "75%"}, "COGS cao.", None)
    p1 = orchestrate_sku_plan(r, [f], period=Period(date(2026, 10, 1), date(2026, 10, 31)))
    p2 = orchestrate_sku_plan(r, [f], period=Period(date(2026, 11, 1), date(2026, 11, 30)))
    assert p1.period_key != p2.period_key
    assert p1.actions[0].period_key != p2.actions[0].period_key


def test_10_findings_from_different_skus_not_merged():
    """10. Findings từ hai SKU khác nhau không hợp nhất thành action cấp SKU chung."""
    r1 = _make_sku(sku="SKU-A", revenue="1000000", cogs="750000", profit="-50000", margin="-0.05")
    r2 = _make_sku(sku="SKU-B", revenue="1000000", cogs="750000", profit="-50000", margin="-0.05")
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = diagnose([r1, r2], Thresholds(), per).findings
    plans = orchestrate_all([r1, r2], findings, period=per)
    assert plans[r1.key].sku_key == r1.key
    assert plans[r2.key].sku_key == r2.key
    assert plans[r1.key].actions[0].scope_key != plans[r2.key].actions[0].scope_key


def test_11_unallocated_shared_cost_blocks_complete_profit_actions():
    """11. Có UNALLOCATED shared cost: không công bố complete profit và yêu cầu xác minh phân bổ."""
    r = _make_sku(
        revenue="1000000",
        cogs="500000",
        profit="200000",
        margin="0.20",
        status=ResultStatus.ALLOCATED,
        limitations=("Còn khoản phí vận chuyển cấp đơn chưa quy thuộc (UNALLOCATED).",),
    )
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    findings = [Finding("R03", r.key, "Phí cao", {"Phí": "30%"}, "Phí cao.", None)]
    plan = orchestrate_sku_plan(r, findings, period=per)
    assert plan.is_incomplete_scope is True
    assert plan.actions[0].action_type == "CHECK_PACKAGE_ATTRIBUTION"


def test_12_unconfigured_thresholds_do_not_trigger_threshold_rules():
    """12. Chưa cấu hình threshold: không tạo các rule cần threshold."""
    r = _make_sku(revenue="1000000", cogs="800000", profit="10000", margin="0.01", event_costs={"commission": "190000"})
    th = Thresholds(target_margin=None, high_cogs_share=None, high_fee_share=None, high_shipping_share=None)
    per = Period(date(2026, 11, 1), date(2026, 11, 30))
    out = diagnose([r], th, per)
    triggered = {f.rule_id for f in out.findings}
    assert triggered.isdisjoint({"R02", "R03", "R04", "R07"})
