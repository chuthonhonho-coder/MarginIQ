import base64
import io
from decimal import Decimal as D

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from ui import components as c
from ui.state import key_str, require_analysis

Z = D(0)


def _split_event_costs(ec):
    ec = ec or {}
    comm_svc = 0.0
    ship = 0.0
    mkt_other = 0.0
    for k, v in ec.items():
        val = float(v or 0)
        kl = str(k).lower()
        if "ship" in kl:
            ship += val
        elif "commission" in kl or "service" in kl or "payment" in kl:
            comm_svc += val
        else:
            mkt_other += val
    return comm_svc, ship, mkt_other


def _render_channel_overview_charts(df_cmp):
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    sp_rev = float(df_cmp["Doanh thu Shopee"].sum())
    tt_rev = float(df_cmp["Doanh thu Tiktok"].sum())
    sp_cogs = float(df_cmp["Giá vốn Shopee"].sum())
    tt_cogs = float(df_cmp["Giá vốn Tiktok"].sum())
    sp_fee = float(df_cmp["Phí sàn Shopee"].sum())
    tt_fee = float(df_cmp["Phí sàn Tiktok"].sum())
    sp_prof = float(df_cmp["Lợi nhuận Shopee"].sum())
    tt_prof = float(df_cmp["Lợi nhuận Tiktok"].sum())

    def _shares(rev, cogs, fee, prof):
        if rev <= 0:
            return 0.0, 0.0, 0.0
        return (cogs / rev * 100.0), (fee / rev * 100.0), (prof / rev * 100.0)

    sp_cg_p, sp_fe_p, sp_pr_p = _shares(sp_rev, sp_cogs, sp_fee, sp_prof)
    tt_cg_p, tt_fe_p, tt_pr_p = _shares(tt_rev, tt_cogs, tt_fee, tt_prof)

    # Biểu đồ 1: Cơ cấu tỷ trọng trên Doanh thu (%)
    fig1, ax1 = plt.subplots(figsize=(6.2, 3.0), dpi=160)
    fig1.patch.set_facecolor("#ffffff")
    ax1.set_facecolor("#ffffff")

    cats = ["TikTok Shop", "Shopee"]
    y_pos = np.arange(len(cats))
    cg_vals = np.array([tt_cg_p, sp_cg_p])
    fe_vals = np.array([tt_fe_p, sp_fe_p])
    pr_vals = np.array([tt_pr_p, sp_pr_p])

    ax1.barh(y_pos, cg_vals, height=0.44, color="#123B68", label="Giá vốn (%)", zorder=3)
    ax1.barh(y_pos, fe_vals, left=cg_vals, height=0.44, color="#D69E2E", label="Phí & Vận hành (%)", zorder=3)
    pr_pos = np.maximum(pr_vals, 0.0)
    pr_neg = np.minimum(pr_vals, 0.0)
    ax1.barh(y_pos, pr_pos, left=cg_vals + fe_vals, height=0.44, color="#2E8B57", label="Biên lợi nhuận ròng (%)", zorder=3)
    if np.any(pr_neg < 0):
        ax1.barh(y_pos, pr_neg, left=0.0, height=0.44, color="#C43D4B", label="Biên lỗ ròng (%)", zorder=3)

    for idx_y in range(len(cats)):
        if cg_vals[idx_y] >= 8:
            ax1.text(cg_vals[idx_y] / 2, y_pos[idx_y], f"{cg_vals[idx_y]:.1f}%", va="center", ha="center", color="#ffffff", fontsize=8.5, fontweight="bold", zorder=4)
        if fe_vals[idx_y] >= 8:
            ax1.text(cg_vals[idx_y] + fe_vals[idx_y] / 2, y_pos[idx_y], f"{fe_vals[idx_y]:.1f}%", va="center", ha="center", color="#ffffff", fontsize=8.5, fontweight="bold", zorder=4)
        end_x = cg_vals[idx_y] + fe_vals[idx_y] + pr_pos[idx_y]
        pr_col = "#1f6b43" if pr_vals[idx_y] >= 0 else "#b83a48"
        ax1.text(end_x + 1.8, y_pos[idx_y], f"Biên ròng: {pr_vals[idx_y]:+.1f}%", va="center", ha="left", color=pr_col, fontsize=8.5, fontweight="bold", zorder=4)

    max_x1 = max(float(np.max(cg_vals + fe_vals + pr_pos)) * 1.26, 115.0)
    min_x1 = min(float(np.min(pr_neg)) * 1.2, 0.0)
    ax1.set_xlim(min_x1, max_x1)
    ax1.axvline(100, color="#94a3b8", linestyle="--", linewidth=0.9, zorder=2)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(cats, fontsize=9.5, fontweight="bold", color="#0f172a")
    ax1.set_xlabel("Tỷ trọng trên Doanh thu hợp lệ (%)", fontsize=8.5, color="#475569")
    ax1.tick_params(axis="x", labelsize=8, colors="#475569")
    ax1.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=3, frameon=False, fontsize=8)
    fig1.tight_layout()
    buf1 = io.BytesIO()
    fig1.savefig(buf1, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig1)
    b64_left = base64.b64encode(buf1.getvalue()).decode("ascii")

    # Biểu đồ 2: Quy mô tiền tuyệt đối theo kênh (VND)
    fig2, ax2 = plt.subplots(figsize=(6.2, 3.0), dpi=160)
    fig2.patch.set_facecolor("#ffffff")
    ax2.set_facecolor("#ffffff")

    metrics = ["Lợi nhuận\nròng thực tế", "Tổng phí\n& vận hành", "Tổng giá vốn\nhàng bán", "Doanh thu\nhợp lệ"]
    sp_m_vals = [sp_prof, sp_fee, sp_cogs, sp_rev]
    tt_m_vals = [tt_prof, tt_fee, tt_cogs, tt_rev]

    y2 = np.arange(len(metrics))
    h2 = 0.34
    ax2.barh(y2 + h2 / 2, sp_m_vals, height=h2, color="#ee4d2d", label="Shopee", zorder=3)
    ax2.barh(y2 - h2 / 2, tt_m_vals, height=h2, color="#1f6b43", label="TikTok Shop", zorder=3)

    all_v2 = sp_m_vals + tt_m_vals
    max_v2 = max(max(all_v2), 1.0)
    min_v2 = min(min(all_v2), 0.0)
    span2 = max(max_v2 - min_v2, 1.0)
    ax2.set_xlim(min_v2 - span2 * 0.12, max_v2 + span2 * 0.25)

    for yi, (vs, vt) in enumerate(zip(sp_m_vals, tt_m_vals)):
        ax2.text(
            vs + (span2 * 0.015 if vs >= 0 else -span2 * 0.015),
            yi + h2 / 2,
            f"{vs:,.0f} đ".replace(",", "."),
            va="center",
            ha="left" if vs >= 0 else "right",
            fontsize=7.8,
            fontweight="bold",
            color="#c2410c",
            zorder=4,
        )
        ax2.text(
            vt + (span2 * 0.015 if vt >= 0 else -span2 * 0.015),
            yi - h2 / 2,
            f"{vt:,.0f} đ".replace(",", "."),
            va="center",
            ha="left" if vt >= 0 else "right",
            fontsize=7.8,
            fontweight="bold",
            color="#047857",
            zorder=4,
        )

    ax2.axvline(0, color="#64748b", linewidth=0.9, zorder=2)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(metrics, fontsize=8.8, fontweight="bold", color="#0f172a")
    ax2.set_xlabel("Giá trị tuyệt đối theo kênh (VND)", fontsize=8.5, color="#475569")
    ax2.tick_params(axis="x", labelsize=8, colors="#475569")
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x/1_000_000):,}tr" if abs(x) >= 1_000_000 else f"{int(x):,}"))
    ax2.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=2, frameon=False, fontsize=8.5)
    fig2.tight_layout()
    buf2 = io.BytesIO()
    fig2.savefig(buf2, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig2)
    b64_right = base64.b64encode(buf2.getvalue()).decode("ascii")

    return b64_left, b64_right


