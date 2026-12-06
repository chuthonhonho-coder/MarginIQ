"""Diagnostic rule engine adhering strictly to MarginIQ Diagnostic Interpretation & Action Specification."""
from dataclasses import dataclass, field
from decimal import Decimal as D
from typing import Any, Dict, List, Optional, Tuple

Z = D(0)

COMP_VN = {
    "commission": "Phí hoa hồng sàn",
    "service_fee": "Phí dịch vụ sàn",
    "shipping_seller": "Phí vận chuyển người bán chịu",
    "carrier_shipping": "Phí vận chuyển đơn vị giao hàng",
    "seller_voucher": "Khuyến mãi / Voucher người bán tài trợ",
    "discount": "Chiết khấu người bán tài trợ",
    "promo": "Phí chương trình khuyến mãi",
    "ads": "Chi phí quảng cáo",
    "affiliate": "Phí tiếp thị liên kết (Affiliate)",
    "adjustment": "Điều chỉnh / Hoàn phí",
}


def _vnd(v: Optional[D]) -> str:
    if v is None:
        return "—"
    sign = "-" if v < 0 else ""
    return f"{sign}{abs(v):,.0f}đ".replace(",", ".")


def _pct(ratio: Optional[D]) -> str:
    if ratio is None:
        return "—"
    return f"{float(ratio) * 100:.1f}%".replace(".", ",")


def _pp(diff_ratio: D) -> str:
    return f"{abs(float(diff_ratio)) * 100:.1f}".replace(".", ",")


def _comp_label(k: str) -> str:
    return COMP_VN.get(k, k.replace("_", " ").capitalize())


@dataclass
class Thresholds:
    version: str = "th-1"
    target_margin: Optional[D] = D("0.15")
    min_orders_for_action: int = 3
    high_cogs_share: Optional[D] = D("0.65")
    high_fee_share: Optional[D] = D("0.22")
    high_shipping_share: Optional[D] = D("0.10")
    high_return_rate: Optional[D] = D("0.10")
    channel_gap_pp: D = D("0.08")
    approved_revenue: Any = None
    benchmark_min_population: Any = None
    channel_gap: Any = None
    cost: Any = None
    cost_share_warning: Any = None
    fee_coverage_confirmed: Any = None
    fee_share_warning: Any = None
    low_obs_min_days: Any = None
    low_obs_min_orders: Any = None
    missing_cost_skus: Any = None
    missing_fee_by_sku: Any = None
    orders_without_fee_events: Any = None
    return_cohort_mature: Any = None
    return_rate_threshold: Any = None
    returns: Any = None
    revenue: Any = None
    revenue_basis_approved: Any = None
    revenue_def: Any = None
    top_revenue_share: Any = None
    unit_cost: Any = None
    warning_margin: Any = None

    def __post_init__(self):
        if getattr(self, "low_obs_min_orders", None) is not None:
            self.min_orders_for_action = int(self.low_obs_min_orders)
        if getattr(self, "cost_share_warning", None) is not None:
            self.high_cogs_share = self.cost_share_warning
        if getattr(self, "fee_share_warning", None) is not None:
            self.high_fee_share = self.fee_share_warning
        if getattr(self, "channel_gap", None) is not None:
            self.channel_gap_pp = self.channel_gap

@dataclass
class Finding:
    rule_id: str
    sku_key: Tuple[str, str, str]
    issue: str
    evidence: Dict[str, str]
    interpretation: str
    suggested_action: Optional[str]
    limitations: List[str] = field(default_factory=list)
    action_level: str = "ACTIONABLE"
    metric: Dict[str, object] = field(default_factory=dict)


@dataclass
class DiagnosticsOutput:
    findings: List[Finding] = field(default_factory=list)
    not_evaluated: List[Any] = field(default_factory=list)


DiagnosticReport = DiagnosticsOutput


