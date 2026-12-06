import base64
import io
from decimal import Decimal as D

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from marginiq.models import ResultStatus
from marginiq.overview import overview
from ui import components as c
from ui.state import require_analysis

Z = D(0)


def _split_event_costs(ec):
    ec = ec or {}
    comm_svc = D(0)
    ship = D(0)
    mkt_other = D(0)
    for k, v in ec.items():
        val = v or D(0)
        kl = str(k).lower()
        if k in ("commission", "service_fee") or "commission" in kl or "service" in kl or "payment" in kl:
            comm_svc += val
        elif k in ("shipping_seller", "carrier_shipping") or "ship" in kl:
            ship += val
        else:
            mkt_other += val
    return float(comm_svc), float(ship), float(mkt_other)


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

    # Biểu đồ 1: Tỷ trọng trên Doanh thu (%)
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
    ax1.barh(y_pos, pr_pos, left=cg_vals + fe_vals, height=0.44, color="#2E8B57", label="Biên lợi nhuận (%)", zorder=3)
    if np.any(pr_neg < 0):
        ax1.barh(y_pos, pr_neg, left=0.0, height=0.44, color="#C43D4B", label="Biên lỗ (%)", zorder=3)

    for idx_y in range(len(cats)):
        if cg_vals[idx_y] >= 8:
            ax1.text(cg_vals[idx_y] / 2, y_pos[idx_y], f"{cg_vals[idx_y]:.1f}%", va="center", ha="center", color="#ffffff", fontsize=8.5, fontweight="bold", zorder=4)
        if fe_vals[idx_y] >= 8:
            ax1.text(cg_vals[idx_y] + fe_vals[idx_y] / 2, y_pos[idx_y], f"{fe_vals[idx_y]:.1f}%", va="center", ha="center", color="#ffffff", fontsize=8.5, fontweight="bold", zorder=4)
        end_x = cg_vals[idx_y] + fe_vals[idx_y] + pr_pos[idx_y]
        pr_col = "#1f6b43" if pr_vals[idx_y] >= 0 else "#b83a48"
        ax1.text(end_x + 1.8, y_pos[idx_y], f"Biên: {pr_vals[idx_y]:+.1f}%", va="center", ha="left", color=pr_col, fontsize=8.5, fontweight="bold", zorder=4)

    max_x1 = max(float(np.max(cg_vals + fe_vals + pr_pos)) * 1.28, 118.0)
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
    fig1.subplots_adjust(left=0.18, right=0.96, top=0.82, bottom=0.18)
    buf1 = io.BytesIO()
    fig1.savefig(buf1, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig1)
    b64_left = base64.b64encode(buf1.getvalue()).decode("ascii")

    # Biểu đồ 2: Quy mô tiền tuyệt đối (VND)
    fig2, ax2 = plt.subplots(figsize=(6.2, 3.0), dpi=160)
    fig2.patch.set_facecolor("#ffffff")
    ax2.set_facecolor("#ffffff")

    metrics = ["Lợi nhuận\nsau phí sàn", "Tổng phí\n& vận hành", "Tổng giá vốn\nhàng bán", "Doanh thu\nhợp lệ"]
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
    ax2.set_xlim(min_v2 - span2 * 0.12, max_v2 + span2 * 0.27)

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
    fig2.subplots_adjust(left=0.20, right=0.96, top=0.82, bottom=0.18)
    buf2 = io.BytesIO()
    fig2.savefig(buf2, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig2)
    b64_right = base64.b64encode(buf2.getvalue()).decode("ascii")

    return b64_left, b64_right