def _render_cost_item_breakdown_chart(df_cmp, tot_sp_rev, tot_tt_rev):
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    sp_cm = float(df_cmp["Hoa hồng Shopee"].sum())
    tt_cm = float(df_cmp["Hoa hồng Tiktok"].sum())
    sp_sh = float(df_cmp["Vận chuyển Shopee"].sum())
    tt_sh = float(df_cmp["Vận chuyển Tiktok"].sum())
    sp_mk = float(df_cmp["MKT Shopee"].sum())
    tt_mk = float(df_cmp["MKT Tiktok"].sum())
    sp_cg = float(df_cmp["Giá vốn Shopee"].sum())
    tt_cg = float(df_cmp["Giá vốn Tiktok"].sum())

    # Sắp xếp từ dưới lên trên (khoản chi phí vận hành chi tiết đặt nổi bật ở trên cùng)
    labels = [
        "Giá vốn\nhàng bán",
        "Voucher, Ads\n& Affiliate",
        "Phí vận chuyển\nshop chịu",
        "Hoa hồng &\nPhí dịch vụ sàn",
    ]
    sp_vals = [sp_cg, sp_mk, sp_sh, sp_cm]
    tt_vals = [tt_cg, tt_mk, tt_sh, tt_cm]

    fig, ax = plt.subplots(figsize=(6.4, 3.25), dpi=160)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")

    y = np.arange(len(labels))
    h = 0.34
    ax.barh(y + h / 2, sp_vals, height=h, color="#ee4d2d", label="Shopee", zorder=3)
    ax.barh(y - h / 2, tt_vals, height=h, color="#1f6b43", label="TikTok Shop", zorder=3)

    max_v = max(max(sp_vals + tt_vals), 1.0)
    ax.set_xlim(0, max_v * 1.38)

    for yi, (vs, vt) in enumerate(zip(sp_vals, tt_vals)):
        ps = (vs / tot_sp_rev * 100.0) if tot_sp_rev > 0 else 0.0
        pt = (vt / tot_tt_rev * 100.0) if tot_tt_rev > 0 else 0.0
        lbl_s = f"{vs:,.0f} đ ({ps:.1f}%)".replace(",", ".") if vs > 0 else "0 đ (0%)"
        lbl_t = f"{vt:,.0f} đ ({pt:.1f}%)".replace(",", ".") if vt > 0 else "0 đ (0%)"
        ax.text(vs + max_v * 0.015, yi + h / 2, lbl_s, va="center", ha="left", fontsize=7.6, fontweight="bold", color="#c2410c", zorder=4)
        ax.text(vt + max_v * 0.015, yi - h / 2, lbl_t, va="center", ha="left", fontsize=7.6, fontweight="bold", color="#047857", zorder=4)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.6, fontweight="bold", color="#0f172a")
    ax.set_xlabel("Chi phí thực tế (VND) & Tỷ trọng trên Doanh thu (%)", fontsize=8.2, color="#475569")
    ax.tick_params(axis="x", labelsize=7.8, colors="#475569")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x/1_000_000):,}tr" if abs(x) >= 1_000_000 else f"{int(x/1_000):,}k" if abs(x) >= 1_000 else f"{int(x)}"))
    ax.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False, fontsize=8.3)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _render_portfolio_health_chart(df_cmp):
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]
    n = max(len(df_cmp), 1)

    def _buckets(series_m):
        good = int((series_m >= 15.0).sum())
        low_m = int(((series_m >= 0.0) & (series_m < 15.0)).sum())
        loss = int((series_m < 0.0).sum())
        return good / n * 100.0, low_m / n * 100.0, loss / n * 100.0, good, low_m, loss

    sp_g, sp_l, sp_n, sp_gc, sp_lc, sp_nc = _buckets(df_cmp["Biên Shopee"])
    tt_g, tt_l, tt_n, tt_gc, tt_lc, tt_nc = _buckets(df_cmp["Biên Tiktok"])

    fig, ax = plt.subplots(figsize=(5.6, 2.0), dpi=160)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")

    cats = ["TikTok Shop", "Shopee"]
    y = np.arange(len(cats))
    g_v = np.array([tt_g, sp_g])
    l_v = np.array([tt_l, sp_l])
    n_v = np.array([tt_n, sp_n])

    ax.barh(y, g_v, height=0.46, color="#2E8B57", label="Lãi đạt chuẩn (≥ 15%)", zorder=3)
    ax.barh(y, l_v, left=g_v, height=0.46, color="#D69E2E", label="Lãi mỏng (0–15%)", zorder=3)
    ax.barh(y, n_v, left=g_v + l_v, height=0.46, color="#C43D4B", label="Đang lỗ (< 0%)", zorder=3)

    count_tuples = [(tt_gc, tt_lc, tt_nc), (sp_gc, sp_lc, sp_nc)]
    for i, (gc, lc, nc) in enumerate(count_tuples):
        if g_v[i] >= 12:
            ax.text(g_v[i] / 2, y[i], f"{gc} SKU", va="center", ha="center", color="#ffffff", fontsize=8.0, fontweight="bold", zorder=4)
        if l_v[i] >= 12:
            ax.text(g_v[i] + l_v[i] / 2, y[i], f"{lc} SKU", va="center", ha="center", color="#ffffff", fontsize=8.0, fontweight="bold", zorder=4)
        if n_v[i] >= 12:
            ax.text(g_v[i] + l_v[i] + n_v[i] / 2, y[i], f"{nc} SKU", va="center", ha="center", color="#ffffff", fontsize=8.0, fontweight="bold", zorder=4)

    ax.set_xlim(0, 100)
    ax.set_yticks(y)
    ax.set_yticklabels(cats, fontsize=9.0, fontweight="bold", color="#0f172a")
    ax.tick_params(axis="x", labelsize=7.8, colors="#475569")
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x)}%"))
    ax.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.28), ncol=3, frameon=False, fontsize=7.5)
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


