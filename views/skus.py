import base64
import io
from collections import defaultdict
from decimal import Decimal as D
from urllib.parse import quote as _url_quote

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.patches import Patch

from marginiq.models import ResultStatus
from ui import components as c
from ui.state import key_str, require_analysis

Z = D(0)

RULE_SHORT = {
    "R01": "Lợi nhuận âm",
    "R02": "Biên dưới mục tiêu",
    "R03": "Phí sàn cao",
    "R04": "Giá vốn cao",
    "R05": "DT cao lãi mỏng",
    "R06": "Chênh lệch 2 sàn",
    "R07": "Ít đơn quan sát",
    "R08": "Bất thường dữ liệu",
    "R09": "Hoàn/trả hàng tăng",
}

RULE_META = {
    "R01": ("Lợi nhuận âm (Negative Profit)", "Lợi nhuận sau giá vốn & phí sàn < 0 đ (gây lỗ trực tiếp cho shop)", "#b83a48"),
    "R02": ("Biên lợi nhuận dưới mục tiêu (Below Target Margin)", "Biên lợi nhuận thấp hơn ngưỡng Target Margin cấu hình cho shop", "#c97a18"),
    "R03": ("Tỷ trọng phí sàn cao (High Fee Share)", "Tổng phí sàn & vận hành chiếm tỷ trọng trên doanh thu vượt ngưỡng", "#d97706"),
    "R04": ("Tỷ trọng giá vốn cao (High Cost Share)", "Giá vốn hàng bán (COGS) chiếm tỷ trọng trên doanh thu vượt ngưỡng", "#123B68"),
    "R05": ("Doanh thu cao nhưng lợi nhuận thấp", "SKU tạo doanh thu lớn nhưng biên lãi mỏng, chưa tương xứng quy mô", "#7c3aed"),
    "R06": ("Chênh lệch biên giữa 2 sàn (Channel Margin Gap)", "Độ lệch biên lợi nhuận giữa Shopee và TikTok Shop vượt ngưỡng cho phép", "#0284c7"),
    "R07": ("Mức độ quan sát thấp (Low Observation)", "Số ngày bán / số đơn ít hơn ngưỡng quan sát cấu hình", "#475569"),
    "R08": ("Bất thường dữ liệu / chỉ số (Metric Anomaly)", "Giá trị bằng 0, âm hoặc xung đột số liệu giữa các nguồn", "#dc2626"),
    "R09": ("Tín hiệu hoàn / trả hàng tăng (Elevated Return)", "Tỷ lệ hoàn/trả hàng tăng vượt ngưỡng theo dõi trong kỳ", "#be123c"),
}