def _render_cost_butterfly_chart(df_cmp, tot_sp_rev, tot_tt_rev):
    """Biểu đồ cánh bướm (Butterfly Chart): Trái = Shopee, Giữa = Khoản mục + Chênh lệch (SP - TT), Phải = TikTok Shop."""
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    sp_cm = float(df_cmp["Hoa hồng Shopee"].sum())
    tt_cm = float(df_cmp["Hoa hồng Tiktok"].sum())
    sp_sh = float(df_cmp["Vận chuyển Shopee"].sum())
    tt_sh = float(df_cmp["Vận chuyển Tiktok"].sum())
    sp_mk = float(df_cmp["MKT Shopee"].sum())
    tt_mk = float(df_cmp["MKT Tiktok"].sum())
    sp_cg = float(df_cmp["Giá vốn Shopee"].sum())
    tt_cg = float(df_cmp["Giá vốn Tiktok"].sum())

    labels = [
        "Voucher, Ads & Affiliate",
        "Phí vận chuyển shop chịu",
        "Hoa hồng & Phí dịch vụ sàn",
        "Giá vốn hàng bán (COGS)",
    ]
    sp_vals = [sp_mk, sp_sh, sp_cm, sp_cg]
    tt_vals = [tt_mk, tt_sh, tt_cm, tt_cg]

    fig, (ax_sp, ax_mid, ax_tt) = plt.subplots(
        1,
        3,
        figsize=(6.5, 3.2),
        dpi=160,
        gridspec_kw={"width_ratios": [1.0, 0.86, 1.0], "wspace": 0.04},
    )
    fig.patch.set_facecolor("#ffffff")
    for ax in (ax_sp, ax_mid, ax_tt):
        ax.set_facecolor("#ffffff")

    y = np.arange(len(labels))
    max_v = max(max(sp_vals + tt_vals), 1.0)
    lim_x = max_v * 1.65

    ax_sp.barh(y, [-v for v in sp_vals], height=0.46, color="#ee4d2d", zorder=3)
    ax_sp.set_xlim(-lim_x, 0)
    ax_sp.axvline(0, color="#cbd5e1", linewidth=1.0, zorder=4)
    ax_sp.set_yticks(y)
    ax_sp.set_yticklabels([])
    ax_sp.set_title("← Shopee", fontsize=9.0, fontweight="bold", color="#c2410c", pad=10)
    ax_sp.tick_params(axis="x", labelsize=7.4, colors="#475569")
    ax_sp.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(abs(x)/1_000_000):,}tr" if abs(x) >= 1_000_000 else (f"{int(abs(x)/1_000):,}k" if abs(x) >= 1_000 else "0")))
    ax_sp.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    for spine in ("top", "right", "left"):
        ax_sp.spines[spine].set_visible(False)

    ax_tt.barh(y, tt_vals, height=0.46, color="#1f6b43", zorder=3)
    ax_tt.set_xlim(0, lim_x)
    ax_tt.axvline(0, color="#cbd5e1", linewidth=1.0, zorder=4)
    ax_tt.set_yticks(y)
    ax_tt.set_yticklabels([])
    ax_tt.set_title("TikTok Shop →", fontsize=9.0, fontweight="bold", color="#047857", pad=10)
    ax_tt.tick_params(axis="x", labelsize=7.4, colors="#475569")
    ax_tt.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(abs(x)/1_000_000):,}tr" if abs(x) >= 1_000_000 else (f"{int(abs(x)/1_000):,}k" if abs(x) >= 1_000 else "0")))
    ax_tt.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)
    for spine in ("top", "right", "left"):
        ax_tt.spines[spine].set_visible(False)

    ax_mid.set_xlim(0, 1)
    ax_mid.set_ylim(-0.55, len(labels) - 0.45)
    ax_mid.set_xticks([])
    ax_mid.set_yticks([])
    ax_mid.set_title("Khoản mục & Lệch (SP−TT)", fontsize=7.9, fontweight="bold", color="#475569", pad=10)
    for spine in ("top", "right", "left", "bottom"):
        ax_mid.spines[spine].set_visible(False)

    for yi, (lbl, vs, vt) in enumerate(zip(labels, sp_vals, tt_vals)):
        ps = (vs / tot_sp_rev * 100.0) if tot_sp_rev > 0 else 0.0
        pt = (vt / tot_tt_rev * 100.0) if tot_tt_rev > 0 else 0.0
        txt_s = f"{vs:,.0f}đ ({ps:.1f}%)".replace(",", ".") if vs > 0 else "0đ"
        txt_t = f"{vt:,.0f}đ ({pt:.1f}%)".replace(",", ".") if vt > 0 else "0đ"

        ax_sp.text(-vs - max_v * 0.03, yi, txt_s, va="center", ha="right", fontsize=7.2, fontweight="bold", color="#c2410c", zorder=5)
        ax_tt.text(vt + max_v * 0.03, yi, txt_t, va="center", ha="left", fontsize=7.2, fontweight="bold", color="#047857", zorder=5)

        diff_v = vs - vt
        if abs(diff_v) < 1:
            diff_str = "Lệch: 0đ"
            diff_col = "#64748b"
        else:
            sign = "+" if diff_v > 0 else "-"
            diff_str = f"SP−TT: {sign}{abs(diff_v):,.0f}đ".replace(",", ".")
            diff_col = "#c2410c" if diff_v > 0 else "#047857"

        ax_mid.text(0.5, yi + 0.12, lbl, va="center", ha="center", fontsize=7.5, fontweight="bold", color="#0f172a")
        ax_mid.text(0.5, yi - 0.14, diff_str, va="center", ha="center", fontsize=7.0, fontweight="bold", color=diff_col)

    fig.subplots_adjust(left=0.03, right=0.97, top=0.85, bottom=0.14)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _render_portfolio_health_chart(df_cmp, target_pct=None):
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]
    n = max(len(df_cmp), 1)
    thr = target_pct if target_pct is not None else 0.0

    def _buckets(series_m):
        if target_pct is not None:
            good = int((series_m >= thr).sum())
            low_m = int(((series_m >= 0.0) & (series_m < thr)).sum())
            loss = int((series_m < 0.0).sum())
        else:
            good = int((series_m >= 0.0).sum())
            low_m = 0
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

    lbl_good = f"Đạt mục tiêu R02 (≥ {thr:.0f}%)" if target_pct is not None else "Có lãi (≥ 0%)"
    ax.barh(y, g_v, height=0.46, color="#2E8B57", label=lbl_good, zorder=3)
    if target_pct is not None:
        ax.barh(y, l_v, left=g_v, height=0.46, color="#D69E2E", label=f"Biên mỏng R02 (0–{thr:.0f}%)", zorder=3)
    ax.barh(y, n_v, left=g_v + l_v, height=0.46, color="#C43D4B", label="Lỗ ròng R01 (< 0%)", zorder=3)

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
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.30), ncol=3 if target_pct is not None else 2, frameon=False, fontsize=7.3)
    fig.subplots_adjust(left=0.20, right=0.96, top=0.75, bottom=0.18)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=160, facecolor="#ffffff")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