a = require_analysis()

st.markdown(
    f"""
<div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
<div class="miq-eyebrow" style="color:#1f6b43;">CROSS-CHANNEL BENCHMARK · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
<h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">So Sánh Hiệu Quả Giữa Shopee &amp; TikTok Shop</h1>
<div style="font-size:13.5px; color:#64748b;">Đối chiếu tổng quan cơ cấu chi phí, biên lợi nhuận ròng và quy mô lợi nhuận thực tế giữa hai nền tảng · {a.label}</div>
</div>
""",
    unsafe_allow_html=True,
)

cat, end = a.catalog, a.period.end
by_iid = {}
for r in a.results:
    if not r.eligible:
        continue
    iid, _ = cat.resolve(*r.key, end)
    if not iid:
        continue
    plat = str(r.key[0]).upper()
    by_iid.setdefault(iid, {})[plat] = r

pairs = []
for iid, pmap in sorted(by_iid.items()):
    if "SHOPEE" in pmap and "TIKTOK" in pmap:
        rs_sp = pmap["SHOPEE"]
        rs_tt = pmap["TIKTOK"]
        sp_rev = float(rs_sp.revenue or 0)
        tt_rev = float(rs_tt.revenue or 0)
        sp_cogs = float(((rs_sp.cogs or Z) - (rs_sp.cogs_reversal or Z)) if rs_sp.cogs is not None else 0)
        tt_cogs = float(((rs_tt.cogs or Z) - (rs_tt.cogs_reversal or Z)) if rs_tt.cogs is not None else 0)
        sp_fee = float(sum(rs_sp.event_costs.values(), Z))
        tt_fee = float(sum(rs_tt.event_costs.values(), Z))
        sp_comm, sp_ship, sp_mkt = _split_event_costs(rs_sp.event_costs)
        tt_comm, tt_ship, tt_mkt = _split_event_costs(rs_tt.event_costs)
        sp_prof = float(rs_sp.scoped_profit or 0)
        tt_prof = float(rs_tt.scoped_profit or 0)
        sp_m = (sp_prof / sp_rev * 100) if sp_rev > 0 else 0.0
        tt_m = (tt_prof / tt_rev * 100) if tt_rev > 0 else 0.0
        pairs.append({
            "Mã nội bộ": iid,
            "Tên sản phẩm": a.name(rs_sp.key),
            "Số đơn Shopee": int(rs_sp.order_count or 0),
            "Số đơn Tiktok": int(rs_tt.order_count or 0),
            "Sản lượng Shopee": int(rs_sp.quantity or 0),
            "Sản lượng Tiktok": int(rs_tt.quantity or 0),
            "Doanh thu Shopee": sp_rev,
            "Doanh thu Tiktok": tt_rev,
            "Giá vốn Shopee": sp_cogs,
            "Giá vốn Tiktok": tt_cogs,
            "Phí sàn Shopee": sp_fee,
            "Phí sàn Tiktok": tt_fee,
            "Hoa hồng Shopee": sp_comm,
            "Hoa hồng Tiktok": tt_comm,
            "Vận chuyển Shopee": sp_ship,
            "Vận chuyển Tiktok": tt_ship,
            "MKT Shopee": sp_mkt,
            "MKT Tiktok": tt_mkt,
            "Biên Shopee": sp_m,
            "Biên Tiktok": tt_m,
            "Lợi nhuận Shopee": sp_prof,
            "Lợi nhuận Tiktok": tt_prof,
            "_one_side_loss": (sp_prof < 0) ^ (tt_prof < 0),
            "_sp_key": key_str(rs_sp.key),
            "_tt_key": key_str(rs_tt.key),
        })