def _render_three_profit_charts(top_profit_rs, top_margin_rs, all_pos_rs):
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    # Chart 1: Top Lợi nhuận (VND)
    items1 = list(reversed(top_profit_rs))
    fig1, ax1 = plt.subplots(figsize=(4.4, 3.0), dpi=160)
    fig1.patch.set_facecolor("#ffffff")
    ax1.set_facecolor("#ffffff")
    y1 = np.arange(len(items1))
    vals1 = [float(r.scoped_profit or 0) for r in items1]
    cols1 = ["#ee4d2d" if str(r.key[0]).upper() == "SHOPEE" else "#1f6b43" for r in items1]
    lbls1 = [f"[{'SP' if str(r.key[0]).upper()=='SHOPEE' else 'TT'}] {r.key[2]}" for r in items1]

    ax1.barh(y1, vals1, height=0.50, color=cols1, zorder=3)
    mx1 = max(max(vals1, default=1.0), 1.0)
    ax1.set_xlim(0, mx1 * 1.38)
    for yi, v in enumerate(vals1):
        ax1.text(v + mx1 * 0.02, yi, f"+{v:,.0f}đ".replace(",", "."), va="center", ha="left", fontsize=7.8, fontweight="bold", color="#0f172a", zorder=4)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(lbls1, fontsize=8.0, fontweight="bold", color="#1e293b")
    ax1.tick_params(axis="x", labelsize=7.3, colors="#64748b")
    ax1.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x/1_000_000):,}tr" if x >= 1_000_000 else f"{int(x/1_000):,}k" if x >= 1_000 else f"{int(x)}"))
    ax1.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    fig1.subplots_adjust(left=0.31, right=0.96, top=0.94, bottom=0.14)
    b1 = io.BytesIO()
    fig1.savefig(b1, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig1)

    # Chart 2: Top Biên lợi nhuận (%)
    items2 = list(reversed(top_margin_rs))
    fig2, ax2 = plt.subplots(figsize=(4.4, 3.0), dpi=160)
    fig2.patch.set_facecolor("#ffffff")
    ax2.set_facecolor("#ffffff")
    y2 = np.arange(len(items2))
    vals2 = [float(r.margin or 0) * 100.0 for r in items2]
    cols2 = ["#ee4d2d" if str(r.key[0]).upper() == "SHOPEE" else "#1f6b43" for r in items2]
    lbls2 = [f"[{'SP' if str(r.key[0]).upper()=='SHOPEE' else 'TT'}] {r.key[2]}" for r in items2]

    ax2.barh(y2, vals2, height=0.50, color=cols2, zorder=3)
    mx2 = max(max(vals2, default=1.0), 1.0)
    ax2.set_xlim(0, mx2 * 1.32)
    for yi, v in enumerate(vals2):
        ax2.text(v + mx2 * 0.02, yi, f"{v:.1f}%", va="center", ha="left", fontsize=7.8, fontweight="bold", color="#0f172a", zorder=4)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(lbls2, fontsize=8.0, fontweight="bold", color="#1e293b")
    ax2.tick_params(axis="x", labelsize=7.3, colors="#64748b")
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:.0f}%"))
    ax2.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    fig2.subplots_adjust(left=0.31, right=0.96, top=0.94, bottom=0.14)
    b2 = io.BytesIO()
    fig2.savefig(b2, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig2)

    # Chart 3: Đóng góp lợi nhuận theo sàn
    sp_sum = sum(float(r.scoped_profit or 0) for r in all_pos_rs if str(r.key[0]).upper() == "SHOPEE")
    tt_sum = sum(float(r.scoped_profit or 0) for r in all_pos_rs if str(r.key[0]).upper() == "TIKTOK")
    sp_cnt = sum(1 for r in all_pos_rs if str(r.key[0]).upper() == "SHOPEE")
    tt_cnt = sum(1 for r in all_pos_rs if str(r.key[0]).upper() == "TIKTOK")

    fig3, ax3 = plt.subplots(figsize=(4.4, 3.0), dpi=160)
    fig3.patch.set_facecolor("#ffffff")
    ax3.set_facecolor("#ffffff")
    cats3 = ["Shopee", "TikTok Shop"]
    vals3 = [sp_sum, tt_sum]
    cnts3 = [sp_cnt, tt_cnt]
    cols3 = ["#ee4d2d", "#1f6b43"]
    x3 = np.arange(len(cats3))
    ax3.bar(x3, vals3, width=0.44, color=cols3, zorder=3)
    mx3 = max(max(vals3, default=1.0), 1.0)
    ax3.set_ylim(0, mx3 * 1.30)
    for xi, (v, cnt) in enumerate(zip(vals3, cnts3)):
        ax3.text(xi, v + mx3 * 0.03, f"{v:,.0f}đ\n({cnt} SKU)".replace(",", "."), va="bottom", ha="center", fontsize=7.8, fontweight="bold", color="#0f172a", zorder=4)
    ax3.set_xticks(x3)
    ax3.set_xticklabels(cats3, fontsize=8.8, fontweight="bold", color="#0f172a")
    ax3.tick_params(axis="y", labelsize=7.3, colors="#64748b")
    ax3.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x/1_000_000):,}tr" if x >= 1_000_000 else f"{int(x/1_000):,}k" if x >= 1_000 else f"{int(x)}"))
    ax3.grid(axis="y", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax3.spines["top"].set_visible(False)
    ax3.spines["right"].set_visible(False)
    ax3.legend(
        handles=[Patch(facecolor="#ee4d2d", label="Shopee"), Patch(facecolor="#1f6b43", label="TikTok Shop")],
        loc="upper right",
        frameon=False,
        fontsize=7.6,
    )
    fig3.subplots_adjust(left=0.18, right=0.95, top=0.90, bottom=0.14)
    b3 = io.BytesIO()
    fig3.savefig(b3, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig3)

    return (
        base64.b64encode(b1.getvalue()).decode("ascii"),
        base64.b64encode(b2.getvalue()).decode("ascii"),
        base64.b64encode(b3.getvalue()).decode("ascii"),
    )


a = require_analysis()

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">SKU PORTFOLIO &amp; RULE DIAGNOSTICS · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Phân Tích Danh Mục &amp; Chẩn Đoán Theo Từng Rule</h1>
        <div style="font-size:13.5px; color:#64748b;">Nhóm sản phẩm sinh lời ở nửa trên · Mục tin cảnh báo theo từng Rule (R01–R09) &amp; danh sách SKU lỗi ở nửa dưới · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

rs = c.shared_filters(a, show_search=True)
rs_by_key = {r.key: r for r in rs}

findings_by_sku = defaultdict(list)
findings_by_rule = defaultdict(list)
for f in a.diag.findings:
    if f.sku_key in rs_by_key:
        findings_by_sku[f.sku_key].append(f)
        findings_by_rule[f.rule_id].append(f)

prio_map = {"R01": 1, "R05": 2, "R03": 3, "R04": 4, "R06": 5, "R09": 6, "R02": 7, "R07": 8, "R08": 9}


def primary_diagnosis(r) -> str:
    if not r.eligible:
        if r.status == ResultStatus.INCOMPLETE:
            return "Thiếu giá vốn hoặc phạm vi phí chưa xác nhận"
        if r.status == ResultStatus.NOT_DEFINED:
            return "Chưa liên kết mã sản phẩm nội bộ"
        if r.status == ResultStatus.NO_SALES:
            return "Không có đơn phát sinh trong kỳ"
        return "Dữ liệu cần đối chiếu lại"
    fs = findings_by_sku.get(r.key, [])
    if not fs:
        return "Hoạt động ổn định · Không có cảnh báo R01–R09"
    best = sorted(fs, key=lambda x: prio_map.get(x.rule_id, 99))[0]
    return f"[{best.rule_id}] {best.issue}"


# ==============================================================================
# NỬA TRÊN: NHÓM SẢN PHẨM SINH LỜI (3 BIỂU ĐỒ LẺ NGANG HÀNG)
# ==============================================================================
with st.container(border=True):
    st.markdown(
        '<div class="miq-eyebrow" style="color:#1f6b43;">1. NHÓM SẢN PHẨM SINH LỜI THEO TỪNG SÀN</div>'
        '<div style="font-size:18px;font-weight:700;color:#0f172a;margin:2px 0 4px 0;">Top SKU Sinh Lời &amp; Cơ Cấu Đóng Góp Theo Sàn</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "Mỗi bản ghi được xét độc lập theo từng sàn (Shopee / TikTok Shop). Nếu 1 sản phẩm lãi tốt trên 1 sàn nhưng lỗ/biên mỏng trên sàn còn lại, "
        "bản ghi gặp vấn đề vẫn được đưa vào nhóm Rule tương ứng bên dưới."
    )

    p1, p2, p3 = st.columns([1.45, 1.0, 1.0])
    with p1:
        safety_mode = st.selectbox(
            "Phạm vi lọc nhóm sinh lời",
            [
                "Chỉ SKU sinh lời an toàn (Có lãi & không dính cảnh báo R01–R09)",
                "Tất cả SKU có lợi nhuận dương (> 0 đ)",
            ],
        )
    with p2:
        top_n_label = st.selectbox("Số lượng Top hiển thị mỗi biểu đồ", ["Top 5", "Top 8", "Top 10"], index=0)
    with p3:
        min_orders = st.number_input("Số đơn tối thiểu", min_value=0, max_value=500, value=1, step=1)

    eligible_pos = [r for r in rs if r.eligible and r.scoped_profit > 0 and (r.order_count >= min_orders)]
    if safety_mode.startswith("Chỉ SKU sinh lời an toàn"):
        eligible_pos = [r for r in eligible_pos if r.key not in findings_by_sku]

    lim = {"Top 5": 5, "Top 8": 8, "Top 10": 10}[top_n_label]
    top_by_profit = sorted(eligible_pos, key=lambda r: r.scoped_profit, reverse=True)[:lim]
    top_by_margin = sorted([r for r in eligible_pos if r.margin is not None], key=lambda r: r.margin, reverse=True)[:lim]

    if eligible_pos:
        b64_c1, b64_c2, b64_c3 = _render_three_profit_charts(top_by_profit, top_by_margin, eligible_pos)
        st.markdown(
            f"""
            <div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:16px; align-items:stretch; margin-top:6px;">
                <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:12px 14px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">
                    <div>
                        <div style="font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;">Biểu đồ 1 · Xếp hạng tiền lãi</div>
                        <div style="font-size:14px;font-weight:700;color:#0f172a;">{top_n_label} Lợi Nhuận Cao Nhất (VND)</div>
                    </div>
                    <img src="data:image/png;base64,{b64_c1}" style="width:100%; height:235px; object-fit:contain; margin-top:8px;" />
                </div>
                <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:12px 14px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">
                    <div>
                        <div style="font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;">Biểu đồ 2 · Xếp hạng hiệu suất biên</div>
                        <div style="font-size:14px;font-weight:700;color:#0f172a;">{top_n_label} Biên Lợi Nhuận Cao Nhất (%)</div>
                    </div>
                    <img src="data:image/png;base64,{b64_c2}" style="width:100%; height:235px; object-fit:contain; margin-top:8px;" />
                </div>
                <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:12px 14px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">
                    <div>
                        <div style="font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;">Biểu đồ 3 · Phân bổ theo sàn</div>
                        <div style="font-size:14px;font-weight:700;color:#0f172a;">Đóng Góp Nhóm Sinh Lời Theo Sàn</div>
                    </div>
                    <img src="data:image/png;base64,{b64_c3}" style="width:100%; height:235px; object-fit:contain; margin-top:8px;" />
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info("Chưa có SKU nào thỏa mãn điều kiện lọc nhóm sinh lời hiện tại.")

# ==============================================================================
# NỬA DƯỚI: MỤC TIN THEO RULE -> TRANG CHI TIẾT RULE -> CHỌN SẢN PHẨM LỖI
# ==============================================================================
if "selected_rule_drilldown" not in st.session_state:
    st.session_state["selected_rule_drilldown"] = "ALL"

selected_rule = st.session_state["selected_rule_drilldown"]

with st.container(border=True):
    st.markdown(
        '<div class="miq-eyebrow" style="color:#b83a48;">2. CHẨN ĐOÁN THEO RULE (R01–R09) &amp; DANH SÁCH SẢN PHẨM LỖI</div>'
        '<div style="font-size:18px;font-weight:700;color:#0f172a;margin:2px 0 4px 0;">Mục Tin Cảnh Báo Theo Từng Rule &amp; Chọn Sản Phẩm Cần Xử Lý</div>',
        unsafe_allow_html=True,
    )
    st.caption("Chọn nhóm cảnh báo đang phát sinh bên dưới để lọc danh sách và mở trang chẩn đoán chi tiết từng sản phẩm.")

    active_rules = [rid for rid in ("R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09") if findings_by_rule[rid]]
    inc_rs = [r for r in rs if not r.eligible]
    total_issues = sum(1 for r in rs if (not r.eligible) or (r.scoped_profit < 0) or (r.key in findings_by_sku))

    dropdown_keys = ["ALL"]
    dropdown_labels = {
        "ALL": f"Tất cả vấn đề hiện tại ({total_issues} SKU)"
    }
    for rid in active_rules:
        cnt_r = len(findings_by_rule[rid])
        short_lbl = RULE_SHORT.get(rid, RULE_META[rid][0].split("(")[0].strip())
        dropdown_keys.append(rid)
        dropdown_labels[rid] = f"{rid} — {short_lbl} ({cnt_r} SKU)"
    if inc_rs:
        dropdown_keys.append("INCOMPLETE")
        dropdown_labels["INCOMPLETE"] = f"Thiếu dữ liệu giá vốn / mã nội bộ ({len(inc_rs)} SKU)"

    if selected_rule not in dropdown_keys:
        selected_rule = "ALL"
        st.session_state["selected_rule_drilldown"] = "ALL"

    st.markdown(
        """<style>
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {
    min-height: 46px !important;
    height: 46px !important;
    box-sizing: border-box !important;
}
</style>""",
        unsafe_allow_html=True,
    )
    dd_col, badge_col = st.columns([2.4, 2.2], gap="medium")
    with dd_col:
        picked_rule = st.selectbox(
            "Lọc theo nhóm cảnh báo đang kích hoạt:",
            dropdown_keys,
            index=dropdown_keys.index(selected_rule),
            format_func=lambda k: dropdown_labels[k],
            key="rule_dropdown_selector",
        )
        if picked_rule != selected_rule:
            st.session_state["selected_rule_drilldown"] = picked_rule
            st.rerun()

    with badge_col:
        n_groups = len(active_rules) + (1 if inc_rs else 0)
        if n_groups > 0:
            st.markdown(
                f"""
                <div style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #b83a48;
                            border-radius:10px; padding:0 14px; margin-top:28px; height:46px; min-height:46px; box-sizing:border-box; display:flex;
                            align-items:center; justify-content:space-between; gap:8px;">
                    <span style="font-size:12.5px; color:#7f1d1d; font-weight:600;">
                        Đang kích hoạt <b>{n_groups} nhóm cảnh báo</b>
                    </span>
                    <span style="background:#ffffff; color:#b83a48; border:1px solid #fca5a5;
                                 font-size:11.5px; font-weight:700; padding:2px 9px; border-radius:999px;">
                        {total_issues} SKU cần chú ý
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #1f6b43;
                            border-radius:10px; padding:0 14px; margin-top:28px; height:46px; min-height:46px; box-sizing:border-box; display:flex; align-items:center; font-size:12.5px;
                            color:#14532d; font-weight:600;">
                    Không phát hiện nhóm cảnh báo nào trong phạm vi hiện tại
                </div>
                """,
                unsafe_allow_html=True,
            )

    def _build_sku_row(r, extra_col_name="Rule kích hoạt", extra_col_val="—"):
        plat = "Shopee" if str(r.key[0]).upper() == "SHOPEE" else "TikTok Shop"
        k_encoded = _url_quote(key_str(r.key), safe="")
        return {
            "Sàn": plat,
            "Mã SKU": r.key[2],
            "Tên sản phẩm": a.name(r.key),
            "Phân tích": f"/detail?sku={k_encoded}",
            "Số đơn": int(r.order_count or 0),
            "Doanh thu": float(r.revenue or 0) if r.revenue is not None else None,
            "Giá vốn": float((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else None,
            "Phí sàn": float(sum(r.event_costs.values(), Z)) if r.event_costs else 0.0,
            "Lợi nhuận": float(r.scoped_profit or 0) if r.eligible else None,
            "Biên (%)": round(float(r.margin * 100), 1) if (r.eligible and r.margin is not None) else None,
            extra_col_name: extra_col_val,
        }

    _SHARED_COL_CONFIG = {
        "Phân tích": st.column_config.LinkColumn("Chi tiết", display_text="Xem chẩn đoán →", pinned=True),
        "Doanh thu": st.column_config.NumberColumn(format="%,.0f đ"),
        "Giá vốn": st.column_config.NumberColumn(format="%,.0f đ"),
        "Phí sàn": st.column_config.NumberColumn(format="%,.0f đ"),
        "Lợi nhuận": st.column_config.NumberColumn(format="%,.0f đ"),
        "Biên (%)": st.column_config.NumberColumn(format="%.1f%%"),
    }

    # TRƯỜNG HỢP 1: ĐANG MỞ CHI TIẾT MỘT RULE CỤ THỂ (R01..R09)
    if selected_rule in RULE_META:
        r_title, r_desc, r_col = RULE_META[selected_rule]
        rule_findings = findings_by_rule.get(selected_rule, [])

        head_c1, head_c2 = st.columns([4.2, 1.0])
        with head_c1:
            st.markdown(
                f"""
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:5px solid {r_col}; border-radius:10px; padding:12px 16px; margin-bottom:10px;">
                    <div style="font-size:11.5px; font-weight:700; color:{r_col}; text-transform:uppercase;">TRANG CHI TIẾT RULE {selected_rule} · {len(rule_findings)} SẢN PHẨM VI PHẠM</div>
                    <div style="font-size:17px; font-weight:700; color:#0f172a; margin-top:2px;">{r_title}</div>
                    <div style="font-size:13px; color:#475569; margin-top:3px;">{r_desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with head_c2:
            if st.button("← Quay lại tất cả", key="back_to_all_rules", use_container_width=True):
                st.session_state["selected_rule_drilldown"] = "ALL"
                st.rerun()

        if not rule_findings:
            st.info(f"Không có sản phẩm nào kích hoạt {selected_rule} trong bộ lọc hiện tại.")
        else:
            rows_rule = []
            sku_options = {}
            for f in sorted(rule_findings, key=lambda x: float(rs_by_key[x.sku_key].scoped_profit or 0)):
                r = rs_by_key[f.sku_key]
                plat = "Shopee" if str(r.key[0]).upper() == "SHOPEE" else "TikTok Shop"
                label_opt = f"[{plat}] {r.key[2]} — {a.name(r.key)} (Lợi nhuận: {c.vnd(r.scoped_profit)})"
                sku_options[label_opt] = r.key
                rules_str = ", ".join(sorted({x.rule_id for x in findings_by_sku.get(r.key, [])})) or selected_rule
                rows_rule.append(_build_sku_row(r, "Rule kích hoạt", rules_str))

            sel_c1, sel_c2 = st.columns([3.2, 1.2])
            with sel_c1:
                chosen_lbl = st.selectbox(
                    f"Chọn sản phẩm lỗi trong {selected_rule} để mở trang phân tích sâu",
                    list(sku_options.keys()),
                    key=f"select_sku_in_{selected_rule}",
                )
            with sel_c2:
                if st.button("Mở Chi tiết sản phẩm →", type="primary", use_container_width=True):
                    st.session_state["selected_sku_key"] = sku_options[chosen_lbl]
                    st.session_state["sku"] = key_str(sku_options[chosen_lbl])
                    st.query_params["sku"] = key_str(sku_options[chosen_lbl])
                    st.switch_page("views/detail.py")

            st.dataframe(
                pd.DataFrame(rows_rule),
                use_container_width=True,
                hide_index=True,
                column_config=_SHARED_COL_CONFIG,
            )

    # TRƯỜNG HỢP 2: XEM NHÓM THIẾU DỮ LIỆU (INCOMPLETE / NOT_DEFINED)
    elif selected_rule == "INCOMPLETE":
        st.markdown(
            """
            <div style="background:#f8fafc; border:1px solid #cbd5e1; border-left:5px solid #64748b; border-radius:10px; padding:12px 16px; margin-bottom:10px;">
                <div style="font-size:11.5px; font-weight:700; color:#475569; text-transform:uppercase;">NHÓM TÁCH RIÊNG THEO SCOPED BLOCKING · INCOMPLETE / NOT DEFINED</div>
                <div style="font-size:16.5px; font-weight:700; color:#0f172a; margin-top:2px;">Danh Sách SKU Chưa Đủ Căn Cứ Tính Lợi Nhuận Đầy Đủ</div>
                <div style="font-size:13px; color:#475569; margin-top:3px;">Theo LOCK-02 &amp; LOCK-12, các SKU thiếu giá vốn hoặc chưa map sản phẩm nội bộ không bị gán bằng 0 mà tách riêng tại đây.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        rows_inc = []
        for r in inc_rs:
            st_lbl = (
                "Thiếu giá vốn"
                if r.status == ResultStatus.INCOMPLETE
                else ("Chưa gán mã nội bộ" if r.status == ResultStatus.NOT_DEFINED else r.status.value)
            )
            rows_inc.append(_build_sku_row(r, "Trạng thái", st_lbl))

        st.dataframe(
            pd.DataFrame(rows_inc),
            use_container_width=True,
            hide_index=True,
            column_config=_SHARED_COL_CONFIG,
        )

    # TRƯỜNG HỢP 3: TỔNG HỢP TOÀN BỘ DANH SÁCH VẤN ĐỀ / TOÀN DANH MỤC
    else:
        f_col1, f_col2 = st.columns([1.4, 1.0])
        with f_col1:
            view_scope = st.selectbox(
                "Phạm vi bảng danh mục",
                [
                    "Chỉ hiển thị SKU có vấn đề / cảnh báo hoặc thiếu dữ liệu",
                    "Hiển thị toàn bộ danh mục SKU theo bộ lọc hiện tại",
                ],
            )
        with f_col2:
            sort_mode = st.selectbox(
                "Sắp xếp theo",
                [
                    "Mức độ ưu tiên rủi ro (Lỗ nặng / Cảnh báo trước)",
                    "Lợi nhuận tăng dần (Thấp nhất trước)",
                    "Lợi nhuận giảm dần (Cao nhất trước)",
                    "Doanh thu giảm dần",
                ],
            )

        def _has_issue(r) -> bool:
            return (not r.eligible) or (r.scoped_profit < 0) or (r.key in findings_by_sku)

        filtered_rs = [r for r in rs if _has_issue(r)] if view_scope.startswith("Chỉ hiển thị") else list(rs)

        def _sort_key(r):
            if sort_mode.startswith("Mức độ ưu tiên"):
                if r.eligible and r.scoped_profit < 0:
                    tier = 0
                elif r.key in findings_by_sku:
                    tier = 1
                elif not r.eligible:
                    tier = 2
                else:
                    tier = 3
                return (tier, float(r.scoped_profit or 0))
            if sort_mode.startswith("Lợi nhuận tăng dần"):
                return (0 if r.eligible else 1, float(r.scoped_profit or 0))
            if sort_mode.startswith("Lợi nhuận giảm dần"):
                return (0 if r.eligible else 1, -float(r.scoped_profit or 0))
            return (-float(r.revenue or 0),)

        filtered_rs = sorted(filtered_rs, key=_sort_key)

        if not filtered_rs:
            st.success("Không có SKU nào nằm trong danh sách cảnh báo theo bộ lọc hiện tại.")
        else:
            rows = []
            for r in filtered_rs:
                all_rules_str = ", ".join(sorted({f.rule_id for f in findings_by_sku.get(r.key, [])})) or "—"
                rows.append(_build_sku_row(r, "Rule kích hoạt", all_rules_str))

            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True,
                column_config=_SHARED_COL_CONFIG,
            )
