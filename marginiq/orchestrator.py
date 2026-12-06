"""MarginIQ Multi-Rule Recommendation Orchestrator.

Layer 1: Diagnostic Findings (R01-R09 preserved intact)
Layer 2: Action Candidates (normalized taxonomy with evidence, scope, preconditions, limitations)
Layer 3: Unified Recommendation Plan (collect -> evidence gate -> generate -> deduplicate -> dependency -> conflict -> prioritize -> plan)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal as D
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

Z = D(0)

# Chuẩn hóa Action Taxonomy theo đặc tả
ACTION_TAXONOMY: Dict[str, Dict[str, Any]] = {
    "VERIFY_UNIT_COST": {
        "title": "Xác minh đơn giá vốn (Unit Cost) & liên kết SKU",
        "target": "UNIT_COST",
        "base_effort": 1,
        "default_priority": "Ưu tiên xác minh",
        "why_template": "Giá vốn chiếm tỷ trọng cao hoặc trực tiếp đẩy lợi nhuận xuống âm; cần xác nhận đúng giá nhập, tiền tệ, ngày hiệu lực và mã SKU nội bộ trước khi đánh giá biên lợi nhuận.",
        "steps": [
            "Đối chiếu Unit Cost trong danh mục với giá nhập thực tế và đơn vị tiền tệ.",
            "Kiểm tra ngày hiệu lực (effective date) so với kỳ phân tích.",
            "Xác nhận liên kết mã SKU sàn sang mã nội bộ (SKU crosswalk) không bị gán nhầm.",
        ],
    },
    "INSPECT_COMMISSION": {
        "title": "Đối chiếu phí hoa hồng & phí dịch vụ sàn",
        "target": "PLATFORM_FEE",
        "base_effort": 2,
        "default_priority": "Nên kiểm tra",
        "why_template": "Phí hoa hồng hoặc phí dịch vụ sàn đang làm thu hẹp đáng kể phần đóng góp sau giá vốn.",
        "steps": [
            "Mở chi tiết giao dịch tính phí hoa hồng/dịch vụ theo ngành hàng và gói chương trình tham gia.",
            "Xác nhận người chịu phí (payer) và kiểm tra không bị ghi nhận trùng giữa dòng tổng và dòng thành phần.",
        ],
    },
    "REVIEW_SELLER_SHIPPING": {
        "title": "Rà soát phí vận chuyển người bán chịu & quy thuộc kiện hàng",
        "target": "SELLER_SHIPPING",
        "base_effort": 2,
        "default_priority": "Nên kiểm tra",
        "why_template": "Chi phí vận chuyển người bán chịu đang vượt ngưỡng thiết lập hoặc bào mòn mạnh biên lợi nhuận đơn hàng.",
        "steps": [
            "Đối chiếu bên chịu phí (payer) và điều kiện áp dụng gói hỗ trợ vận chuyển trên từng đơn.",
            "Kiểm tra thông số cân nặng/kích thước khai báo và phương pháp quy thuộc phí cấp đơn/kiện xuống SKU.",
        ],
    },
    "REVIEW_SELLER_DISCOUNT": {
        "title": "Rà soát khuyến mãi / voucher do người bán tài trợ",
        "target": "SELLER_DISCOUNT",
        "base_effort": 2,
        "default_priority": "Nên kiểm tra",
        "why_template": "Khoản chiết khấu/voucher người bán tự tài trợ làm giảm phần đóng góp thực thu trên mỗi đơn.",
        "steps": [
            "Kiểm tra cấu hình chương trình khuyến mãi/voucher của shop và mức cấn trừ trên từng giao dịch.",
            "Tách bạch khoản giảm giá của shop với trợ giá từ sàn để tránh tính trùng.",
        ],
    },
    "CHECK_AFFILIATE_COST": {
        "title": "Rà soát chi phí tiếp thị liên kết (Affiliate)",
        "target": "AFFILIATE_COST",
        "base_effort": 2,
        "default_priority": "Nên kiểm tra",
        "why_template": "Chi phí tiếp thị liên kết chiếm tỷ trọng đáng kể trong cơ cấu phí của SKU.",
        "steps": [
            "Xác nhận khoản hoa hồng Affiliate thực sự do người bán chịu và gắn đúng đơn hàng/SKU.",
            "Kiểm tra không có bản ghi phí trùng lặp giữa các báo cáo đối soát.",
        ],
    },
    "VERIFY_REVENUE_BASIS": {
        "title": "Xác minh cơ sở doanh thu & tính nhất quán dữ liệu nguồn",
        "target": "DATA_INTEGRITY",
        "base_effort": 1,
        "default_priority": "Ưu tiên xác minh",
        "why_template": "Phát hiện bất thường dữ liệu hoặc thiếu xác nhận cơ sở doanh thu/phí; mọi chỉ số tỷ trọng và biên lợi nhuận phụ thuộc vào bước xác minh này.",
        "steps": [
            "Kiểm tra trường dữ liệu nguồn, định dạng dấu (+/-), đơn vị tiền tệ và bản ghi trùng lặp.",
            "Xác nhận trạng thái Approved Revenue và phạm vi phí đầy đủ trước khi dùng kết quả để ra quyết định.",
        ],
    },
    "REVIEW_RETURN_COHORT": {
        "title": "Kiểm tra tỷ lệ hoàn trả, độ trưởng thành cohort & xử lý COGS hàng hoàn",
        "target": "RETURN_COHORT",
        "base_effort": 2,
        "default_priority": "Ưu tiên xác minh",
        "why_template": "Tín hiệu hoàn/trả hàng cao hoặc chưa trưởng thành cohort có thể làm sai lệch lợi nhuận thực giữ lại.",
        "steps": [
            "Kiểm tra danh sách đơn hoàn/trả theo ngày phát sinh sự kiện và độ trưởng thành của cohort.",
            "Đối chiếu lý do hoàn hàng và phí hoàn trả người bán chịu nếu có bằng chứng trong nguồn.",
            "Chỉ hoàn nhập giá vốn (COGS reversal) khi có bằng chứng hàng đã nhận lại, nhập kho và đủ điều kiện bán lại.",
        ],
    },
    "REVIEW_CHANNEL_FEE_MIX": {
        "title": "Đối chiếu cấu trúc giá, phí & khuyến mãi giữa hai kênh",
        "target": "CHANNEL_COMPARISON",
        "base_effort": 2,
        "default_priority": "Nên kiểm tra",
        "why_template": "Cùng một sản phẩm nội bộ nhưng biên lợi nhuận chênh lệch đáng kể giữa hai kênh trên cùng phạm vi hợp lệ.",
        "steps": [
            "So sánh giá bán thực thu, cơ sở giá vốn, từng khoản phí sàn, phí vận chuyển và mức tài trợ khuyến mãi giữa hai kênh.",
            "Xác định khoản mục tạo ra khoảng cách biên lợi nhuận; chưa tự động chuyển dịch sản lượng khi chưa đánh giá đủ yếu tố vận hành.",
        ],
    },
    "CHECK_PACKAGE_ATTRIBUTION": {
        "title": "Xác minh liên kết đơn hàng – kiện hàng & quy tắc phân bổ chi phí chung",
        "target": "ALLOCATION_COVERAGE",
        "base_effort": 1,
        "default_priority": "Ưu tiên xác minh",
        "why_template": "Tồn tại chi phí cấp đơn/kiện chưa quy thuộc hoặc thiếu liên kết gói hàng, khiến lợi nhuận trong phạm vi chưa hoàn chỉnh.",
        "steps": [
            "Kiểm tra dữ liệu liên kết mã đơn hàng – mã kiện hàng (package attribution).",
            "Rà soát và phê duyệt tiêu thức phân bổ (driver) cho các khoản chi phí chung chưa quy thuộc.",
        ],
    },
    "MONITOR_LOW_OBSERVATION": {
        "title": "Theo dõi thêm dữ liệu giao dịch trước khi điều chỉnh chính sách",
        "target": "OBSERVATION_DEPTH",
        "base_effort": 1,
        "default_priority": "Theo dõi thêm",
        "why_template": "Số ngày hoạt động hoặc số đơn hàng trong kỳ còn thấp, mức độ đại diện thống kê chưa đủ dày.",
        "steps": [
            "Theo dõi thêm số ngày hoạt động, số đơn hàng và sản lượng bán ra trong chu kỳ tiếp theo.",
            "Không coi mức quan sát thấp là căn cứ để tăng ngân sách quảng cáo hoặc mở rộng khuyến mãi.",
        ],
    },
    "REVIEW_MARGIN_GAP": {
        "title": "Đánh giá khoảng cách biên lợi nhuận so với mục tiêu cửa hàng",
        "target": "MARGIN_TARGET",
        "base_effort": 3,
        "default_priority": "Nên kiểm tra",
        "why_template": "Biên lợi nhuận thực tế đang thấp hơn ngưỡng mục tiêu nội bộ của shop dù chưa có khoản chi phí đơn lẻ nào vượt ngưỡng cảnh báo.",
        "steps": [
            "Đối chiếu biên lợi nhuận thực tế với mục tiêu cửa hàng trên từng cấu phần giá vốn và phí.",
            "Đánh giá lại cấu trúc định giá và mức độ tham gia khuyến mãi của SKU.",
        ],
    },
    "INSUFFICIENT_EVIDENCE_HOLD": {
        "title": "Bổ sung dữ liệu còn thiếu để hoàn thiện phạm vi tính lợi nhuận",
        "target": "DATA_COMPLETENESS",
        "base_effort": 1,
        "default_priority": "Chưa đủ căn cứ khuyến nghị",
        "why_template": "SKU đang thiếu dữ liệu bắt buộc (giá vốn, doanh thu hợp lệ hoặc phạm vi chi phí) nên chưa thể kết luận lợi nhuận hoàn chỉnh.",
        "steps": [
            "Bổ sung đầy đủ đơn giá vốn hợp lệ và các báo cáo phí còn thiếu trong phạm vi kỳ phân tích.",
            "Không suy diễn lợi nhuận hoàn chỉnh từ phần đóng góp một phần (partial contribution).",
        ],
    },
}


@dataclass
class ActionCandidate:
    action_type: str
    target: str
    title: str
    scope_key: Tuple[str, str, str]
    period_key: str
    currency: str
    metric_scope: str
    supporting_findings: List[str] = field(default_factory=list)
    evidence_refs: List[str] = field(default_factory=list)
    why: str = ""
    steps: List[str] = field(default_factory=list)
    preconditions: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    financial_impact: float = 0.0
    reliability_rank: int = 2  # 1: Xác minh dữ liệu/nghiêm trọng, 2: Đã xác minh đầy đủ, 3: Theo dõi mẫu nhỏ, 4: Thiếu dữ liệu
    priority_label: str = "Nên kiểm tra"
    priority_reasons: List[str] = field(default_factory=list)
    blocked_by: List[str] = field(default_factory=list)
    conflicts_resolved: List[str] = field(default_factory=list)


@dataclass
class UnifiedRecommendationPlan:
    sku_key: Tuple[str, str, str]
    period_key: str
    currency: str
    metric_scope: str
    primary_issue: str
    evidence_summary: List[str] = field(default_factory=list)
    actions: List[ActionCandidate] = field(default_factory=list)
    monitoring_items: List[str] = field(default_factory=list)
    insufficient_evidence_notes: List[str] = field(default_factory=list)
    resolved_conflicts: List[str] = field(default_factory=list)
    has_unreliable_data: bool = False
    is_incomplete_scope: bool = False


def _period_signature(period: Any) -> str:
    if period is None:
        return "UNKNOWN_PERIOD"
    s = getattr(period, "start", "")
    e = getattr(period, "end", "")
    b = getattr(period, "date_basis", "ORDER_DATE")
    return f"{s}..{e}|{b}"


def _build_candidate(
    action_type: str,
    scope_key: Tuple[str, str, str],
    period_key: str,
    currency: str,
    metric_scope: str,
    finding_id: str,
    evidence_refs: Sequence[str],
    limitations: Sequence[str],
    financial_impact: float = 0.0,
    custom_why: Optional[str] = None,
    custom_steps: Optional[Sequence[str]] = None,
    preconditions: Optional[Sequence[str]] = None,
    reliability_rank: int = 2,
    priority_label: Optional[str] = None,
) -> ActionCandidate:
    meta = ACTION_TAXONOMY[action_type]
    return ActionCandidate(
        action_type=action_type,
        target=meta["target"],
        title=meta["title"],
        scope_key=scope_key,
        period_key=period_key,
        currency=currency,
        metric_scope=metric_scope,
        supporting_findings=[finding_id],
        evidence_refs=[x for x in evidence_refs if x],
        why=custom_why or meta["why_template"],
        steps=list(custom_steps) if custom_steps is not None else list(meta["steps"]),
        preconditions=list(preconditions) if preconditions is not None else [],
        limitations=list(dict.fromkeys(limitations)),
        financial_impact=max(0.0, float(financial_impact)),
        reliability_rank=reliability_rank,
        priority_label=priority_label or meta["default_priority"],
    )


def _extract_evidence_refs(f: Any) -> List[str]:
    ev = getattr(f, "evidence", None) or {}
    return [f"{k}: {v}" for k, v in ev.items()]


def _has_anomaly_or_incomplete(r: Any, sku_findings: Sequence[Any]) -> Tuple[bool, bool, bool]:
    """Returns (has_r08_or_data_anomaly, is_incomplete, has_unallocated)."""
    rule_ids = {getattr(f, "rule_id", "") for f in sku_findings}
    has_r08 = "R08" in rule_ids
    status_val = str(getattr(getattr(r, "status", None), "value", getattr(r, "status", ""))).upper()
    lims = [x.lower() for x in (getattr(r, "limitations", None) or [])]
    has_unallocated = any("chưa quy thuộc" in x or "unallocated" in x for x in lims)
    is_incomplete = (
        not getattr(r, "eligible", False)
        or status_val in ("INCOMPLETE", "BLOCKED", "NOT_DEFINED", "NO_SALES")
        or any("chưa đủ" in x or "incomplete" in x for x in lims)
    )
    return has_r08, is_incomplete, has_unallocated


def _generate_candidates_for_finding(
    f: Any,
    r: Any,
    period_key: str,
    currency: str,
    metric_scope: str,
    has_r08: bool,
    is_incomplete: bool,
    has_unallocated: bool,
) -> List[ActionCandidate]:
    rid = getattr(f, "rule_id", "")
    sku_key = getattr(f, "sku_key", getattr(r, "key", ("", "", "")))
    ev_refs = _extract_evidence_refs(f)
    lims = list(getattr(f, "limitations", None) or [])
    rev = float(getattr(r, "revenue", None) or 0)
    net_cogs = float(((getattr(r, "cogs", None) or Z) - (getattr(r, "cogs_reversal", None) or Z)) if getattr(r, "cogs", None) is not None else 0)
    ev_costs = getattr(r, "event_costs", None) or {}
    positive_costs = sorted([(k, float(v)) for k, v in ev_costs.items() if v is not None and float(v) > 0], key=lambda x: x[1], reverse=True)
    fee_tot = sum(v for _, v in positive_costs)
    loss_amt = abs(float(getattr(r, "scoped_profit", None) or 0)) if float(getattr(r, "scoped_profit", None) or 0) < 0 else 0.0

    # Nếu R08 (Data / Metric Anomaly): ưu tiên xác minh nguồn dữ liệu trước tiên
    if rid == "R08":
        return [
            _build_candidate(
                "VERIFY_REVENUE_BASIS",
                sku_key,
                period_key,
                currency,
                metric_scope,
                "R08",
                ev_refs,
                lims,
                financial_impact=max(rev, loss_amt, fee_tot),
                custom_why="Phát hiện bất thường dữ liệu nguồn (R08); cần xác minh tính chính xác của bản ghi trước khi dựa vào chỉ số tài chính để hành động.",
                custom_steps=[
                    "Kiểm tra trường dữ liệu nguồn, định dạng dấu (+/-) và tác động tài chính của từng bản ghi.",
                    "Đối chiếu bản ghi trùng lặp và khóa liên kết (join) giữa báo cáo đơn hàng và báo cáo thanh toán.",
                    "Không tự ý đảo dấu hoặc xóa điểm ngoại lai (outlier) khi chưa đối chiếu chứng từ gốc.",
                ],
                reliability_rank=1,
                priority_label="Ưu tiên xác minh",
            )
        ]

    # Nếu R08 đang ảnh hưởng chỉ số đầu vào hoặc phạm vi chưa hoàn chỉnh -> chặn sinh action dựa trên full profit
    if has_r08:
        return []

    if is_incomplete or has_unallocated:
        cands: List[ActionCandidate] = []
        if has_unallocated:
            cands.append(
                _build_candidate(
                    "CHECK_PACKAGE_ATTRIBUTION",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    rid,
                    ev_refs,
                    lims,
                    financial_impact=fee_tot,
                    reliability_rank=1,
                    priority_label="Ưu tiên xác minh",
                )
            )
        if is_incomplete:
            cands.append(
                _build_candidate(
                    "INSUFFICIENT_EVIDENCE_HOLD",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    rid,
                    ev_refs,
                    lims,
                    financial_impact=rev,
                    reliability_rank=4,
                    priority_label="Chưa đủ căn cứ khuyến nghị",
                )
            )
        return cands

    out: List[ActionCandidate] = []

    if rid == "R01":
        # Chỉ tạo action cho thành phần thực sự đóng góp đáng kể vào khoản lỗ
        if net_cogs > 0 and (rev <= 0 or net_cogs / rev >= 0.45 or net_cogs >= fee_tot):
            out.append(
                _build_candidate(
                    "VERIFY_UNIT_COST",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R01",
                    ev_refs,
                    lims,
                    financial_impact=net_cogs,
                    preconditions=["Xác nhận liên kết SKU nội bộ (SKU crosswalk) hợp lệ"],
                    reliability_rank=1,
                    priority_label="Ưu tiên xác minh",
                )
            )
        for comp_k, comp_v in positive_costs:
            if rev > 0 and comp_v / rev < 0.05 and comp_v < loss_amt * 0.25:
                continue
            if comp_k in ("commission", "service_fee"):
                out.append(
                    _build_candidate(
                        "INSPECT_COMMISSION",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R01",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        preconditions=["Xác nhận cơ sở doanh thu hợp lệ (Approved Revenue)"],
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k in ("shipping_seller", "carrier_shipping"):
                out.append(
                    _build_candidate(
                        "REVIEW_SELLER_SHIPPING",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R01",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        preconditions=["Xác nhận liên kết đơn hàng – kiện hàng (package attribution)"],
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k in ("seller_voucher", "discount", "promo"):
                out.append(
                    _build_candidate(
                        "REVIEW_SELLER_DISCOUNT",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R01",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k == "affiliate":
                out.append(
                    _build_candidate(
                        "CHECK_AFFILIATE_COST",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R01",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
        if not out and (net_cogs > 0 or fee_tot > 0):
            primary_type = "VERIFY_UNIT_COST" if net_cogs >= fee_tot else "INSPECT_COMMISSION"
            out.append(
                _build_candidate(
                    primary_type,
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R01",
                    ev_refs,
                    lims,
                    financial_impact=max(net_cogs, fee_tot, loss_amt),
                    reliability_rank=1,
                    priority_label="Ưu tiên xác minh",
                )
            )

    elif rid == "R02":
        # R02 tái sử dụng action theo component nổi bật để deduplicate với R01/R03/R04
        if rev > 0 and net_cogs / rev >= 0.55:
            out.append(
                _build_candidate(
                    "VERIFY_UNIT_COST",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R02",
                    ev_refs,
                    lims,
                    financial_impact=net_cogs,
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )
        elif positive_costs and rev > 0 and positive_costs[0][1] / rev >= 0.10:
            top_k, top_v = positive_costs[0]
            mapped = {
                "commission": "INSPECT_COMMISSION",
                "service_fee": "INSPECT_COMMISSION",
                "shipping_seller": "REVIEW_SELLER_SHIPPING",
                "carrier_shipping": "REVIEW_SELLER_SHIPPING",
                "seller_voucher": "REVIEW_SELLER_DISCOUNT",
                "discount": "REVIEW_SELLER_DISCOUNT",
                "promo": "REVIEW_SELLER_DISCOUNT",
                "affiliate": "CHECK_AFFILIATE_COST",
            }.get(top_k, "INSPECT_COMMISSION")
            out.append(
                _build_candidate(
                    mapped,
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R02",
                    ev_refs,
                    lims,
                    financial_impact=top_v,
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )
        else:
            out.append(
                _build_candidate(
                    "REVIEW_MARGIN_GAP",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R02",
                    ev_refs,
                    lims,
                    financial_impact=max(0.0, rev * 0.05),
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )

    elif rid == "R03":
        for comp_k, comp_v in positive_costs:
            if rev > 0 and comp_v / rev < 0.05:
                continue
            if comp_k in ("commission", "service_fee"):
                out.append(
                    _build_candidate(
                        "INSPECT_COMMISSION",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R03",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        preconditions=["Xác nhận cơ sở doanh thu hợp lệ (Approved Revenue)"],
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k in ("shipping_seller", "carrier_shipping"):
                out.append(
                    _build_candidate(
                        "REVIEW_SELLER_SHIPPING",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R03",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        preconditions=["Xác nhận liên kết đơn hàng – kiện hàng (package attribution)"],
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k in ("seller_voucher", "discount", "promo"):
                out.append(
                    _build_candidate(
                        "REVIEW_SELLER_DISCOUNT",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R03",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )
            elif comp_k == "affiliate":
                out.append(
                    _build_candidate(
                        "CHECK_AFFILIATE_COST",
                        sku_key,
                        period_key,
                        currency,
                        metric_scope,
                        "R03",
                        ev_refs,
                        lims,
                        financial_impact=comp_v,
                        reliability_rank=2,
                        priority_label="Nên kiểm tra",
                    )
                )

    elif rid == "R04":
        if net_cogs > 0:
            out.append(
                _build_candidate(
                    "VERIFY_UNIT_COST",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R04",
                    ev_refs,
                    lims,
                    financial_impact=net_cogs,
                    preconditions=["Xác nhận liên kết SKU nội bộ (SKU crosswalk) hợp lệ"],
                    reliability_rank=1,
                    priority_label="Ưu tiên xác minh",
                )
            )

    elif rid == "R05":
        # High Revenue, Low Profit: kết hợp evidence chi phí, không bao giờ khuyên tăng sales volume
        if net_cogs > 0 and (rev <= 0 or net_cogs / rev >= 0.55):
            out.append(
                _build_candidate(
                    "VERIFY_UNIT_COST",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R05",
                    ev_refs,
                    lims,
                    financial_impact=net_cogs,
                    custom_why="SKU có doanh thu đáng chú ý nhưng lợi nhuận thấp; giá vốn đang chiếm tỷ trọng lớn làm giảm hiệu quả sinh lời trên quy mô doanh thu hiện tại.",
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )
        if fee_tot > 0 and (rev <= 0 or fee_tot / rev >= 0.18):
            top_k = positive_costs[0][0] if positive_costs else "commission"
            mapped = "REVIEW_SELLER_DISCOUNT" if top_k in ("seller_voucher", "discount", "promo") else "INSPECT_COMMISSION"
            out.append(
                _build_candidate(
                    mapped,
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R05",
                    ev_refs,
                    lims,
                    financial_impact=fee_tot,
                    custom_why="SKU đạt doanh thu cao nhưng chi phí sàn/khuyến mãi bào mòn phần lớn lợi nhuận; cần rà soát trước khi mở rộng quy mô bán hàng.",
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )

    elif rid == "R06":
        out.append(
            _build_candidate(
                "REVIEW_CHANNEL_FEE_MIX",
                sku_key,
                period_key,
                currency,
                metric_scope,
                "R06",
                ev_refs,
                lims,
                financial_impact=max(fee_tot, loss_amt, rev * 0.08),
                reliability_rank=2,
                priority_label="Nên kiểm tra",
            )
        )

    elif rid == "R07":
        ship_tot = float((ev_costs.get("shipping_seller", Z) or Z) + (ev_costs.get("carrier_shipping", Z) or Z))
        if ship_tot > 0:
            out.append(
                _build_candidate(
                    "REVIEW_SELLER_SHIPPING",
                    sku_key,
                    period_key,
                    currency,
                    metric_scope,
                    "R07",
                    ev_refs,
                    lims,
                    financial_impact=ship_tot,
                    preconditions=["Xác nhận liên kết đơn hàng – kiện hàng (package attribution)"],
                    reliability_rank=2,
                    priority_label="Nên kiểm tra",
                )
            )

    elif rid == "R09":
        out.append(
            _build_candidate(
                "REVIEW_RETURN_COHORT",
                sku_key,
                period_key,
                currency,
                metric_scope,
                "R09",
                ev_refs,
                lims,
                financial_impact=max(loss_amt, rev * 0.10),
                preconditions=["Xác nhận trạng thái nhập kho & khả năng bán lại trước khi xét hoàn nhập COGS"],
                reliability_rank=1,
                priority_label="Ưu tiên xác minh",
            )
        )

    return out



def _fmt_vnd_val(v: float) -> str:
    sign = "-" if v < 0 else ""
    return f"{sign}{abs(v):,.0f}đ".replace(",", ".")


def _enrich_candidate_with_sku_context(cand: ActionCandidate, r: Any, th: Any) -> ActionCandidate:
    """Cá nhân hóa nội dung chẩn đoán & rà soát theo đúng số liệu thực tế của SKU (không dùng câu mẫu chung chung)."""
    rev = float(getattr(r, "revenue", None) or 0)
    qty = float(getattr(r, "quantity", None) or 0)
    orders = int(getattr(r, "order_count", 0) or 0)
    unit_rev = (rev / qty) if qty > 0 else 0.0
    net_cogs = float(((getattr(r, "cogs", None) or Z) - (getattr(r, "cogs_reversal", None) or Z)) if getattr(r, "cogs", None) is not None else 0)
    unit_cogs = (net_cogs / qty) if qty > 0 else 0.0
    gross_after_cogs = rev - net_cogs
    unit_gross = (gross_after_cogs / qty) if qty > 0 else 0.0
    prof = float(getattr(r, "scoped_profit", None) or 0)
    ev_costs = getattr(r, "event_costs", None) or {}

    comm_v = float(ev_costs.get("commission", Z) or Z) + float(ev_costs.get("service_fee", Z) or Z)
    ship_v = float(ev_costs.get("shipping_seller", Z) or Z) + float(ev_costs.get("carrier_shipping", Z) or Z)
    disc_v = float(ev_costs.get("seller_voucher", Z) or Z) + float(ev_costs.get("discount", Z) or Z) + float(ev_costs.get("promo", Z) or Z)
    aff_v = float(ev_costs.get("affiliate", Z) or Z)

    if cand.action_type == "VERIFY_UNIT_COST" and rev > 0:
        cogs_pct = net_cogs / rev * 100.0
        target_cogs_th = float(getattr(th, "high_cogs_share", None) or D("0.65")) * 100.0
        cand.title = f"Rà soát giá vốn ({cogs_pct:.1f}% doanh thu) & biên gộp trên mỗi sản phẩm"
        cand.why = (
            f"Với đơn giá thực thu bình quân {_fmt_vnd_val(unit_rev)}/sp nhưng giá vốn đã chiếm {_fmt_vnd_val(unit_cogs)}/sp ({cogs_pct:.1f}% doanh thu, vượt ngưỡng {target_cogs_th:.0f}%), "
            f"mỗi sản phẩm bán ra chỉ còn lại {_fmt_vnd_val(unit_gross)} để gánh toàn bộ phí sàn và vận chuyển."
        )
        cand.steps = [
            f"Đối chiếu mức giá vốn {_fmt_vnd_val(unit_cogs)}/sp trong danh mục với giá nhập thực tế gần nhất, đơn vị tiền tệ và ngày hiệu lực.",
            f"Xác nhận liên kết mã SKU sàn sang đúng biến thể/quy cách đóng gói nội bộ (tránh gán nhầm giá vốn của combo hoặc quy cách lớn hơn).",
            f"Đánh giá dư địa giá bán: với dư địa sau giá vốn chỉ còn {_fmt_vnd_val(unit_gross)}/sp, cần rà soát lại mức giá niêm yết hoặc điều kiện đàm phán giá nhập.",
        ]
        cand.evidence_refs = [
            f"Giá vốn kỳ phân tích: {_fmt_vnd_val(net_cogs)} ({cogs_pct:.1f}% doanh thu · bình quân {_fmt_vnd_val(unit_cogs)}/sp)",
            f"Phần đóng góp còn lại sau giá vốn: {_fmt_vnd_val(gross_after_cogs)} ({_fmt_vnd_val(unit_gross)}/sp)",
        ]

    elif cand.action_type == "INSPECT_COMMISSION" and rev > 0:
        comm_pct = comm_v / rev * 100.0
        unit_comm = (comm_v / qty) if qty > 0 else 0.0
        cand.title = f"Kiểm tra cấu trúc phí sàn ({comm_pct:.1f}% doanh thu · {_fmt_vnd_val(unit_comm)}/sp)"
        if gross_after_cogs > 0 and comm_v > gross_after_cogs:
            cand.why = (
                f"Khoản phí hoa hồng & dịch vụ sàn {_fmt_vnd_val(comm_v)} ({comm_pct:.1f}% doanh thu) đã vượt quá toàn bộ phần đóng góp sau giá vốn ({_fmt_vnd_val(gross_after_cogs)}), "
                f"trực tiếp đẩy kết quả của SKU từ lãi sang lỗ {_fmt_vnd_val(abs(comm_v - gross_after_cogs))} ngay trước khi tính phí vận chuyển."
            )
        else:
            cand.why = (
                f"Phí hoa hồng và dịch vụ sàn đang ngốn {_fmt_vnd_val(comm_v)} ({comm_pct:.1f}% doanh thu, tương đương {_fmt_vnd_val(unit_comm)}/sp), "
                f"thu hẹp đáng kể phần lợi nhuận còn lại sau giá vốn."
            )
        cand.steps = [
            f"Kiểm tra chi tiết các gói dịch vụ sàn (Freeship Xtra, Voucher Xtra, phí cố định ngành hàng) đang áp dụng cho SKU này trong {orders} đơn hàng.",
            "Xác nhận trên báo cáo đối soát không có hiện tượng cộng trùng giữa dòng tổng phí sàn và các dòng phí thành phần.",
            f"Đối chiếu hiệu quả chuyển đổi của các gói phí đang bật so với mức thu thực tế {_fmt_vnd_val(unit_rev)}/sp.",
        ]
        cand.evidence_refs = [
            f"Phí hoa hồng & dịch vụ sàn: {_fmt_vnd_val(comm_v)} ({comm_pct:.1f}% doanh thu · {_fmt_vnd_val(unit_comm)}/sp)",
            f"Đóng góp sau giá vốn trước phí: {_fmt_vnd_val(gross_after_cogs)}",
        ]

    elif cand.action_type == "REVIEW_SELLER_SHIPPING" and rev > 0:
        ship_pct = ship_v / rev * 100.0
        unit_ship = (ship_v / qty) if qty > 0 else 0.0
        ship_per_ord = (ship_v / orders) if orders > 0 else 0.0
        ship_th = float(getattr(th, "high_shipping_share", None) or D("0.10")) * 100.0
        cand.title = f"Rà soát chi phí vận chuyển shop chịu ({ship_pct:.1f}% doanh thu · {_fmt_vnd_val(ship_per_ord)}/đơn)"
        cand.why = (
            f"Phí vận chuyển người bán chịu lên tới {_fmt_vnd_val(ship_v)} ({ship_pct:.1f}% doanh thu — vượt ngưỡng {ship_th:.0f}%), "
            f"bình quân {_fmt_vnd_val(ship_per_ord)}/đơn trên giá trị đơn trung bình {_fmt_vnd_val(rev / max(orders, 1))}/đơn, làm bào mòn mạnh lợi nhuận."
        )
        cand.steps = [
            f"Kiểm tra cấu hình hỗ trợ vận chuyển và ngưỡng đơn tối thiểu được freeship (hiện phí ship shop chịu đang chiếm {_fmt_vnd_val(unit_ship)}/sp).",
            "Đối chiếu trọng lượng/kích thước khai báo của sản phẩm với mức cước thực tế đơn vị vận chuyển thu.",
            "Rà soát cách phân bổ phí vận chuyển cấp kiện hàng xuống từng SKU đối với các đơn mua nhiều sản phẩm.",
        ]
        cand.evidence_refs = [
            f"Phí vận chuyển người bán chịu: {_fmt_vnd_val(ship_v)} ({ship_pct:.1f}% doanh thu · vượt ngưỡng {ship_th:.0f}%)",
            f"Mức chịu phí bình quân: {_fmt_vnd_val(ship_per_ord)}/đơn ({orders} đơn hàng)",
        ]

    elif cand.action_type == "REVIEW_SELLER_DISCOUNT" and rev > 0:
        disc_pct = disc_v / rev * 100.0
        cand.title = f"Rà soát mức tài trợ voucher & khuyến mãi ({disc_pct:.1f}% doanh thu)"
        cand.why = (
            f"Các khoản voucher/chiết khấu do shop tự tài trợ đang chiếm {_fmt_vnd_val(disc_v)} ({disc_pct:.1f}% doanh thu), "
            f"làm giảm trực tiếp giá bán thực thu và kéo lợi nhuận ròng xuống {_fmt_vnd_val(prof)}."
        )
        cand.steps = [
            "Tách bạch phần voucher do shop tài trợ với phần trợ giá của sàn trên báo cáo quyết toán.",
            "Rà soát các mã giảm giá chồng tầng (voucher shop + combo khuyến mãi) khiến giá thực thu thấp hơn điểm hòa vốn.",
        ]
        cand.evidence_refs = [
            f"Khuyến mãi / Voucher shop tài trợ: {_fmt_vnd_val(disc_v)} ({disc_pct:.1f}% doanh thu)",
        ]

    elif cand.action_type == "CHECK_AFFILIATE_COST" and rev > 0:
        aff_pct = aff_v / rev * 100.0
        cand.title = f"Rà soát chi phí tiếp thị liên kết Affiliate ({aff_pct:.1f}% doanh thu)"
        cand.why = (
            f"Hoa hồng Affiliate phát sinh {_fmt_vnd_val(aff_v)} ({aff_pct:.1f}% doanh thu) trong khi biên gộp sau giá vốn chỉ đạt {_fmt_vnd_val(gross_after_cogs)}."
        )
        cand.evidence_refs = [
            f"Phí tiếp thị liên kết (Affiliate): {_fmt_vnd_val(aff_v)} ({aff_pct:.1f}% doanh thu)",
        ]

    return cand


def orchestrate_sku_plan(
    r: Any,
    sku_findings: Sequence[Any],
    period: Any = None,
    th: Any = None,
) -> UnifiedRecommendationPlan:
    """Thực thi 8 bước thuật toán hợp nhất hành động cho đúng phạm vi một SKU."""
    sku_key = getattr(r, "key", ("", "", ""))
    period_key = _period_signature(period)
    currency = getattr(r, "currency", None) or "VND"
    metric_scope = getattr(r, "calculation_version", None) or "SCOPED_PROFIT_V1"

    # Step 1 — Collect: chỉ lấy findings thuộc đúng SKU và scope hiện tại
    scoped_findings = [f for f in sku_findings if getattr(f, "sku_key", None) == sku_key]

    # Step 2 — Evidence Gate
    has_r08, is_incomplete, has_unallocated = _has_anomaly_or_incomplete(r, scoped_findings)
    order_cnt = int(getattr(r, "order_count", 0) or 0)
    min_orders = int(getattr(th, "min_orders_for_action", 3) or 3)
    low_obs = getattr(r, "eligible", False) and (getattr(r, "revenue", None) or Z) > 0 and order_cnt < min_orders

    # Step 3 — Generate Action Candidates
    raw_candidates: List[ActionCandidate] = []
    for f in scoped_findings:
        raw_candidates.extend(
            _generate_candidates_for_finding(
                f,
                r,
                period_key,
                currency,
                metric_scope,
                has_r08=has_r08,
                is_incomplete=is_incomplete,
                has_unallocated=has_unallocated,
            )
        )

    # Nếu SKU đủ điều kiện tính nhưng lượng đơn quan sát thấp (Low Observation) -> thêm tín hiệu theo dõi
    if low_obs and not has_r08 and not is_incomplete:
        obs_ev = [f"Số đơn quan sát trong kỳ: {order_cnt} đơn (thấp hơn ngưỡng {min_orders} đơn)"]
        obs_lim = [f"Mức độ đại diện của kỳ còn hạn chế do mới phát sinh {order_cnt} đơn hàng."]
        raw_candidates.append(
            _build_candidate(
                "MONITOR_LOW_OBSERVATION",
                sku_key,
                period_key,
                currency,
                metric_scope,
                "LOW_OBS",
                obs_ev,
                obs_lim,
                financial_impact=0.0,
                reliability_rank=3,
                priority_label="Theo dõi thêm",
            )
        )

    # Step 4 — Deduplicate (hợp nhất khi cùng action_type + target + scope + period + currency + metric_scope)
    merged_map: Dict[Tuple[str, str, Tuple[str, str, str], str, str, str], ActionCandidate] = {}
    for cand in raw_candidates:
        dedup_key = (
            cand.action_type,
            cand.target,
            cand.scope_key,
            cand.period_key,
            cand.currency,
            cand.metric_scope,
        )
        if dedup_key not in merged_map:
            merged_map[dedup_key] = cand
        else:
            existing = merged_map[dedup_key]
            for fid in cand.supporting_findings:
                if fid not in existing.supporting_findings:
                    existing.supporting_findings.append(fid)
            for ref in cand.evidence_refs:
                if ref not in existing.evidence_refs:
                    existing.evidence_refs.append(ref)
            for lim in cand.limitations:
                if lim not in existing.limitations:
                    existing.limitations.append(lim)
            for pre in cand.preconditions:
                if pre not in existing.preconditions:
                    existing.preconditions.append(pre)
            for stp in cand.steps:
                if stp not in existing.steps:
                    existing.steps.append(stp)
            existing.financial_impact = max(existing.financial_impact, cand.financial_impact)
            if cand.reliability_rank < existing.reliability_rank:
                existing.reliability_rank = cand.reliability_rank
                existing.priority_label = cand.priority_label

    actions = [_enrich_candidate_with_sku_context(act, r, th) for act in merged_map.values()]
    present_types: Set[str] = {a.action_type for a in actions}

    # Step 5 — Dependency Check
    for act in actions:
        if act.action_type in ("INSPECT_COMMISSION", "REVIEW_SELLER_SHIPPING", "REVIEW_SELLER_DISCOUNT", "CHECK_AFFILIATE_COST"):
            if "VERIFY_REVENUE_BASIS" in present_types:
                act.blocked_by.append("Xác minh cơ sở doanh thu & dữ liệu nguồn trước khi đánh giá tỷ trọng phí.")
        if act.action_type == "REVIEW_SELLER_SHIPPING" and "CHECK_PACKAGE_ATTRIBUTION" in present_types:
            act.blocked_by.append("Xác minh liên kết đơn hàng – kiện hàng trước khi phân bổ phí vận chuyển.")
        if act.action_type == "VERIFY_UNIT_COST" and "REVIEW_RETURN_COHORT" in present_types:
            act.preconditions.append("Kiểm tra trạng thái hàng hoàn nhập kho trước khi điều chỉnh hoàn nhập COGS.")

    # Step 6 — Conflict Detection & Resolution
    resolved_conflicts: List[str] = []
    rule_set = {getattr(f, "rule_id", "") for f in scoped_findings}

    # Conflict 1: R05 + R09 -> ưu tiên kiểm tra hoàn trả trước khi cân nhắc mở rộng bán hàng
    if "R05" in rule_set and "R09" in rule_set:
        resolved_conflicts.append(
            "Đã ưu tiên kiểm tra tín hiệu hoàn/trả hàng (R09) trước mọi đánh giá mở rộng bán hàng trên SKU doanh thu cao (R05); không gán nguyên nhân hoàn hàng cho quảng cáo hoặc chất lượng sản phẩm khi thiếu bằng chứng quy thuộc."
        )
        for act in actions:
            if act.action_type == "REVIEW_RETURN_COHORT":
                act.reliability_rank = 1
                act.priority_label = "Ưu tiên xác minh"
                act.conflicts_resolved.append("Ưu tiên kiểm tra cohort hoàn trả trước khi mở rộng bán hàng (R05 + R09).")

    # Conflict 2: R01 + Low Observation -> nhấn mạnh âm trên giao dịch đã quan sát nhưng mẫu còn mỏng, chặn khuyến nghị tăng ads/promo
    if "R01" in rule_set and low_obs:
        resolved_conflicts.append(
            f"Ghi nhận lợi nhuận âm trên {order_cnt} đơn đã quan sát nhưng độ dày dữ liệu còn hạn chế; không khuyến nghị tăng quảng cáo hoặc khuyến mãi để kéo sản lượng khi chưa xác minh unit economics."
        )
        for act in actions:
            if act.action_type != "MONITOR_LOW_OBSERVATION" and act.priority_label == "Nên kiểm tra":
                act.priority_label = "Ưu tiên xác minh"
            act.limitations.append(
                f"Lợi nhuận âm tính trên {order_cnt} giao dịch đã quan sát; mức độ đại diện của kỳ còn hạn chế."
            )

    # Conflict 3: R06 (Channel Margin Gap) -> không tự đề xuất chuyển volume giữa hai kênh
    if "R06" in rule_set:
        resolved_conflicts.append(
            "Đã phát hiện chênh lệch biên lợi nhuận giữa hai kênh hợp lệ (R06): chỉ đề xuất đối chiếu cấu trúc giá và chi phí từng kênh, không tự động khuyến nghị chuyển dịch sản lượng."
        )

    # Conflict 4: R08 anomaly -> tạm dừng toàn bộ khuyến nghị hành động phụ thuộc chỉ số chưa đáng tin
    if has_r08:
        resolved_conflicts.append(
            "Tạm hoãn các hành động tối ưu giá vốn/phí do phát hiện bất thường dữ liệu nguồn (R08); chỉ giữ bước xác minh tính toàn vẹn dữ liệu."
        )

    # Conflict 5: UNALLOCATED / INCOMPLETE -> không công bố lợi nhuận hoàn chỉnh
    if has_unallocated or is_incomplete:
        resolved_conflicts.append(
            "Phạm vi chi phí chưa hoàn chỉnh (INCOMPLETE / UNALLOCATED): không mặc định chi phí chưa quy thuộc bằng 0 và không xếp hạng như lợi nhuận hoàn chỉnh."
        )

    # Step 7 — Prioritize (giải thích minh bạch, không dùng điểm số bí mật)
    effort_lookup = {k: v["base_effort"] for k, v in ACTION_TAXONOMY.items()}
    actions.sort(
        key=lambda a: (
            a.reliability_rank,
            -a.financial_impact,
            -len(a.supporting_findings),
            effort_lookup.get(a.action_type, 2),
            a.action_type,
        )
    )

    for rank_idx, act in enumerate(actions, start=1):
        reasons = [f"Thứ tự #{rank_idx} · Mức độ: {act.priority_label}"]
        if act.reliability_rank == 1:
            reasons.append("Liên quan trực tiếp đến độ tin cậy dữ liệu hoặc khoản mục gây áp lực tài chính trọng yếu.")
        elif act.reliability_rank == 2:
            reasons.append("Dữ liệu trong phạm vi đã đủ điều kiện xác minh.")
        elif act.reliability_rank == 3:
            reasons.append("Số lượng đơn quan sát còn ít, cần theo dõi thêm.")
        else:
            reasons.append("Thiếu dữ liệu đầu vào bắt buộc.")
        if act.financial_impact > 0:
            reasons.append(f"Quy mô khoản mục liên quan: {act.financial_impact:,.0f}đ.".replace(",", "."))
        if len(act.supporting_findings) > 1:
            reasons.append(f"Hợp nhất từ {len(act.supporting_findings)} phát hiện ({', '.join(act.supporting_findings)}).")
        act.priority_reasons = reasons

    # Step 8 — Generate Unified Plan
    if not scoped_findings and not actions:
        primary_issue = "Không phát hiện bất thường tài chính trong phạm vi dữ liệu hiện tại."
    elif has_r08:
        primary_issue = "Cần xác minh độ tin cậy dữ liệu nguồn trước khi đánh giá hiệu quả lợi nhuận."
    elif is_incomplete or has_unallocated:
        primary_issue = "Phạm vi dữ liệu chi phí chưa đầy đủ để kết luận lợi nhuận ròng hoàn chỉnh."
    else:
        primary_issue = " · ".join(dict.fromkeys(getattr(f, "issue", "") for f in scoped_findings if getattr(f, "issue", "")))

    evidence_summary: List[str] = []
    for f in scoped_findings:
        for k_ev, v_ev in (getattr(f, "evidence", None) or {}).items():
            line = f"[{getattr(f, 'rule_id', '')}] {k_ev}: {v_ev}"
            if line not in evidence_summary:
                evidence_summary.append(line)

    monitoring_items: List[str] = []
    for act in actions:
        if act.priority_label == "Theo dõi thêm":
            monitoring_items.append(f"{act.title}: {act.why}")
    if low_obs and not monitoring_items:
        monitoring_items.append(f"Theo dõi thêm sản lượng và số đơn hàng (hiện mới có {order_cnt} đơn trong kỳ).")

    insufficient_notes: List[str] = []
    for act in actions:
        if act.priority_label == "Chưa đủ căn cứ khuyến nghị":
            insufficient_notes.append(f"{act.title}: {act.why}")
    for lim in getattr(r, "limitations", None) or []:
        if lim not in insufficient_notes:
            insufficient_notes.append(lim)

    return UnifiedRecommendationPlan(
        sku_key=sku_key,
        period_key=period_key,
        currency=currency,
        metric_scope=metric_scope,
        primary_issue=primary_issue,
        evidence_summary=evidence_summary,
        actions=actions,
        monitoring_items=monitoring_items,
        insufficient_evidence_notes=insufficient_notes,
        resolved_conflicts=resolved_conflicts,
        has_unreliable_data=has_r08,
        is_incomplete_scope=(is_incomplete or has_unallocated),
    )


def orchestrate_all(
    results: Sequence[Any],
    findings: Sequence[Any],
    period: Any = None,
    th: Any = None,
) -> Dict[Tuple[str, str, str], UnifiedRecommendationPlan]:
    """Tạo UnifiedRecommendationPlan tách biệt cho từng SKU & scope (không bao giờ trộn chéo SKU hay kỳ)."""
    plans: Dict[Tuple[str, str, str], UnifiedRecommendationPlan] = {}
    for r in results:
        sk = getattr(r, "key", None)
        if sk is None:
            continue
        sk_findings = [f for f in findings if getattr(f, "sku_key", None) == sk]
        plans[sk] = orchestrate_sku_plan(r, sk_findings, period=period, th=th)
    return plans