a = require_analysis()

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">PROFITABILITY &amp; CHANNEL OVERVIEW · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Tổng Quan Khả Năng Sinh Lời &amp; Đối Chiếu Sàn</h1>
        <div style="font-size:13.5px; color:#64748b;">Số liệu trung thực theo đúng phạm vi dữ liệu đã nạp &amp; chuẩn hóa giữa Shopee và TikTok Shop · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

rs = c.shared_filters(a, show_search=False)
ov = overview(rs, a.attr)

below_target_keys = {f.sku_key for f in a.diag.findings if f.rule_id == "R02"}
n_prof_ok = n_below_target = n_loss = n_inc = n_ndef = n_nosales = n_rev_blk = 0
prof_ok_sum = below_target_sum = loss_sum = Z

for r in rs:
    if r.eligible:
        if r.scoped_profit < 0:
            n_loss += 1
            loss_sum += r.scoped_profit
        elif r.key in below_target_keys:
            n_below_target += 1
            below_target_sum += r.scoped_profit
        else:
            n_prof_ok += 1
            prof_ok_sum += r.scoped_profit
    elif r.status == ResultStatus.INCOMPLETE:
        n_inc += 1
    elif r.status == ResultStatus.NOT_DEFINED:
        n_ndef += 1
    elif r.status == ResultStatus.NO_SALES:
        n_nosales += 1
    else:
        n_rev_blk += 1

target_m = a.th.target_margin
target_pct = float(target_m * 100) if target_m is not None else None
channel_gap_th = getattr(a.th, "channel_gap", None)
channel_gap_pct = float(channel_gap_th * 100) if channel_gap_th is not None else None