def _dynamic_limitations(r: Any, rev: D, extra: Optional[List[str]] = None) -> List[str]:
    lims: List[str] = []
    if getattr(r, "cogs", None) is not None:
        lims.append(
            "Giá vốn được tính theo cơ sở giá hiện hành (Current Cost), không đại diện cho giá nhập lịch sử tại thời điểm từng giao dịch phát sinh."
        )
    ev_costs = getattr(r, "event_costs", {}) or {}
    has_discount = any(k in ev_costs and ev_costs[k] > 0 for k in ("seller_voucher", "discount", "promo"))
    if not has_discount:
        lims.append(
            "Chưa ghi nhận dòng chiết khấu riêng biệt do người bán tài trợ trong phạm vi dữ liệu; nếu giảm giá đã được trừ trực tiếp vào doanh thu thì tác động khuyến mãi chưa tách riêng."
        )
    for item in getattr(r, "limitations", []) or []:
        if item not in lims:
            lims.append(item)
    if extra:
        for item in extra:
            if item not in lims:
                lims.append(item)
    lims.append(
        "Phân tích đóng góp số học phản ánh tác động tài chính đã ghi nhận, chưa tự chứng minh nguyên nhân vận hành gốc rễ."
    )
    return lims


def _action_for_component(comp_key: str, share_txt: str, amt_txt: str) -> str:
    if comp_key == "cogs":
        return (
            f"Từ bằng chứng giá vốn chiếm {share_txt} doanh thu ({amt_txt}): "
            "Kiểm tra Unit Cost trong danh mục so với giá nhập thực tế, đơn vị tiền tệ, ngày hiệu lực (effective date) và độ chính xác của liên kết mã SKU."
        )
    if comp_key == "commission":
        return (
            f"Từ bằng chứng hoa hồng sàn ở mức {amt_txt} ({share_txt} doanh thu): "
            "Mở chi tiết giao dịch tính phí hoa hồng, kiểm tra tỷ lệ áp dụng theo ngành hàng và xác nhận khoản phí không bị ghi nhận trùng với dòng tổng."
        )
    if comp_key in ("shipping_seller", "carrier_shipping"):
        return (
            f"Từ bằng chứng chi phí vận chuyển người bán chịu ở mức {amt_txt} ({share_txt} doanh thu): "
            "Đối chiếu bên chịu phí (payer), thông số cân nặng/kích thước kiện hàng khai báo và phương pháp quy thuộc phí cấp đơn/kiện xuống SKU."
        )
    if comp_key in ("seller_voucher", "discount", "promo"):
        return (
            f"Từ bằng chứng khoản khuyến mãi người bán tài trợ ở mức {amt_txt} ({share_txt} doanh thu): "
            "Kiểm tra cấu hình chương trình khuyến mãi/voucher của cửa hàng và cách khoản giảm giá được cấn trừ vào doanh thu hợp lệ."
        )
    if comp_key == "affiliate":
        return (
            f"Từ bằng chứng chi phí tiếp thị liên kết (Affiliate) ở mức {amt_txt} ({share_txt} doanh thu): "
            "Kiểm tra khoản thực sự do người bán chịu, liên kết chiến dịch với SKU và rà soát nguy cơ trùng lặp phí."
        )
    return (
        f"Từ bằng chứng {_comp_label(comp_key).lower()} ở mức {amt_txt} ({share_txt} doanh thu): "
        "Đối chiếu chi tiết khoản mục này với báo cáo đối soát gốc của sàn để xác nhận cơ sở tính và điều kiện áp dụng."
    )