if not pairs:
    st.info("Chưa có sản phẩm nào đủ điều kiện và có cùng mã nội bộ trên cả Shopee và TikTok Shop để đối chiếu.")
    st.stop()

df_all = pd.DataFrame(pairs)

tot_sp_rev = df_all["Doanh thu Shopee"].sum()
tot_tt_rev = df_all["Doanh thu Tiktok"].sum()
tot_sp_prof = df_all["Lợi nhuận Shopee"].sum()
tot_tt_prof = df_all["Lợi nhuận Tiktok"].sum()
weighted_sp_m = (tot_sp_prof / tot_sp_rev * 100.0) if tot_sp_rev > 0 else 0.0
weighted_tt_m = (tot_tt_prof / tot_tt_rev * 100.0) if tot_tt_rev > 0 else 0.0
lead_channel = "TikTok Shop" if weighted_tt_m > weighted_sp_m else ("Shopee" if weighted_sp_m > weighted_tt_m else "Cân bằng")
lead_color = "#1f6b43" if lead_channel == "TikTok Shop" else "#ee4d2d"

k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(
        f"""
<div class="miq-card">
<div class="miq-eyebrow">Phạm Vi Đối Chiếu Đa Kênh</div>
<div class="miq-kpi-val">{len(df_all)} <span style="font-size:15px;font-weight:500;color:#64748b;">sản phẩm chung</span></div>
<div class="miq-sub">Đã chuẩn hóa cùng mã nội bộ &amp; đủ dữ liệu trên cả 2 sàn</div>
</div>
""",
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
<div class="miq-card">
<div class="miq-eyebrow">Lợi Nhuận Ròng Thực Tế Theo Kênh (VND)</div>
<div class="miq-kpi-val" style="font-size:23px;">
<span style="color:#ee4d2d;">{tot_sp_prof:,.0f} đ</span>
<span style="font-size:14px;color:#94a3b8;font-weight:400;"> vs </span>
<span style="color:#1f6b43;">{tot_tt_prof:,.0f} đ</span>
</div>
<div class="miq-sub">Shopee (trái) so với TikTok Shop (phải)</div>
</div>
""",
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
<div class="miq-card">
<div class="miq-eyebrow">Biên Lợi Nhuận Ròng Theo Kênh (%)</div>
<div class="miq-kpi-val" style="color:{lead_color};">{weighted_sp_m:.1f}% <span style="font-size:14px;color:#94a3b8;font-weight:400;">vs</span> {weighted_tt_m:.1f}%</div>
<div class="miq-sub">Kênh dẫn đầu hiệu quả: <b>{lead_channel}</b> (chênh {abs(weighted_tt_m - weighted_sp_m):.1f} điểm %)</div>
</div>
""",
        unsafe_allow_html=True,
    )