# PHẦN 1: 4 KPI Cards Toàn Shop (CSS Grid: thẻ cao nhất hàng tự làm chuẩn cho cả 4 thẻ)
for cur, v in ov["by_currency"].items():
    p = v["scoped_profit"]
    wm = v["weighted_margin"]
    rev_tot = sum((r.revenue for r in rs if r.eligible and r.currency == cur and r.revenue), Z)
    prof_accent = "#1f6b43" if p >= 0 else "#b83a48"
    prof_bg = "#f0fdf4" if p >= 0 else "#fef2f2"

    badge_html = '<span style="background:#f1f5f9; color:#475569; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">Chưa đặt ngưỡng</span>'
    foot_left = "Ngưỡng R02: chưa cấu hình"
    foot_right = "LOCK-15"
    m_accent = "#123B68"
    if wm is not None and target_m is not None:
        diff_pp = float((wm - target_m) * 100)
        if wm >= target_m:
            m_accent = "#1f6b43"
            badge_html = '<span style="background:#f0fdf4; color:#1f6b43; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">Đạt mục tiêu</span>'
        else:
            m_accent = "#c97a18"
            badge_html = '<span style="background:#fffbeb; color:#b45309; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">Dưới mục tiêu</span>'
        foot_left = f"Mục tiêu: {c.pct(target_m)}"
        foot_right = f"{diff_pp:+.1f} điểm %"

    n_wait = n_inc + n_ndef + n_rev_blk

    kpi_grid_html = (
        '<div style="display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:16px; align-items:stretch; margin-bottom:6px;">'
        # Card 1
        f'<div class="miq-card" style="border-top:3.5px solid {prof_accent}; padding:16px 18px; display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'
        '<div>'
        '<div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">'
        '<span class="miq-eyebrow" style="margin:0;">Lợi Nhuận Ròng</span>'
        f'<span style="background:{prof_bg}; color:{prof_accent}; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">{"Có lãi" if p >= 0 else "Đang lỗ"}</span>'
        '</div>'
        f'<div class="miq-kpi-val" style="color:{prof_accent}; font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap; margin:4px 0 6px 0;">{c.vnd(p)} <span style="font-size:12.5px;font-weight:500;color:#64748b;">{cur}</span></div>'
        '</div>'
        '<div style="border-top:1px solid #f1f5f9; padding-top:8px; margin-top:10px; font-size:12px; color:#64748b; display:flex; justify-content:space-between; gap:6px;">'
        f'<span>{v["eligible_skus"]} SKU đủ căn cứ</span>'
        f'<span>Phủ DT: <b style="color:#0f172a;">{c.pct(v["revenue_coverage"], 0)}</b></span>'
        '</div>'
        '</div>'
        # Card 2
        f'<div class="miq-card" style="border-top:3.5px solid {m_accent}; padding:16px 18px; display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'
        '<div>'
        '<div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">'
        '<span class="miq-eyebrow" style="margin:0;">Biên Gia Quyền</span>'
        f'{badge_html}'
        '</div>'
        f'<div class="miq-kpi-val" style="color:{m_accent}; font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap; margin:4px 0 6px 0;">{c.pct(wm)}</div>'
        '</div>'
        '<div style="border-top:1px solid #f1f5f9; padding-top:8px; margin-top:10px; font-size:12px; color:#64748b; display:flex; justify-content:space-between; gap:6px;">'
        f'<span>{foot_left}</span>'
        f'<b style="color:{m_accent};">{foot_right}</b>'
        '</div>'
        '</div>'
        # Card 3
        '<div class="miq-card" style="border-top:3.5px solid #2F6FA5; padding:16px 18px; display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'
        '<div>'
        '<div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">'
        '<span class="miq-eyebrow" style="margin:0;">Doanh Thu Hợp Lệ</span>'
        '<span style="background:#eff6ff; color:#123B68; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">Chuẩn hóa</span>'
        '</div>'
        f'<div class="miq-kpi-val" style="color:#0f172a; font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap; margin:4px 0 6px 0;">{c.vnd(rev_tot)} <span style="font-size:12.5px;font-weight:500;color:#64748b;">{cur}</span></div>'
        '</div>'
        '<div style="border-top:1px solid #f1f5f9; padding-top:8px; margin-top:10px; font-size:12px; color:#64748b; display:flex; justify-content:space-between; gap:6px;">'
        '<span>Đã loại đơn hủy/hoàn</span>'
        f'<span>Tách riêng: <b>{v["excluded_skus"]} SKU</b></span>'
        '</div>'
        '</div>'
        # Card 4
        '<div class="miq-card" style="border-top:3.5px solid #64748b; padding:16px 18px; display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'
        '<div>'
        '<div style="display:flex; justify-content:space-between; align-items:center; gap:6px; margin-bottom:8px;">'
        '<span class="miq-eyebrow" style="margin:0;">Danh Mục Đang Xét</span>'
        '<span style="background:#f1f5f9; color:#334155; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; white-space:nowrap;">Rule R01–R09</span>'
        '</div>'
        f'<div class="miq-kpi-val" style="color:#0f172a; font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap; margin:4px 0 6px 0;">{len(rs)} <span style="font-size:12.5px;font-weight:500;color:#64748b;">SKU</span></div>'
        '</div>'
        '<div style="border-top:1px solid #f1f5f9; padding-top:8px; margin-top:10px; font-size:11.8px; color:#475569; display:flex; justify-content:space-between; gap:4px; white-space:nowrap;">'
        f'<span><b style="color:#1f6b43;">{n_prof_ok}</b> chuẩn</span>'
        f'<span><b style="color:#c97a18;">{n_below_target}</b> mỏng</span>'
        f'<span><b style="color:#b83a48;">{n_loss}</b> lỗ</span>'
        f'<span><b style="color:#64748b;">{n_wait}</b> thiếu</span>'
        '</div>'
        '</div>'
        '</div>'
    )
    st.markdown(c.h(kpi_grid_html), unsafe_allow_html=True)

if not ov["by_currency"]:
    st.warning("Chưa có SKU nào đủ điều kiện tổng hợp theo bộ lọc hiện tại.")

# 2 Cột Toàn Shop: Phân bổ SKU (tách các thẻ con thoáng, không dính chữ) & Thác ăn mòn doanh thu -> Bằng chiều cao 100%
tot_sku_cnt = max(len(rs), 1)
n_missing_grp = n_inc + n_ndef + n_rev_blk
pct_ok = n_prof_ok / tot_sku_cnt * 100
pct_thin = n_below_target / tot_sku_cnt * 100
pct_loss = n_loss / tot_sku_cnt * 100
pct_miss = n_missing_grp / tot_sku_cnt * 100
pct_nosale = n_nosales / tot_sku_cnt * 100