def diagnose_comparison(*args, **kwargs):
    th = Thresholds()
    comparisons = []
    for a in args:
        if isinstance(a, Thresholds):
            th = a
        elif isinstance(a, list):
            comparisons = a
        elif hasattr(a, "pairs"):
            comparisons = [a]
    if "th" in kwargs and kwargs["th"] is not None:
        th = kwargs["th"]
    if "comparisons" in kwargs and kwargs["comparisons"] is not None:
        comparisons = kwargs["comparisons"]

    findings: List[Finding] = []
    for item in comparisons:
        if isinstance(item, tuple) and len(item) == 3:
            A, B, cmp = item
        else:
            cmp = item
            A = getattr(cmp, "platform_a", getattr(cmp, "a", "Kênh A"))
            B = getattr(cmp, "platform_b", getattr(cmp, "b", "Kênh B"))

        pairs = getattr(cmp, "pairs", {}) or {}
        for pid, (x, y) in pairs.items():
            if getattr(x, "margin", None) is None or getattr(y, "margin", None) is None:
                continue
            gap = x.margin - y.margin
            if abs(gap) >= th.channel_gap_pp:
                better = str(A).title() if gap > 0 else str(B).title()
                worse = str(B).title() if gap > 0 else str(A).title()
                worse_res = y if gap > 0 else x
                better_res = x if gap > 0 else y
                findings.append(
                    Finding(
                        rule_id="R06",
                        sku_key=worse_res.key,
                        issue=f"Biên lợi nhuận trên {worse} thấp hơn {better} {_pp(gap)} điểm %",
                        evidence={
                            "Đối chiếu đa kênh": f"Mã nội bộ {pid}: {better} đạt biên {_pct(better_res.margin)} ({_vnd(better_res.scoped_profit)}) · {worse} đạt biên {_pct(worse_res.margin)} ({_vnd(worse_res.scoped_profit)})",
                        },
                        interpretation=(
                            f"Cùng một sản phẩm vật lý ({pid}) nhưng hiệu quả sinh lời trên {worse} đang thấp hơn {better} {_pp(gap)} điểm phần trăm. "
                            f"Sự chênh lệch này cho thấy cấu trúc giá bán thực thu hoặc tỷ trọng phí sàn/vận chuyển trên {worse} đang tạo áp lực lớn hơn."
                        ),
                        suggested_action=(
                            f"Từ bằng chứng chênh lệch {_pp(gap)} điểm phần trăm trên mã {pid}: "
                            f"Đối chiếu bảng phân rã từng khoản phí và giá bán thực thu của sản phẩm này giữa {worse} và {better}; chưa đủ cơ sở để khuyến nghị chuyển dịch sản lượng giữa hai kênh."
                        ),
                        limitations=_dynamic_limitations(worse_res, getattr(worse_res, "revenue", None) or Z),
                        action_level="ACTIONABLE",
                        metric={"internal_product_id": pid},
                    )
                )
    return DiagnosticsOutput(findings=findings)