b64_left, b64_right = _render_channel_overview_charts(df_all)
t_left, t_right = st.columns(2, gap="large")
with t_left:
    st.markdown(
        f'<div class="miq-card"><div class="miq-eyebrow">Cơ Cấu Chi Phí &amp; Biên Lợi Nhuận Ròng Theo Kênh (%)</div>'
        f'<div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-bottom:10px;">Tỷ Trọng Giá Vốn, Phí Sàn &amp; Biên Lãi Ròng Trên Doanh Thu</div>'
        f'<img src="data:image/png;base64,{b64_left}" style="width:100%;height:auto;border-radius:6px;" /></div>',
        unsafe_allow_html=True,
    )
with t_right:
    st.markdown(
        f'<div class="miq-card"><div class="miq-eyebrow">Quy Mô Tiền &amp; Lợi Nhuận Ròng Thực Tế Theo Kênh (VND)</div>'
        f'<div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-bottom:10px;">Đối Chiếu Doanh Thu, Giá Vốn, Phí &amp; Lợi Nhuận Thực Tế</div>'
        f'<img src="data:image/png;base64,{b64_right}" style="width:100%;height:auto;border-radius:6px;" /></div>',
        unsafe_allow_html=True,
    )

b_left, b_right = st.columns([1.15, 1.0], gap="large")

