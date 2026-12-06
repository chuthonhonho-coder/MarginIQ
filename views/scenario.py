import streamlit as st
from ui import components as c
from ui.state import require_analysis

a = require_analysis()


def _reset_ov_sliders():
    for _k in ("sc_ov_price", "sc_ov_promo", "sc_ov_cogs", "sc_ov_fee"):
        st.session_state[_k] = 0


def _reset_sku_sliders():
    for _k in ("sc_sku_price", "sc_sku_promo", "sc_sku_cogs", "sc_sku_fee"):
        st.session_state[_k] = 0


def _calc_sensitivity(sel_rows, d_price, d_promo, d_cogs, d_fee):
    base_rev = sum(float(r.revenue or 0) for r in sel_rows)
    base_prof = sum(float(r.scoped_profit or 0) for r in sel_rows)
    base_cost_total = max(0.0, base_rev - base_prof)

    base_cogs = 0.0
    for r in sel_rows:
        c_val = getattr(r, "cogs", None)
        if c_val is not None:
            c_rev = getattr(r, "cogs_reversal", 0) or 0
            base_cogs += max(0.0, float(c_val) - float(c_rev))
    if base_cogs <= 0:
        base_cogs = base_cost_total * 0.62
    base_fees = max(0.0, base_cost_total - base_cogs)
    base_margin = (base_prof / base_rev * 100) if base_rev > 0 else 0.0

    sim_rev = base_rev * (1 + d_price / 100.0)
    sim_promo_extra = sim_rev * (d_promo / 100.0)
    sim_cogs = base_cogs * (1 + d_cogs / 100.0)
    sim_fees = base_fees * (1 + d_fee / 100.0) + sim_promo_extra
    sim_prof = sim_rev - sim_cogs - sim_fees
    sim_margin = (sim_prof / sim_rev * 100) if sim_rev > 0 else 0.0

    return {
        "base_rev": base_rev,
        "sim_rev": sim_rev,
        "base_cogs": base_cogs,
        "sim_cogs": sim_cogs,
        "base_fees": base_fees,
        "sim_fees": sim_fees,
        "base_prof": base_prof,
        "sim_prof": sim_prof,
        "base_margin": base_margin,
        "sim_margin": sim_margin,
        "diff_prof": sim_prof - base_prof,
        "diff_margin": sim_margin - base_margin,
    }