el_rs = [r for r in rs if r.eligible and r.revenue and r.revenue > 0]
tot_rev = sum((r.revenue for r in el_rs), Z)
tot_cogs = sum(((r.cogs or Z) - (r.cogs_reversal or Z) for r in el_rs), Z)
tot_comm = sum((r.event_costs.get("commission", Z) + r.event_costs.get("service_fee", Z) for r in el_rs), Z)
tot_ship = sum((r.event_costs.get("shipping_seller", Z) + r.event_costs.get("carrier_shipping", Z) for r in el_rs), Z)
tot_other = sum((sum((v for k, v in r.event_costs.items() if k not in ("commission", "service_fee", "shipping_seller", "carrier_shipping")), Z) for r in el_rs), Z)
tot_prof = sum((r.scoped_profit for r in el_rs), Z)

if tot_rev > 0:
    leak_rows = [
        ("Giá vốn hàng bán (COGS)", tot_cogs, "#123B68"),
        ("Phí sàn & Dịch vụ (Hoa hồng, Freeship/Voucher)", tot_comm, "#64748b"),
        ("Phí vận chuyển người bán chịu", tot_ship, "#D69E2E"),
        ("Chi phí tiếp thị & Điều chỉnh khác", tot_other, "#fb7185"),
        ("Lợi nhuận sau giá vốn & phí sàn", tot_prof, "#2E8B57" if tot_prof >= 0 else "#C43D4B"),
    ]
    leak_html_parts = []
    for label_row, val_row, color_hex in leak_rows:
        pct_val = max(0.0, min(100.0, float(val_row / tot_rev) * 100))
        leak_html_parts.append(
            f'<div style="margin-bottom:13px;">'
            f'<div style="display:flex; justify-content:space-between; align-items:baseline; font-size:12.8px; margin-bottom:5px; gap:10px;">'
            f'<span style="color:#334155; font-weight:500;">{label_row}</span>'
            f'<span style="color:#0f172a; font-weight:700; white-space:nowrap;">{float(val_row / tot_rev)*100:.1f}% <span style="color:#64748b; font-weight:400;">· {c.vnd(val_row)}</span></span>'
            f'</div>'
            f'<div style="width:100%; height:7px; background:#f1f5f9; border-radius:999px; overflow:hidden;">'
            f'<div style="width:{pct_val:.1f}%; height:100%; background:{color_hex}; border-radius:999px;"></div>'
            f'</div></div>'
        )
    leak_block_html = "".join(leak_html_parts)
else:
    leak_block_html = '<div style="padding:18px; background:#f8fafc; border-radius:10px; color:#64748b; font-size:13px;">Chưa có doanh thu hợp lệ để phân rã cơ cấu chi phí.</div>'