with b_left:
    with st.container(border=True):
        st.markdown(
            '<div class="miq-eyebrow">Bóc Tách Khoản Mục Chi Phí Cấp Kênh</div>'
            '<div style="font-size:16px;font-weight:700;color:#0f172a;margin-bottom:4px;">Đối Chiếu Từng Loại Chi Phí &amp; Tỷ Trọng Trên Doanh Thu</div>',
            unsafe_allow_html=True,
        )
        st.caption("Trực quan hóa từng khoản cấu thành chi phí để xác định khoản mục nào đang ăn mòn biên lợi nhuận giữa hai sàn.")

        b64_cost_items = _render_cost_item_breakdown_chart(df_all, tot_sp_rev, tot_tt_rev)
        st.markdown(
            f'<img src="data:image/png;base64,{b64_cost_items}" style="width:100%;height:auto;border-radius:6px;margin-bottom:10px;" />',
            unsafe_allow_html=True,
        )

        sp_ord = int(df_all["Số đơn Shopee"].sum())
        tt_ord = int(df_all["Số đơn Tiktok"].sum())
        sp_qty = int(df_all["Sản lượng Shopee"].sum())
        tt_qty = int(df_all["Sản lượng Tiktok"].sum())
        sp_cg = float(df_all["Giá vốn Shopee"].sum())
        tt_cg = float(df_all["Giá vốn Tiktok"].sum())
        sp_cm = float(df_all["Hoa hồng Shopee"].sum())
        tt_cm = float(df_all["Hoa hồng Tiktok"].sum())
        sp_sh = float(df_all["Vận chuyển Shopee"].sum())
        tt_sh = float(df_all["Vận chuyển Tiktok"].sum())
        sp_mk = float(df_all["MKT Shopee"].sum())
        tt_mk = float(df_all["MKT Tiktok"].sum())

        def _fmt_vnd(v):
            return f"{v:,.0f} đ".replace(",", ".")

        with st.expander("Xem bảng số liệu P&L chi tiết (Đơn hàng, Sản lượng & Khoản mục VND)"):
            pnl_rows = [
                {"Chỉ tiêu": "Tổng số đơn hàng", "Shopee": f"{sp_ord:,}", "TikTok Shop": f"{tt_ord:,}", "Chênh lệch (SP - TT)": f"{sp_ord - tt_ord:+,}"},
                {"Chỉ tiêu": "Tổng sản lượng bán ra", "Shopee": f"{sp_qty:,} sp", "TikTok Shop": f"{tt_qty:,} sp", "Chênh lệch (SP - TT)": f"{sp_qty - tt_qty:+,} sp"},
                {"Chỉ tiêu": "Doanh thu hợp lệ (VND)", "Shopee": _fmt_vnd(tot_sp_rev), "TikTok Shop": _fmt_vnd(tot_tt_rev), "Chênh lệch (SP - TT)": f"{tot_sp_rev - tot_tt_rev:+,.0f} đ".replace(",", ".")},
                {"Chỉ tiêu": "Giá vốn hàng bán (VND)", "Shopee": _fmt_vnd(sp_cg), "TikTok Shop": _fmt_vnd(tt_cg), "Chênh lệch (SP - TT)": f"{sp_cg - tt_cg:+,.0f} đ".replace(",", ".")},
                {"Chỉ tiêu": "Hoa hồng & Phí dịch vụ sàn", "Shopee": _fmt_vnd(sp_cm), "TikTok Shop": _fmt_vnd(tt_cm), "Chênh lệch (SP - TT)": f"{sp_cm - tt_cm:+,.0f} đ".replace(",", ".")},
                {"Chỉ tiêu": "Phí vận chuyển shop chịu", "Shopee": _fmt_vnd(sp_sh), "TikTok Shop": _fmt_vnd(tt_sh), "Chênh lệch (SP - TT)": f"{sp_sh - tt_sh:+,.0f} đ".replace(",", ".")},
                {"Chỉ tiêu": "Voucher, Quảng cáo & Affiliate", "Shopee": _fmt_vnd(sp_mk), "TikTok Shop": _fmt_vnd(tt_mk), "Chênh lệch (SP - TT)": f"{sp_mk - tt_mk:+,.0f} đ".replace(",", ".")},
                {"Chỉ tiêu": "Lợi nhuận ròng thực tế (VND)", "Shopee": _fmt_vnd(tot_sp_prof), "TikTok Shop": _fmt_vnd(tot_tt_prof), "Chênh lệch (SP - TT)": f"{tot_sp_prof - tot_tt_prof:+,.0f} đ".replace(",", ".")},
            ]
            st.dataframe(pd.DataFrame(pnl_rows), hide_index=True, width="stretch")