def diagnose(
    results: List[Any],
    th: Optional[Thresholds] = None,
    period: Any = None,
    comparisons: Optional[list] = None,
    catalog=None,
    period_end=None,
    return_cohort_mature: bool = True,
    **kwargs,
) -> DiagnosticsOutput:
    th = th or Thresholds()
    findings: List[Finding] = []

    not_eval: List[Any] = []
    for r in results:
        if not getattr(r, "eligible", False) or getattr(r, "revenue", None) is None or r.revenue <= 0:
            not_eval.append((getattr(r, "key", None), getattr(r, "status", "NOT_ELIGIBLE")))
            continue

        rev = r.revenue
        net_cogs = ((r.cogs or Z) - (getattr(r, "cogs_reversal", None) or Z)) if getattr(r, "cogs", None) is not None else Z
        contrib_after_cogs = rev - net_cogs
        cogs_share = net_cogs / rev

        ev_costs = getattr(r, "event_costs", {}) or {}
        positive_costs = sorted(
            [(k, v) for k, v in ev_costs.items() if v > 0],
            key=lambda x: x[1],
            reverse=True,
        )
        fee_tot = sum((v for _, v in positive_costs), Z)
        fee_share = fee_tot / rev

        order_cnt = getattr(r, "order_count", 0)
        low_sample = order_cnt < th.min_orders_for_action
        r_lims = getattr(r, "limitations", []) or []
        has_incomplete_lim = any("chưa đủ" in x.lower() or "chưa quy thuộc" in x.lower() or "unallocated" in x.lower() for x in r_lims)

        if has_incomplete_lim:
            level = "INSUFFICIENT_DATA"
        elif low_sample:
            level = "MONITOR"
        else:
            level = "ACTIONABLE"

        sample_lim = (
            [f"Số lượng đơn hàng trong kỳ còn ít ({order_cnt} đơn, thấp hơn mức {th.min_orders_for_action} đơn) — dữ liệu chưa đủ độ dày để thay đổi chính sách kinh doanh."]
            if low_sample
            else []
        )

        # R01 — Negative Profit
        if r.scoped_profit < 0:
            loss_abs = abs(r.scoped_profit)
            step_lines = [
                f"Sản phẩm đang thua lỗ {_vnd(loss_abs)} (biên lợi nhuận {_pct(r.margin)}) do phần đóng góp còn lại sau giá vốn không đủ bù đắp các khoản phí tiếp theo.",
                f"Giá vốn chiếm {_pct(cogs_share)} doanh thu ({_vnd(net_cogs)}), khiến sản phẩm chỉ còn {_vnd(contrib_after_cogs)} sau khi trừ giá vốn.",
            ]
            running = contrib_after_cogs
            tipping_comp: Optional[str] = None
            trailing_comps: List[str] = []

            if running < 0:
                tipping_comp = "Giá vốn hàng bán"
                step_lines.append(f"Ngay sau khi trừ giá vốn, kết quả đã âm {_vnd(abs(running))} trước khi tính đến các khoản phí sàn và vận chuyển.")
                for k, v in positive_costs:
                    running -= v
                    trailing_comps.append(f"{_comp_label(k).lower()} ({_vnd(v)})")
                if trailing_comps:
                    step_lines.append(f"Các khoản chi phí tiếp theo gồm {', '.join(trailing_comps)} tiếp tục làm mức lỗ tăng lên {_vnd(abs(running))}.")
            else:
                for k, v in positive_costs:
                    prev = running
                    running -= v
                    if prev >= 0 and running < 0 and tipping_comp is None:
                        tipping_comp = _comp_label(k)
                        over_amt = v - prev
                        step_lines.append(
                            f"Khoản {_comp_label(k).lower()} {_vnd(v)} ({_pct(v / rev)} doanh thu) đã vượt phần đóng góp còn lại này {_vnd(over_amt)}, khiến kết quả chuyển từ dương sang âm {_vnd(abs(running))}."
                        )
                    elif running < 0:
                        trailing_comps.append(f"{_comp_label(k).lower()} {_vnd(v)} ({_pct(v / rev)})")
                if trailing_comps:
                    step_lines.append(f"Tiếp đó, {', '.join(trailing_comps)} tiếp tục làm mức lỗ tăng lên {_vnd(abs(running))}.")

            all_items = [("Giá vốn hàng bán", net_cogs)] + [(_comp_label(k), v) for k, v in positive_costs]
            largest_name, largest_val = max(all_items, key=lambda x: x[1])
            summary_role = f"Trong các khoản đã ghi nhận, {largest_name.lower()} chiếm tỷ trọng lớn nhất trên doanh thu ({_pct(largest_val / rev)}); "
            if tipping_comp and tipping_comp != largest_name:
                summary_role += f"{tipping_comp.lower()} là khoản trực tiếp khiến phần đóng góp sau giá vốn chuyển từ dương sang âm."
            else:
                summary_role += "đây cũng là yếu tố tạo áp lực lớn nhất lên phần đóng góp của sản phẩm."
            step_lines.append(summary_role)

            actions_r01: List[str] = []
            prio_idx = 1
            if net_cogs > 0:
                actions_r01.append(
                    f"Ưu tiên {prio_idx} — Kiểm tra giá vốn (từ bằng chứng COGS {_vnd(net_cogs)} · {_pct(cogs_share)} doanh thu): "
                    "Đối chiếu Unit Cost đang áp dụng với giá nhập hiện tại, đơn vị tiền tệ và ngày hiệu lực; xác nhận giá vốn đã gán đúng mã SKU."
                )
                prio_idx += 1
            for k, v in positive_costs[:2]:
                actions_r01.append(
                    f"Ưu tiên {prio_idx} — Kiểm tra {_comp_label(k).lower()} (từ bằng chứng {_vnd(v)} · {_pct(v / rev)} doanh thu): "
                    + _action_for_component(k, _pct(v / rev), _vnd(v)).split(": ", 1)[1]
                )
                prio_idx += 1

            findings.append(
                Finding(
                    rule_id="R01",
                    sku_key=r.key,
                    issue=f"Sản phẩm đang thua lỗ {_vnd(loss_abs)}",
                    evidence={
                        "Kết quả ròng": f"Lỗ {_vnd(loss_abs)} (Biên lợi nhuận {_pct(r.margin)}) trên doanh thu hợp lệ {_vnd(rev)}",
                        "Đóng góp sau giá vốn": f"{_vnd(contrib_after_cogs)} (sau khi trừ giá vốn {_vnd(net_cogs)} · chiếm {_pct(cogs_share)} doanh thu)",
                        "Tổng phí ghi nhận": f"{_vnd(fee_tot)} (chiếm {_pct(fee_share)} doanh thu)"
                        + (f" — gồm {', '.join(f'{_comp_label(k)}: {_vnd(v)} ({_pct(v / rev)})' for k, v in positive_costs)}" if positive_costs else ""),
                    },
                    interpretation=" ".join(step_lines),
                    suggested_action="\n".join(actions_r01),
                    limitations=_dynamic_limitations(r, rev, sample_lim),
                    action_level=level,
                    metric={"loss": float(loss_abs)},
                )
            )

        # R02 — Below Target Margin
        elif th.target_margin is not None and r.margin is not None and r.margin < th.target_margin:
            gap = th.target_margin - r.margin
            prominent_key = prominent_label = None
            prominent_share = prominent_amt = Z

            if th.high_cogs_share is not None and cogs_share >= th.high_cogs_share:
                prominent_key, prominent_label, prominent_share, prominent_amt = "cogs", "Giá vốn hàng bán", cogs_share, net_cogs
            elif positive_costs and (th.high_fee_share is not None and fee_share >= th.high_fee_share):
                top_k, top_v = positive_costs[0]
                prominent_key, prominent_label, prominent_share, prominent_amt = top_k, _comp_label(top_k), top_v / rev, top_v
            elif positive_costs and positive_costs[0][1] / rev >= D("0.10"):
                top_k, top_v = positive_costs[0]
                prominent_key, prominent_label, prominent_share, prominent_amt = top_k, _comp_label(top_k), top_v / rev, top_v
            elif cogs_share >= D("0.55"):
                prominent_key, prominent_label, prominent_share, prominent_amt = "cogs", "Giá vốn hàng bán", cogs_share, net_cogs

            if prominent_label:
                interp_r02 = (
                    f"Biên lợi nhuận của sản phẩm đang thấp hơn mục tiêu cửa hàng đặt ra. "
                    f"Biên lợi nhuận hiện tại là {_pct(r.margin)} (lợi nhuận ròng {_vnd(r.scoped_profit)} trên {_vnd(rev)} doanh thu), "
                    f"trong khi mục tiêu của shop là {_pct(th.target_margin)} — chênh lệch {_pp(gap)} điểm phần trăm. "
                    f"Trong cấu trúc chi phí, {prominent_label.lower()} đang chiếm {_pct(prominent_share)} doanh thu ({_vnd(prominent_amt)}), "
                    f"là yếu tố cần ưu tiên rà soát khi đánh giá khả năng cải thiện biên lợi nhuận."
                )
                act_r02 = _action_for_component(prominent_key, _pct(prominent_share), _vnd(prominent_amt))
            else:
                interp_r02 = (
                    f"Biên lợi nhuận hiện tại là {_pct(r.margin)} (lợi nhuận ròng {_vnd(r.scoped_profit)}), "
                    f"thấp hơn mục tiêu {_pct(th.target_margin)} của cửa hàng {_pp(gap)} điểm phần trăm. "
                    f"Chưa có một khoản chi phí đơn lẻ nào vượt ngưỡng bất thường; sự sụt giảm biên đến từ tổng hòa tỷ trọng giá vốn ({_pct(cogs_share)}) và tổng phí ({_pct(fee_share)})."
                )
                act_r02 = (
                    f"Từ bằng chứng biên lợi nhuận thấp hơn mục tiêu {_pp(gap)} điểm phần trăm: "
                    "Rà soát lại định mức giá vốn hiện hành và bảng kê chi tiết các loại phí sàn của sản phẩm; chưa đủ cơ sở để kết luận nguyên nhân đơn lẻ."
                )

            findings.append(
                Finding(
                    rule_id="R02",
                    sku_key=r.key,
                    issue=f"Biên lợi nhuận thấp hơn mục tiêu {_pp(gap)} điểm %",
                    evidence={
                        "So sánh với mục tiêu": f"Thực tế {_pct(r.margin)} so với mục tiêu {_pct(th.target_margin)} (thấp hơn {_pp(gap)} điểm %)",
                        "Giá trị lợi nhuận": f"Lợi nhuận ròng {_vnd(r.scoped_profit)} trên doanh thu hợp lệ {_vnd(rev)}",
                        "Cơ cấu chi phí chính": f"Giá vốn chiếm {_pct(cogs_share)} ({_vnd(net_cogs)}) · Tổng phí chiếm {_pct(fee_share)} ({_vnd(fee_tot)})",
                    },
                    interpretation=interp_r02,
                    suggested_action=act_r02,
                    limitations=_dynamic_limitations(
                        r, rev, sample_lim + ["Mức mục tiêu biên lợi nhuận là ngưỡng nội bộ do cửa hàng thiết lập, không phải chuẩn chung của ngành."]
                    ),
                    action_level=level,
                )
            )

        # R03 — High Fee Share
        if th.high_fee_share is not None and fee_share >= th.high_fee_share and positive_costs:
            fee_gap = fee_share - th.high_fee_share
            comp_a_k, comp_a_v = positive_costs[0]
            comp_a_lbl = _comp_label(comp_a_k)
            comp_a_sh = comp_a_v / rev
            comp_b_txt = (
                f", tiếp theo là {_comp_label(positive_costs[1][0]).lower()} với {_pct(positive_costs[1][1] / rev)} ({_vnd(positive_costs[1][1])})"
                if len(positive_costs) >= 2
                else ""
            )

            findings.append(
                Finding(
                    rule_id="R03",
                    sku_key=r.key,
                    issue=f"Tỷ trọng phí vượt ngưỡng cửa hàng đặt ra ({_pct(fee_share)} doanh thu)",
                    evidence={
                        "So sánh với ngưỡng phí": f"Tổng phí {_vnd(fee_tot)} ({_pct(fee_share)} doanh thu) — vượt ngưỡng {_pct(th.high_fee_share)} thêm {_pp(fee_gap)} điểm %",
                        "Chi tiết từng khoản phí": " · ".join(f"{_comp_label(k)}: {_vnd(v)} ({_pct(v / rev)})" for k, v in positive_costs),
                    },
                    interpretation=(
                        f"Các khoản phí đủ điều kiện đang chiếm tỷ trọng cao trong doanh thu. "
                        f"Tổng phí ghi nhận là {_vnd(fee_tot)}, tương đương {_pct(fee_share)} doanh thu — cao hơn ngưỡng {_pct(th.high_fee_share)} "
                        f"do cửa hàng thiết lập {_pp(fee_gap)} điểm phần trăm. "
                        f"Trong các khoản được ghi nhận, {comp_a_lbl.lower()} chiếm {_pct(comp_a_sh)} doanh thu ({_vnd(comp_a_v)}){comp_b_txt}. "
                        f"Điều này cho thấy các khoản phí đang làm giảm đáng kể phần đóng góp {_vnd(contrib_after_cogs)} còn lại sau giá vốn."
                    ),
                    suggested_action=_action_for_component(comp_a_k, _pct(comp_a_sh), _vnd(comp_a_v)),
                    limitations=_dynamic_limitations(r, rev, sample_lim),
                    action_level=level,
                )
            )

        # R04 — High Cost Share
        if th.high_cogs_share is not None and cogs_share >= th.high_cogs_share:
            cogs_gap = cogs_share - th.high_cogs_share
            findings.append(
                Finding(
                    rule_id="R04",
                    sku_key=r.key,
                    issue=f"Giá vốn chiếm tỷ trọng lớn so với doanh thu ({_pct(cogs_share)})",
                    evidence={
                        "So sánh với ngưỡng giá vốn": f"Giá vốn {_vnd(net_cogs)} ({_pct(cogs_share)} doanh thu) — vượt ngưỡng {_pct(th.high_cogs_share)} thêm {_pp(cogs_gap)} điểm %",
                        "Dư địa còn lại sau giá vốn": f"{_vnd(contrib_after_cogs)} trên doanh thu hợp lệ {_vnd(rev)}",
                    },
                    interpretation=(
                        f"Giá vốn đang chiếm tỷ trọng cao so với doanh thu của sản phẩm. "
                        f"Giá vốn hiện tại là {_vnd(net_cogs)}, tương đương {_pct(cogs_share)} doanh thu — cao hơn ngưỡng {_pct(th.high_cogs_share)} "
                        f"do cửa hàng thiết lập {_pp(cogs_gap)} điểm phần trăm. "
                        f"Sau khi trừ giá vốn, sản phẩm chỉ còn {_vnd(contrib_after_cogs)} ({_pct(contrib_after_cogs / rev)} doanh thu) "
                        f"để bù đắp {_vnd(fee_tot)} phí sàn và các chi phí vận hành khác."
                    ),
                    suggested_action=_action_for_component("cogs", _pct(cogs_share), _vnd(net_cogs)),
                    limitations=_dynamic_limitations(r, rev, sample_lim),
                    action_level=level,
                )
            )

        # R07 — High Shipping Share
        ship_tot = ev_costs.get("shipping_seller", Z) + ev_costs.get("carrier_shipping", Z)
        ship_share = ship_tot / rev
        if th.high_shipping_share is not None and ship_share >= th.high_shipping_share:
            ship_gap = ship_share - th.high_shipping_share
            findings.append(
                Finding(
                    rule_id="R07",
                    sku_key=r.key,
                    issue=f"Chi phí vận chuyển người bán chịu vượt ngưỡng ({_pct(ship_share)} doanh thu)",
                    evidence={
                        "So sánh với ngưỡng vận chuyển": f"Phí vận chuyển {_vnd(ship_tot)} ({_pct(ship_share)} doanh thu) — vượt ngưỡng {_pct(th.high_shipping_share)} thêm {_pp(ship_gap)} điểm %",
                        "Tác động lên đóng góp": f"Chiếm {_pct(ship_tot / max(abs(contrib_after_cogs), D(1)))} phần đóng góp sau giá vốn",
                    },
                    interpretation=(
                        f"Khoản vận chuyển người bán chịu lên tới {_vnd(ship_tot)}, tương đương {_pct(ship_share)} doanh thu "
                        f"(cao hơn ngưỡng cấu hình {_pp(ship_gap)} điểm phần trăm), trực tiếp làm giảm phần đóng góp còn lại sau giá vốn ({_vnd(contrib_after_cogs)})."
                    ),
                    suggested_action=_action_for_component("shipping_seller", _pct(ship_share), _vnd(ship_tot)),
                    limitations=_dynamic_limitations(r, rev, sample_lim),
                    action_level=level,
                )
            )

    findings.extend(diagnose_comparison(th, comparisons=comparisons).findings)
    return DiagnosticsOutput(findings=findings, not_evaluated=not_eval)