html_split_cards = (
    '<div style="display:grid; grid-template-columns:1fr 1fr; gap:20px; align-items:stretch;">'
    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; padding:20px 22px; box-sizing:border-box;">'
    '<div>'
    '<div class="miq-eyebrow">Phân Bổ Danh Mục Toàn Shop</div>'
    '<div style="font-size:16.5px; font-weight:700; color:#0f172a; margin:3px 0 4px 0;">Phân Bố Biên Lợi Nhuận Theo Nhóm SKU</div>'
    '<div style="font-size:12.5px; color:#64748b; margin-bottom:16px;">Tỷ trọng số lượng SKU đạt chuẩn, biên mỏng, thua lỗ hoặc thiếu dữ liệu trên toàn bộ phạm vi lọc.</div>'
    f'<div style="width:100%; height:12px; background:#f1f5f9; border-radius:999px; overflow:hidden; display:flex; gap:2px; margin-bottom:16px;">'
    f'<div style="width:{pct_ok:.2f}%; background:#1f6b43;" title="Đạt mục tiêu: {n_prof_ok} SKU"></div>'
    f'<div style="width:{pct_thin:.2f}%; background:#eab308;" title="Lãi mỏng: {n_below_target} SKU"></div>'
    f'<div style="width:{pct_loss:.2f}%; background:#b83a48;" title="Đang lỗ: {n_loss} SKU"></div>'
    f'<div style="width:{pct_miss:.2f}%; background:#94a3b8;" title="Thiếu dữ liệu: {n_missing_grp} SKU"></div>'
    f'<div style="width:{pct_nosale:.2f}%; background:#cbd5e1;" title="Không phát sinh đơn: {n_nosales} SKU"></div>'
    f'</div>'
    '<div style="display:grid; grid-template-columns:1fr 1fr; gap:12px;">'
    f'<div style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #1f6b43; border-radius:10px; padding:11px 13px;">'
    f'<div style="display:flex; justify-content:space-between; align-items:center; font-size:11.5px; color:#166534; font-weight:600;"><span>Đạt mục tiêu</span><span>{pct_ok:.0f}%</span></div>'
    f'<div style="font-size:18px; font-weight:700; color:#14532d; margin:3px 0 2px 0;">{n_prof_ok} SKU</div>'
    f'<div style="font-size:12px; color:#15803d; font-weight:500;">{c.vnd(prof_ok_sum)}</div>'
    f'</div>'
    f'<div style="background:#fffbeb; border:1px solid #fde68a; border-left:4px solid #eab308; border-radius:10px; padding:11px 13px;">'
    f'<div style="display:flex; justify-content:space-between; align-items:center; font-size:11.5px; color:#92400e; font-weight:600;"><span>Biên mỏng (R02)</span><span>{pct_thin:.0f}%</span></div>'
    f'<div style="font-size:18px; font-weight:700; color:#78350f; margin:3px 0 2px 0;">{n_below_target} SKU</div>'
    f'<div style="font-size:12px; color:#b45309; font-weight:500;">{c.vnd(below_target_sum)}</div>'
    f'</div>'
    f'<div style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #b83a48; border-radius:10px; padding:11px 13px;">'
    f'<div style="display:flex; justify-content:space-between; align-items:center; font-size:11.5px; color:#991b1b; font-weight:600;"><span>Đang thua lỗ (R01)</span><span>{pct_loss:.0f}%</span></div>'
    f'<div style="font-size:18px; font-weight:700; color:#7f1d1d; margin:3px 0 2px 0;">{n_loss} SKU</div>'
    f'<div style="font-size:12px; color:#b83a48; font-weight:500;">{c.vnd(loss_sum)}</div>'
    f'</div>'
    f'<div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #94a3b8; border-radius:10px; padding:11px 13px;">'
    f'<div style="display:flex; justify-content:space-between; align-items:center; font-size:11.5px; color:#475569; font-weight:600;"><span>Thiếu dữ liệu / 0 đơn</span><span>{pct_miss + pct_nosale:.0f}%</span></div>'
    f'<div style="font-size:18px; font-weight:700; color:#334155; margin:3px 0 2px 0;">{n_missing_grp + n_nosales} SKU</div>'
    f'<div style="font-size:12px; color:#64748b;">{n_missing_grp} thiếu giá · {n_nosales} không đơn</div>'
    f'</div>'
    '</div>'
    '</div>'
    '</div>'
    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; padding:20px 22px; box-sizing:border-box;">'
    '<div>'
    '<div class="miq-eyebrow">Thác Ăn Mòn Doanh Thu Hợp Nhất</div>'
    '<div style="font-size:16.5px; font-weight:700; color:#0f172a; margin:3px 0 4px 0;">Đối Soát Chi Phí &amp; Ăn Mòn Doanh Thu</div>'
    '<div style="font-size:12.5px; color:#64748b; margin-bottom:16px;">Tỷ trọng từng nhóm chi phí trừ dần từ doanh thu hợp lệ để tạo ra lợi nhuận sau giá vốn và phí sàn.</div>'
    f'{leak_block_html}'
    '</div>'
    '</div>'
    '</div>'
)
st.markdown(c.h(html_split_cards), unsafe_allow_html=True)

# PHẦN 2: ĐỐI CHIẾU HIỆU QUẢ GIỮA SHOPEE & TIKTOK SHOP
st.markdown(
    """
    <div style="border-top:1px solid #e2e8f0; margin-top:1.5rem; padding-top:1.25rem; margin-bottom:1rem;">
        <div class="miq-eyebrow" style="color:#123B68;">CROSS-CHANNEL BENCHMARK · SHOPEE VS. TIKTOK SHOP</div>
        <h2 style="font-size:21px; font-weight:700; color:#0f172a; margin:0.2rem 0;">Đối Chiếu Hiệu Quả &amp; Cấu Trúc Chi Phí Theo Sàn</h2>
        <div style="font-size:13px; color:#64748b;">Đối chiếu ngang trên nhóm sản phẩm chung có mặt đồng thời ở cả 2 sàn (đảm bảo cùng mặt bằng so sánh theo Comparison Gate CMP-01..04).</div>
    </div>
    """,
    unsafe_allow_html=True,
)

cat, end = a.catalog, a.period.end
by_iid = {}
for r in rs:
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
        })

