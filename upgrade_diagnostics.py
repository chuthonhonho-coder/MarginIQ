from pathlib import Path
from decimal import Decimal as D

DIAGNOSTICS_PY = '''"""Diagnostic rule engine: quantitative root-cause attribution, 5-part structured findings, zero raw code/JSON."""
from dataclasses import dataclass, field
from decimal import Decimal as D
from typing import Dict, List, Optional, Tuple
from marginiq.models import ResultStatus, SkuResult

Z = D(0)

COMP_VN = {
    "commission": "Phí hoa hồng sàn",
    "service_fee": "Phí dịch vụ / Freeship & Voucher",
    "shipping_seller": "Phí vận chuyển người bán chịu",
    "carrier_shipping": "Phí vận chuyển đơn vị giao hàng",
    "ads": "Chi phí quảng cáo / tiếp thị",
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


def _comp_label(k: str) -> str:
    return COMP_VN.get(k, k.replace("_", " ").capitalize())


@dataclass
class Thresholds:
    target_margin: D = D("0.15")
    min_orders_for_action: int = 3
    high_cogs_share: D = D("0.65")
    high_fee_share: D = D("0.22")
    high_shipping_share: D = D("0.10")
    high_return_rate: D = D("0.10")
    channel_gap_pp: D = D("0.08")


@dataclass
class Finding:
    rule_id: str
    sku_key: Tuple[str, str, str]
    issue: str
    evidence: Dict[str, str]
    interpretation: str
    suggested_action: Optional[str]
    limitations: List[str] = field(default_factory=list)
    action_level: str = "ACTIONABLE"  # ACTIONABLE | MONITOR | INSUFFICIENT_DATA
    metric: Dict[str, object] = field(default_factory=dict)


@dataclass
class DiagnosticReport:
    findings: List[Finding] = field(default_factory=list)


def _cost_breakdown(r: SkuResult):
    rev = r.revenue or Z
    net_cogs = ((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else Z
    fee_tot = sum(r.event_costs.values(), Z)
    ship_tot = r.event_costs.get("shipping_seller", Z) + r.event_costs.get("carrier_shipping", Z)
    mkt_tot = r.event_costs.get("ads", Z) + r.event_costs.get("affiliate", Z)
    plat_tot = fee_tot - ship_tot - mkt_tot

    cogs_ratio = (net_cogs / rev) if rev > 0 else Z
    fee_ratio = (fee_tot / rev) if rev > 0 else Z
    ship_ratio = (ship_tot / rev) if rev > 0 else Z
    plat_ratio = (plat_tot / rev) if rev > 0 else Z

    sorted_comps = sorted([(k, v) for k, v in r.event_costs.items() if v > 0], key=lambda x: x[1], reverse=True)
    top_comp_txt = (
        ", ".join(f"{_comp_label(k)} ({_vnd(v)} · {_pct(v / rev if rev > 0 else Z)})" for k, v in sorted_comps[:2])
        if sorted_comps
        else "chưa ghi nhận khoản phí sự kiện phát sinh"
    )
    return {
        "rev": rev,
        "net_cogs": net_cogs,
        "fee_tot": fee_tot,
        "ship_tot": ship_tot,
        "plat_tot": plat_tot,
        "mkt_tot": mkt_tot,
        "cogs_ratio": cogs_ratio,
        "fee_ratio": fee_ratio,
        "ship_ratio": ship_ratio,
        "plat_ratio": plat_ratio,
        "sorted_comps": sorted_comps,
        "top_comp_txt": top_comp_txt,
    }


def diagnose(
    results: List[SkuResult],
    th: Optional[Thresholds] = None,
    comparisons: Optional[list] = None,
    catalog=None,
    period_end=None,
) -> DiagnosticReport:
    th = th or Thresholds()
    findings: List[Finding] = []

    for r in results:
        if not r.eligible:
            continue

        b = _cost_breakdown(r)
        rev = b["rev"]
        if rev <= 0:
            continue

        low_sample = r.order_count < th.min_orders_for_action
        level = "MONITOR" if low_sample else "ACTIONABLE"
        sample_note = (
            [f"Mẫu quan sát còn nhỏ ({r.order_count} đơn hàng, dưới ngưỡng {th.min_orders_for_action} đơn) — nên theo dõi thêm trước khi điều chỉnh lớn."]
            if low_sample
            else []
        )
        base_lims = list(r.limitations) + sample_note

        gross_after_cogs = rev - b["net_cogs"]
        gross_margin = gross_after_cogs / rev

        evidence_summary = (
            f"Doanh thu hợp lệ {_vnd(rev)} · Giá vốn {_vnd(b['net_cogs'])} ({_pct(b['cogs_ratio'])}) · "
            f"Tổng phí & vận hành {_vnd(b['fee_tot'])} ({_pct(b['fee_ratio'])}) · "
            f"Lợi nhuận ròng {_vnd(r.scoped_profit)} (biên {_pct(r.margin)})"
        )

        # R01: Thua lỗ ròng (Scoped Profit < 0)
        if r.scoped_profit < 0:
            loss_abs = abs(r.scoped_profit)
            if b["cogs_ratio"] >= th.high_cogs_share and b["fee_ratio"] >= th.high_fee_share:
                driver_msg = (
                    f"Biên lãi sau giá vốn chỉ còn {_pct(gross_margin)} ({_vnd(gross_after_cogs)}) — không đủ bù đắp "
                    f"tổng chi phí sàn và vận hành {_pct(b['fee_ratio'])} ({_vnd(b['fee_tot'])}), dẫn đến lỗ ròng {_vnd(loss_abs)}. "
                    f"Áp lực đến từ cả Giá vốn cao ({_pct(b['cogs_ratio'])}) lẫn các khoản phí lớn nhất gồm {b['top_comp_txt']}."
                )
                action_msg = (
                    "1) Đối chiếu lại đơn giá nhập kho và định mức bao bì/quy cách đóng gói trong Danh mục giá vốn; "
                    "2) Rà soát mức phí dịch vụ, gói Freeship và trợ giá vận chuyển đang áp dụng trên mã hàng này."
                )
            elif b["cogs_ratio"] >= th.high_cogs_share:
                driver_msg = (
                    f"Giá vốn hàng bán chiếm tới {_pct(b['cogs_ratio'])} doanh thu ({_vnd(b['net_cogs'])}), khiến phần lãi gộp còn lại "
                    f"chỉ đạt {_vnd(gross_after_cogs)} ({_pct(gross_margin)}), bị âm thêm {_vnd(b['fee_tot'])} sau khi trừ chi phí sàn và vận chuyển."
                )
                action_msg = (
                    "Kiểm tra lại giá nhập kho cập nhật mới nhất của SKU này trong Danh mục giá vốn, "
                    "đồng thời rà soát tỷ lệ giảm giá/khuyến mãi khiến giá bán thực thu tiệm cận giá vốn."
                )
            else:
                driver_msg = (
                    f"Sau khi trừ giá vốn, sản phẩm vẫn tạo ra {_vnd(gross_after_cogs)} lãi gộp ({_pct(gross_margin)}), "
                    f"nhưng toàn bộ phần lãi này bị ăn mòn bởi tổng chi phí sàn và vận hành {_vnd(b['fee_tot'])} ({_pct(b['fee_ratio'])}), "
                    f"tập trung chủ yếu ở {b['top_comp_txt']}."
                )
                action_msg = (
                    "Kiểm tra chi tiết từng khoản khấu trừ phí sàn, trợ giá vận chuyển và ngân sách quảng cáo/affiliate "
                    "đang gắn với mã sản phẩm này để cắt giảm phần chi phí vượt ngưỡng."
                )

            findings.append(
                Finding(
                    rule_id="R01",
                    sku_key=r.key,
                    issue=f"Thua lỗ ròng {_vnd(loss_abs)} (Biên {_pct(r.margin)})",
                    evidence={"Tóm tắt tài chính": evidence_summary},
                    interpretation=driver_msg,
                    suggested_action=action_msg,
                    limitations=base_lims,
                    action_level=level,
                    metric={"loss": float(loss_abs)},
                )
            )

        # R02: Có lãi nhưng biên lợi nhuận thấp hơn mục tiêu
        elif r.margin is not None and r.margin < th.target_margin:
            gap_pp = (th.target_margin - r.margin) * 100
            main_drag = (
                f"Giá vốn chiếm {_pct(b['cogs_ratio'])} doanh thu"
                if b["cogs_ratio"] > b["fee_ratio"] * 2
                else f"Tổng phí sàn & vận hành chiếm {_pct(b['fee_ratio'])} ({b['top_comp_txt']})"
            )
            findings.append(
                Finding(
                    rule_id="R02",
                    sku_key=r.key,
                    issue=f"Biên lợi nhuận {_pct(r.margin)} — thấp hơn mục tiêu {float(gap_pp):.1f} điểm %",
                    evidence={"Tóm tắt tài chính": evidence_summary},
                    interpretation=(
                        f"Sản phẩm vẫn có lãi ròng {_vnd(r.scoped_profit)} nhưng biên lợi nhuận đang thấp hơn ngưỡng mục tiêu "
                        f"{_pct(th.target_margin)} của cửa hàng. Yếu tố kìm hãm biên lợi nhuận rõ nhất là {main_drag}."
                    ),
                    suggested_action=(
                        "Rà soát lại mức chiết khấu khuyến mãi, gói dịch vụ sàn và chi phí vận chuyển người bán chịu "
                        "để cải thiện biên ròng về vùng mục tiêu."
                    ),
                    limitations=base_lims,
                    action_level=level,
                )
            )

        # R03: Tỷ trọng phí sàn & vận hành cao bất thường
        if b["fee_ratio"] >= th.high_fee_share:
            findings.append(
                Finding(
                    rule_id="R03",
                    sku_key=r.key,
                    issue=f"Chi phí sàn & vận hành chiếm tỷ trọng cao ({_pct(b['fee_ratio'])} doanh thu)",
                    evidence={"Tóm tắt tài chính": evidence_summary},
                    interpretation=(
                        f"Tổng chi phí ngoài giá vốn lên tới {_vnd(b['fee_tot'])} trên {_vnd(rev)} doanh thu, "
                        f"vượt ngưỡng cảnh báo {_pct(th.high_fee_share)}. Hai khoản chiếm tỷ trọng lớn nhất là {b['top_comp_txt']}."
                    ),
                    suggested_action=(
                        "Đối chiếu bảng kê phí chi tiết của đơn hàng thuộc SKU này để xác định khoản phí biến động bất thường "
                        "(phí gói dịch vụ, hoa hồng affiliate hoặc chênh lệch cước vận chuyển)."
                    ),
                    limitations=base_lims,
                    action_level=level,
                )
            )

        # R04: Tỷ trọng giá vốn cao
        if b["cogs_ratio"] >= th.high_cogs_share:
            findings.append(
                Finding(
                    rule_id="R04",
                    sku_key=r.key,
                    issue=f"Tỷ trọng giá vốn cao ({_pct(b['cogs_ratio'])} doanh thu)",
                    evidence={"Tóm tắt tài chính": evidence_summary},
                    interpretation=(
                        f"Giá vốn hàng bán {_vnd(b['net_cogs'])} đã chiếm {_pct(b['cogs_ratio'])} doanh thu hợp lệ, "
                        f"khiến dư địa lãi gộp chỉ còn {_pct(gross_margin)} ({_vnd(gross_after_cogs)}) để chi trả phí sàn, vận chuyển và quảng cáo."
                    ),
                    suggested_action=(
                        "Kiểm tra lại đơn giá vốn nhập tay/tệp danh mục xem có bị nhập nhầm quy cách (combo/thùng) "
                        "hoặc giá bán sau voucher đang bị giảm sâu so với giá niêm yết."
                    ),
                    limitations=base_lims,
                    action_level=level,
                )
            )

        # R07: Phí vận chuyển người bán chịu cao
        if b["ship_ratio"] >= th.high_shipping_share:
            findings.append(
                Finding(
                    rule_id="R07",
                    sku_key=r.key,
                    issue=f"Chi phí vận chuyển người bán chịu cao ({_pct(b['ship_ratio'])} doanh thu)",
                    evidence={"Tóm tắt tài chính": evidence_summary},
                    interpretation=(
                        f"Khoản phí vận chuyển cửa hàng phải gánh là {_vnd(b['ship_tot'])} ({_pct(b['ship_ratio'])} doanh thu), "
                        "thường phát sinh do chênh lệch cân nặng/kích thước quy đổi hoặc đồng tài trợ chương trình miễn phí vận chuyển."
                    ),
                    suggested_action=(
                        "Kiểm tra lại thông số cân nặng và kích thước đóng gói khai báo trên Seller Center so với thực tế đóng gói."
                    ),
                    limitations=base_lims,
                    action_level=level,
                )
            )

    # R06: Chênh lệch biên lợi nhuận giữa 2 kênh cho cùng sản phẩm nội bộ
    if comparisons:
        for A, B, cmp in comparisons:
            for pid, (x, y) in cmp.pairs.items():
                if x.margin is None or y.margin is None:
                    continue
                gap = x.margin - y.margin
                if abs(gap) >= th.channel_gap_pp:
                    better = A.title() if gap > 0 else B.title()
                    worse = B.title() if gap > 0 else A.title()
                    worse_res = y if gap > 0 else x
                    findings.append(
                        Finding(
                            rule_id="R06",
                            sku_key=worse_res.key,
                            issue=f"Biên lợi nhuận trên {worse} thấp hơn {better} {abs(float(gap))*100:.1f} điểm %",
                            evidence={
                                "Tóm tắt tài chính": (
                                    f"Cùng mã nội bộ {pid}: {better} đạt biên {_pct(max(x.margin, y.margin))} · "
                                    f"{worse} đạt biên {_pct(min(x.margin, y.margin))}"
                                )
                            },
                            interpretation=(
                                f"Cùng một sản phẩm vật lý ({pid}) nhưng hiệu quả sinh lời trên {worse} đang kém hơn đáng kể so với {better}, "
                                "phản ánh sự khác biệt về giá bán thực thu sau khuyến mãi hoặc cấu trúc phí sàn/vận chuyển giữa hai nền tảng."
                            ),
                            suggested_action=(
                                f"So sánh cấu trúc chi phí của mã {pid} trên {worse} với {better} để tìm khoản phí hoặc trợ giá đang cao hơn."
                            ),
                            limitations=list(worse_res.limitations),
                            action_level="ACTIONABLE",
                            metric={"internal_product_id": pid},
                        )
                    )

    return DiagnosticReport(findings=findings)
'''

Path("marginiq/diagnostics.py").write_text(DIAGNOSTICS_PY.strip() + "\n", encoding="utf-8")
print("Đã nâng cấp marginiq/diagnostics.py thành công!")