with b_right:
    with st.container(border=True):
        st.markdown(
            '<div class="miq-eyebrow">Phân Bổ Danh Mục &amp; Điểm Lệch Kênh</div>'
            '<div style="font-size:16px;font-weight:700;color:#0f172a;margin-bottom:4px;">Sức Khỏe Danh Mục &amp; Chẩn Đoán Kênh</div>',
            unsafe_allow_html=True,
        )
        st.caption("Phân bổ tỷ lệ SKU theo ngưỡng biên lợi nhuận và các điểm lệch toàn sàn.")

        b64_health = _render_portfolio_health_chart(df_all)
        st.markdown(f'<img src="data:image/png;base64,{b64_health}" style="width:100%;height:auto;border-radius:6px;margin-bottom:12px;" />', unsafe_allow_html=True)

        sp_fee_share = (tot_sp_rev - tot_sp_prof - sp_cg) / tot_sp_rev * 100.0 if tot_sp_rev > 0 else 0.0
        tt_fee_share = (tot_tt_rev - tot_tt_prof - tt_cg) / tot_tt_rev * 100.0 if tot_tt_rev > 0 else 0.0
        sp_cg_share = sp_cg / tot_sp_rev * 100.0 if tot_sp_rev > 0 else 0.0
        tt_cg_share = tt_cg / tot_tt_rev * 100.0 if tot_tt_rev > 0 else 0.0

        fee_gap = tt_fee_share - sp_fee_share
        cg_gap = tt_cg_share - sp_cg_share
        one_loss_df = df_all[df_all["_one_side_loss"]]
        n_one_loss = len(one_loss_df)

        insights = []
        if abs(fee_gap) >= 0.5:
            high_fee_ch = "TikTok Shop" if fee_gap > 0 else "Shopee"
            insights.append(f'<li style="margin-bottom:6px;"><b>Cơ cấu chi phí vận hành:</b> Tỷ trọng phí sàn &amp; vận chuyển trên <b>{high_fee_ch}</b> cao hơn kênh còn lại <b>{abs(fee_gap):.1f} điểm %</b>.</li>')
        if abs(cg_gap) >= 0.5:
            high_cg_ch = "TikTok Shop" if cg_gap > 0 else "Shopee"
            insights.append(f'<li style="margin-bottom:6px;"><b>Cơ cấu bán hàng:</b> Tỷ trọng giá vốn trên <b>{high_cg_ch}</b> cao hơn <b>{abs(cg_gap):.1f} điểm %</b> (do tỷ trọng bán sản phẩm giá vốn cao hơn).</li>')
        if n_one_loss > 0:
            insights.append(f'<li style="margin-bottom:6px;"><b>Cảnh báo lệch pha 2 sàn:</b> Có <b>{n_one_loss} sản phẩm</b> đang lãi trên 1 sàn nhưng <b>lỗ trên sàn còn lại</b> (có thể bị che khuất nếu chỉ nhìn số gộp).</li>')
        else:
            insights.append('<li style="margin-bottom:6px;"><b>Đồng bộ danh mục:</b> Không có sản phẩm nào bị lỗ cục bộ trên một sàn trong khi sàn kia có lãi.</li>')

        insights_html = "".join(insights)
        st.markdown(
            c.h(
                f"""
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #1f6b43; border-radius:10px; padding:12px 14px; margin-bottom:12px;">
                    <div style="font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:#123B68; margin-bottom:6px;">
                        Thông Điệp Chẩn Đoán Cấp Kênh
                    </div>
                    <ul style="margin:0; padding-left:16px; font-size:12.5px; color:#1e293b; line-height:1.5;">
                        {insights_html}
                    </ul>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        if n_one_loss > 0:
            first_loss = one_loss_df.iloc[0]
            if st.button(f"Soi mã lệch pha đầu tiên ({first_loss['Mã nội bộ']}) tại Chẩn đoán SKU →", type="primary", width="stretch"):
                st.session_state["sku"] = first_loss["_tt_key"] if first_loss["Lợi nhuận Tiktok"] < first_loss["Lợi nhuận Shopee"] else first_loss["_sp_key"]
                st.switch_page("views/detail.py")
        else:
            if st.button("Mở Danh mục & Xếp hạng SKU để xem chi tiết →", width="stretch"):
                st.switch_page("views/skus.py")