if pairs:
    df_all = pd.DataFrame(pairs)
    tot_sp_rev = float(df_all["Doanh thu Shopee"].sum())
    tot_tt_rev = float(df_all["Doanh thu Tiktok"].sum())
    tot_sp_prof = float(df_all["Lợi nhuận Shopee"].sum())
    tot_tt_prof = float(df_all["Lợi nhuận Tiktok"].sum())
    tot_sp_fee = float(df_all["Phí sàn Shopee"].sum())
    tot_tt_fee = float(df_all["Phí sàn Tiktok"].sum())

    weighted_sp_m = (tot_sp_prof / tot_sp_rev * 100.0) if tot_sp_rev > 0 else 0.0
    weighted_tt_m = (tot_tt_prof / tot_tt_rev * 100.0) if tot_tt_rev > 0 else 0.0
    lead_channel = "TikTok Shop" if weighted_tt_m > weighted_sp_m else ("Shopee" if weighted_sp_m > weighted_tt_m else "Cân bằng")
    lead_color = "#1f6b43" if lead_channel == "TikTok Shop" else "#ee4d2d"

    ck1, ck2, ck3 = st.columns(3)
    with ck1:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Phạm Vi Đối Chiếu Đa Kênh</div>
                <div class="miq-kpi-val">{len(df_all)} <span style="font-size:15px;font-weight:500;color:#64748b;">sản phẩm chung</span></div>
                <div class="miq-sub">Chỉ tính các mã đã crosswalk trên cả 2 sàn</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with ck2:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Lợi Nhuận Nhóm Sản Phẩm Chung (VND)</div>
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
    with ck3:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Biên Lợi Nhuận Nhóm Chung (%)</div>
                <div class="miq-kpi-val" style="color:{lead_color};">{weighted_sp_m:.1f}% <span style="font-size:14px;color:#94a3b8;font-weight:400;">vs</span> {weighted_tt_m:.1f}%</div>
                <div class="miq-sub">Kênh dẫn đầu hiệu quả: <b>{lead_channel}</b> (chênh {abs(weighted_tt_m - weighted_sp_m):.1f} điểm %)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # HÀNG BIỂU ĐỒ 1: CSS Grid align-items:stretch -> 2 khung chữ nhật CÙNG HÀNG có CHIỀU CAO BẰNG NHAU TUYỆT ĐỐI
    b64_left, b64_right = _render_channel_overview_charts(df_all)
    st.markdown(
        f"""
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:20px; align-items:stretch; margin-bottom:16px;">
            <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                <div>
                    <div class="miq-eyebrow">Cơ Cấu Chi Phí &amp; Biên Lợi Nhuận (%)</div>
                    <div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-top:2px;">Tỷ Trọng Giá Vốn, Phí Sàn &amp; Biên Lãi Trên Doanh Thu</div>
                </div>
                <div style="margin-top:10px; display:flex; align-items:center; justify-content:center;">
                    <img src="data:image/png;base64,{b64_left}" style="width:100%; height:270px; object-fit:contain; border-radius:6px;" />
                </div>
            </div>
            <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                <div>
                    <div class="miq-eyebrow">Quy Mô Tiền &amp; Lợi Nhuận Thực Tế (VND)</div>
                    <div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-top:2px;">Đối Chiếu Doanh Thu, Giá Vốn, Phí &amp; Lợi Nhuận</div>
                </div>
                <div style="margin-top:10px; display:flex; align-items:center; justify-content:center;">
                    <img src="data:image/png;base64,{b64_right}" style="width:100%; height:270px; object-fit:contain; border-radius:6px;" />
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # HÀNG BIỂU ĐỒ 2: Biểu đồ cánh bướm (trái) & Phân bổ danh mục + Chẩn đoán R02/R06 (phải) -> CSS Grid align-items:stretch CÙNG CHIỀU CAO
    b64_butterfly = _render_cost_butterfly_chart(df_all, tot_sp_rev, tot_tt_rev)
    b64_health = _render_portfolio_health_chart(df_all, target_pct=target_pct)

    sp_fee_share = (tot_sp_fee / tot_sp_rev * 100.0) if tot_sp_rev > 0 else 0.0
    tt_fee_share = (tot_tt_fee / tot_tt_rev * 100.0) if tot_tt_rev > 0 else 0.0
    fee_gap = tt_fee_share - sp_fee_share
    margin_gap = abs(weighted_tt_m - weighted_sp_m)
    one_loss_df = df_all[df_all["_one_side_loss"]]
    n_one_loss = len(one_loss_df)

    insights = []
    if target_pct is not None:
        low_channels = []
        if weighted_sp_m < target_pct:
            low_channels.append(f"Shopee ({weighted_sp_m:.1f}%)")
        if weighted_tt_m < target_pct:
            low_channels.append(f"TikTok Shop ({weighted_tt_m:.1f}%)")
        if low_channels:
            insights.append(f'<li style="margin-bottom:5px;"><b>[Rule R02 · Target Margin {target_pct:.0f}%]:</b> Kênh <b>{", ".join(low_channels)}</b> đang thấp hơn biên mục tiêu cấu hình.</li>')
        else:
            insights.append(f'<li style="margin-bottom:5px;"><b>[Rule R02 · Target Margin {target_pct:.0f}%]:</b> Cả 2 sàn đều đạt biên mục tiêu cấu hình (Shopee {weighted_sp_m:.1f}%, TikTok {weighted_tt_m:.1f}%).</li>')
    else:
        insights.append('<li style="margin-bottom:5px;"><b>[Rule R02 · LOCK-15]:</b> Chưa cấu hình ngưỡng Target Margin cho shop; hệ thống không áp ngưỡng mặc định.</li>')

    if channel_gap_pct is not None:
        r06_state = "vượt ngưỡng cảnh báo R06" if margin_gap > channel_gap_pct else "nằm trong ngưỡng cho phép"
        insights.append(f'<li style="margin-bottom:5px;"><b>[Rule R06 · Channel Gap {channel_gap_pct:.0f} điểm %]:</b> Biên 2 sàn chênh <b>{margin_gap:.1f} điểm %</b> ({r06_state}); tỷ trọng phí <b>{"TikTok" if fee_gap > 0 else "Shopee"}</b> cao hơn <b>{abs(fee_gap):.1f} điểm %</b>.</li>')
    else:
        insights.append(f'<li style="margin-bottom:5px;"><b>[Rule R06 · Chênh lệch kênh]:</b> Biên 2 sàn chênh <b>{margin_gap:.1f} điểm %</b> (tỷ trọng phí <b>{"TikTok" if fee_gap > 0 else "Shopee"}</b> cao hơn <b>{abs(fee_gap):.1f} điểm %</b>).</li>')

    if n_one_loss > 0:
        insights.append(f'<li style="margin-bottom:0;"><b>[Lệch hiệu quả 2 sàn · R01 cục bộ]:</b> Có <b>{n_one_loss} sản phẩm</b> có lãi trên 1 sàn nhưng <b>lỗ ròng trên sàn còn lại</b> (bản ghi lỗ vẫn giữ riêng tại mục Cảnh báo SKU).</li>')
    else:
        insights.append('<li style="margin-bottom:0;"><b>[Đồng bộ R01]:</b> Không có sản phẩm chung nào bị lỗ cục bộ trên một sàn trong khi sàn kia có lãi.</li>')

    insights_html = "".join(insights)
    sub_health = (
        f"Phân tầng theo ngưỡng R02 ({target_pct:.0f}%) và R01 (< 0%) từ cấu hình shop"
        if target_pct is not None
        else "Phân tầng theo R01 (< 0%); chưa cấu hình ngưỡng R02 theo LOCK-15"
    )

    st.markdown(
        f"""
        <div style="display:grid; grid-template-columns:1.15fr 1fr; gap:20px; align-items:stretch;">
            <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                <div>
                    <div class="miq-eyebrow">Biểu Đồ Cánh Bướm · Bóc Tách Chi Phí &amp; Chênh Lệch</div>
                    <div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-top:2px;">Đối Chiếu Từng Loại Chi Phí, Tỷ Trọng &amp; Chênh Lệch (SP − TT)</div>
                    <div style="font-size:12.5px;color:#64748b;margin-top:2px;">Cánh trái: Shopee · Trục giữa: Khoản mục &amp; mức chênh lệch · Cánh phải: TikTok Shop</div>
                </div>
                <div style="margin-top:8px; display:flex; align-items:center; justify-content:center;">
                    <img src="data:image/png;base64,{b64_butterfly}" style="width:100%; height:310px; object-fit:contain; border-radius:6px;" />
                </div>
            </div>
            <div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">
                <div>
                    <div class="miq-eyebrow">Đánh Giá Ngưỡng R02/R06 &amp; Sức Khỏe Kênh</div>
                    <div style="font-size:15.5px;font-weight:700;color:#0f172a;margin-top:2px;">Phân Bổ Danh Mục &amp; Chẩn Đoán Ngưỡng Kênh</div>
                    <div style="font-size:12.5px;color:#64748b;margin-top:2px;">{sub_health}</div>
                </div>
                <div style="margin:6px 0; display:flex; align-items:center; justify-content:center;">
                    <img src="data:image/png;base64,{b64_health}" style="width:100%; height:155px; object-fit:contain; border-radius:6px;" />
                </div>
                <div style="background:#f8fafc; border:1px solid #e2e8f0; border-left:4px solid #1f6b43; border-radius:10px; padding:10px 12px;">
                    <div style="font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:#123B68; margin-bottom:4px;">
                        Chẩn Đoán Theo Rule R02 / R06 &amp; LOCK-15
                    </div>
                    <ul style="margin:0; padding-left:16px; font-size:12.2px; color:#1e293b; line-height:1.45;">
                        {insights_html}
                    </ul>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.info("Chưa có sản phẩm nào đủ điều kiện và có cùng mã nội bộ trên cả Shopee và TikTok Shop theo bộ lọc hiện tại.")

tot_unalloc = sum(
    float(x.get("total", x.get("amount", x.get("value", 0))) if isinstance(x, dict) else getattr(x, "total", getattr(x, "amount", 0)))
    for x in ov.get("shared_unallocated_costs", [])
)
if ov.get("shared_unallocated_costs"):
    st.info(
        f"Có **{len(ov['shared_unallocated_costs'])} khoản chi phí cấp Shop / Chiến dịch** chưa có cơ sở phân bổ xuống từng SKU (tổng **{c.vnd(tot_unalloc)}**). "
        "Hệ thống hiển thị riêng theo LOCK-04/LOCK-06 để tránh làm sai lệch biên lợi nhuận từng sản phẩm."
    )