def _render_result_panel(res):
    prof_color = "#1f6b43" if res["sim_prof"] >= 0 else "#b83a48"
    diff_p_color = "#1f6b43" if res["diff_prof"] >= 0 else "#b83a48"
    marg_color = "#1f6b43" if res["sim_margin"] >= 15 else ("#c97a18" if res["sim_margin"] >= 0 else "#b83a48")
    diff_m_color = "#1f6b43" if res["diff_margin"] >= 0 else "#b83a48"

    st.markdown(
        c.h(
            f"""
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:14px; align-items:stretch; margin-bottom:14px;">
                <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                    <div>
                        <div class="miq-eyebrow">Lợi Nhuận Ròng Sau Điều Chỉnh</div>
                        <div class="miq-kpi-val" style="color:{prof_color};">{res['sim_prof']:,.0f} đ</div>
                    </div>
                    <div class="miq-sub" style="margin-top:8px;">Thực tế: <b>{res['base_prof']:,.0f} đ</b> (<span style="color:{diff_p_color}; font-weight:700;">{res['diff_prof']:+,.0f} đ</span>)</div>
                </div>
                <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                    <div>
                        <div class="miq-eyebrow">Biên Lợi Nhuận Ròng Mới</div>
                        <div class="miq-kpi-val" style="color:{marg_color};">{res['sim_margin']:.1f}%</div>
                    </div>
                    <div class="miq-sub" style="margin-top:8px;">Thực tế: <b>{res['base_margin']:.1f}%</b> (<span style="color:{diff_m_color}; font-weight:700;">{res['diff_margin']:+.1f} điểm %</span>)</div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    max_bar = max(res["base_rev"], res["sim_rev"], 1.0)

    def _bar_row(title, val_old, val_new, col_new):
        w1 = min(100.0, max(3.0, abs(val_old) / max_bar * 100))
        w2 = min(100.0, max(3.0, abs(val_new) / max_bar * 100))
        return (
            f'<div style="margin-bottom:13px;">'
            f'<div style="display:flex; justify-content:space-between; font-size:13px; font-weight:600; color:#0f172a; margin-bottom:4px;">'
            f'<span>{title}</span>'
            f'<span style="font-size:12px; color:#64748b;">{val_old:,.0f} đ → <b style="color:{col_new};">{val_new:,.0f} đ</b></span>'
            f'</div>'
            f'<div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">'
            f'<span style="width:64px; font-size:11.5px; color:#64748b;">Thực tế</span>'
            f'<div style="flex:1; background:#f1f5f9; height:8px; border-radius:999px; overflow:hidden;">'
            f'<div style="width:{w1:.1f}%; height:100%; background:#94a3b8; border-radius:999px;"></div></div>'
            f'</div>'
            f'<div style="display:flex; align-items:center; gap:8px;">'
            f'<span style="width:64px; font-size:11.5px; color:#0f172a; font-weight:600;">Độ nhạy</span>'
            f'<div style="flex:1; background:#f1f5f9; height:8px; border-radius:999px; overflow:hidden;">'
            f'<div style="width:{w2:.1f}%; height:100%; background:{col_new}; border-radius:999px;"></div></div>'
            f'</div></div>'
        )

    chart_html = (
        _bar_row("Doanh thu thực thu", res["base_rev"], res["sim_rev"], "#2F6FA5")
        + _bar_row("Giá vốn hàng bán (COGS)", res["base_cogs"], res["sim_cogs"], "#64748b")
        + _bar_row("Phí sàn, Vận chuyển & Voucher", res["base_fees"], res["sim_fees"], "#c97a18")
        + _bar_row("Lợi nhuận ròng còn lại", res["base_prof"], res["sim_prof"], prof_color)
    )

    st.markdown(
        f'<div class="miq-card" style="margin:0;">'
        f'<div class="miq-eyebrow" style="margin-bottom:4px;">Cơ Cấu Tài Chính</div>'
        f'<div style="font-size:15.5px; font-weight:700; color:#0f172a; margin-bottom:12px;">Thực Tế So Với Mức Điều Chỉnh</div>'
        f'{c.h(chart_html)}</div>',
        unsafe_allow_html=True,
    )


st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.15rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">MARGIN SENSITIVITY · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:27px; font-weight:700; color:#0f172a; margin:0.2rem 0;">Phân Tích Độ Nhạy Biên Lợi Nhuận</h1>
        <div style="font-size:13.5px; color:#64748b;">Đo lường mức biến động lợi nhuận khi điều chỉnh đơn giá và chi phí (giữ nguyên sản lượng kỳ hiện tại) · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #2F6FA5; border-radius:10px; padding:10px 14px; margin-bottom:1.25rem; font-size:12.5px; color:#334155; line-height:1.5;">
        <b>Phạm vi mô phỏng tĩnh (Ceteris Paribus):</b> Công cụ tính độ nhạy tuyến tính trên tập SKU đủ căn cứ, <b>không</b> dự báo độ co giãn sản lượng theo giá và <b>không</b> ghi đè số liệu <i>Scoped Profit</i> thực tế của MVP.
    </div>
    """,
    unsafe_allow_html=True,
)

eligible_rows = [r for r in a.results if r.eligible and float(r.revenue or 0) > 0]
if not eligible_rows:
    st.info("Chưa có dữ liệu SKU đủ điều kiện tính toán để phân tích độ nhạy.")
    st.stop()

# ==============================================================================
# PHẦN 1: ĐỘ NHẠY TỔNG QUAN (TOÀN SHOP & TỪNG SÀN)
# ==============================================================================
with st.container(border=True):
    st.markdown(
        '<div class="miq-eyebrow" style="color:#1f6b43;">1. TỔNG QUAN SHOP &amp; TỪNG SÀN</div>'
        '<div style="font-size:18px; font-weight:700; color:#0f172a; margin:2px 0 6px 0;">Độ Nhạy Cấp Toàn Gian Hàng &amp; Kênh Bán</div>',
        unsafe_allow_html=True,
    )

    platforms_avail = sorted({str(r.key[0]).upper() for r in eligible_rows})
    ov_opts = ["ALL"] + [f"PLAT|{p}" for p in platforms_avail]
    ov_labels = {"ALL": f"Toàn gian hàng ({len(eligible_rows)} SKU đủ điều kiện)"}
    for p_code in platforms_avail:
        p_lbl = "Shopee" if p_code == "SHOPEE" else ("TikTok Shop" if p_code == "TIKTOK" else p_code.title())
        p_cnt = sum(1 for r in eligible_rows if str(r.key[0]).upper() == p_code)
        ov_labels[f"PLAT|{p_code}"] = f"Sàn {p_lbl} ({p_cnt} SKU đủ điều kiện)"

    ov_target = st.selectbox(
        "Chọn phạm vi tổng quan:",
        ov_opts,
        format_func=lambda k: ov_labels[k],
        key="scen_ov_target",
    )

    if ov_target == "ALL":
        ov_rows = eligible_rows
        total_in = sum(1 for r in a.results if float(r.revenue or 0) > 0)
        excl = max(0, total_in - len(ov_rows))
        if excl > 0:
            st.caption(f"Phạm vi tính: {len(ov_rows)}/{total_in} SKU đủ căn cứ toàn shop (tách riêng {excl} SKU thiếu giá vốn/phạm vi phí).")
    else:
        sel_plat = ov_target.split("|", 1)[1]
        p_lbl = "Shopee" if sel_plat == "SHOPEE" else ("TikTok Shop" if sel_plat == "TIKTOK" else sel_plat.title())
        ov_rows = [r for r in eligible_rows if str(r.key[0]).upper() == sel_plat]
        total_in = sum(1 for r in a.results if str(r.key[0]).upper() == sel_plat and float(r.revenue or 0) > 0)
        excl = max(0, total_in - len(ov_rows))
        if excl > 0:
            st.caption(f"Phạm vi tính: {len(ov_rows)}/{total_in} SKU đủ căn cứ trên {p_lbl} (tách riêng {excl} SKU thiếu giá vốn/phạm vi phí).")

    ov_c1, ov_c2 = st.columns([1.05, 1.45], gap="large")
    with ov_c1:
        st.markdown("#### Thông Số Điều Chỉnh Tổng")
        st.caption("Áp dụng đồng loạt lên nhóm đang chọn ở trên.")
        ov_price = st.slider("1. Giá bán thực thu (%)", min_value=-30, max_value=30, value=0, step=1, format="%d%%", key="sc_ov_price")
        ov_promo = st.slider("2. Trợ giá & Voucher (% doanh thu)", min_value=-15, max_value=20, value=0, step=1, format="%d%%", key="sc_ov_promo")
        ov_cogs = st.slider("3. Đơn giá vốn COGS (%)", min_value=-25, max_value=25, value=0, step=1, format="%d%%", key="sc_ov_cogs")
        ov_fee = st.slider("4. Phí sàn & Vận chuyển (%)", min_value=-20, max_value=20, value=0, step=1, format="%d%%", key="sc_ov_fee")
        st.button("Đặt lại mức gốc", use_container_width=True, key="sc_ov_reset", on_click=_reset_ov_sliders)

    with ov_c2:
        ov_res = _calc_sensitivity(ov_rows, ov_price, ov_promo, ov_cogs, ov_fee)
        _render_result_panel(ov_res)

# ==============================================================================
# PHẦN 2: ĐỘ NHẠY TỪNG MÃ SKU LẺ
# ==============================================================================
with st.container(border=True):
    st.markdown(
        '<div class="miq-eyebrow" style="color:#2F6FA5;">2. CHI TIẾT TỪNG MÃ HÀNG</div>'
        '<div style="font-size:18px; font-weight:700; color:#0f172a; margin:2px 0 6px 0;">Độ Nhạy Theo Từng SKU Lẻ</div>',
        unsafe_allow_html=True,
    )

    sku_opts = [f"{r.key[0]}|{r.key[1]}|{r.key[2]}" for r in eligible_rows]
    sku_labels = {}
    for r in eligible_rows:
        k_str = f"{r.key[0]}|{r.key[1]}|{r.key[2]}"
        p_lbl = "Shopee" if str(r.key[0]).upper() == "SHOPEE" else ("TikTok Shop" if str(r.key[0]).upper() == "TIKTOK" else r.key[0])
        sku_labels[k_str] = f"{r.key[2]} · {a.name(r.key)} ({p_lbl})"

    sku_target = st.selectbox(
        "Chọn mã SKU cần kiểm tra độ nhạy:",
        sku_opts,
        format_func=lambda k: sku_labels[k],
        key="scen_sku_target",
    )
    sku_rows = [r for r in eligible_rows if f"{r.key[0]}|{r.key[1]}|{r.key[2]}" == sku_target]

    sk_c1, sk_c2 = st.columns([1.05, 1.45], gap="large")
    with sk_c1:
        st.markdown("#### Thông Số Điều Chỉnh SKU")
        st.caption("Kéo thanh trượt để thử nghiệm biên lãi riêng cho mã này.")
        sk_price = st.slider("1. Giá bán thực thu (%)", min_value=-30, max_value=30, value=0, step=1, format="%d%%", key="sc_sku_price")
        sk_promo = st.slider("2. Trợ giá & Voucher (% doanh thu)", min_value=-15, max_value=20, value=0, step=1, format="%d%%", key="sc_sku_promo")
        sk_cogs = st.slider("3. Đơn giá vốn COGS (%)", min_value=-25, max_value=25, value=0, step=1, format="%d%%", key="sc_sku_cogs")
        sk_fee = st.slider("4. Phí sàn & Vận chuyển (%)", min_value=-20, max_value=20, value=0, step=1, format="%d%%", key="sc_sku_fee")
        st.button("Đặt lại mức gốc SKU", use_container_width=True, key="sc_sku_reset", on_click=_reset_sku_sliders)

    with sk_c2:
        sk_res = _calc_sensitivity(sku_rows, sk_price, sk_promo, sk_cogs, sk_fee)
        _render_result_panel(sk_res)
