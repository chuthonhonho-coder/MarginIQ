import base64

import io

import re

from decimal import Decimal as D



import matplotlib.pyplot as plt

import numpy as np

import pandas as pd

import streamlit as st



from ui import components as c

from ui.state import key_str, require_analysis



Z = D(0)





def _render_sku_waterfall_html(r):

    rev = float(r.revenue or 0)

    net_c = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)

    prof = float(r.scoped_profit or 0)



    steps = [("Doanh thu\nhợp lệ", rev, "base")]

    if net_c > 0:

        steps.append(("Giá vốn\nhàng bán", -net_c, "neg"))



    fee_names = {

        "commission": "Hoa hồng\nsàn",

        "commission_fee": "Hoa hồng\nsàn",

        "service_fee": "Phí dịch vụ\nsàn",

        "shipping_seller": "Phí vận\nchuyển",

        "seller_shipping": "Phí vận\nchuyển",

        "carrier_shipping": "Phí giao\nhàng",

        "seller_voucher": "Voucher\nshop",

        "discount": "Chiết khấu\nshop",

        "ads": "Quảng cáo",

        "affiliate": "Affiliate",

        "affiliate_fee": "Affiliate",

        "payment_fee": "Phí thanh\ntoán",

        "adjustment": "Điều chỉnh",

    }

    if getattr(r, "event_costs", None):

        for fk, fv in r.event_costs.items():

            val = float(fv or 0)

            if val != 0:

                steps.append((fee_names.get(str(fk), str(fk).replace("_", " ").capitalize()), -abs(val), "neg"))



    steps.append(("Lợi nhuận\nròng", prof, "end"))



    labels = [s[0] for s in steps]

    values = [s[1] for s in steps]

    kinds = [s[2] for s in steps]



    bottoms = []

    heights = []

    colors = []

    running = 0.0

    run_levels = []



    for val, kind in zip(values, kinds):

        if kind == "base":

            bottoms.append(0.0)

            heights.append(val)

            colors.append("#123B68")

            running = val

            run_levels.append((0.0, val))

        elif kind == "end":

            bottoms.append(0.0)

            heights.append(val)

            colors.append("#2E8B57" if val >= 0 else "#C43D4B")

            run_levels.append((0.0, val))

        else:

            prev = running

            running = prev + val

            bottoms.append(prev)

            heights.append(val)

            colors.append("#E06D75")

            run_levels.append((prev, running))



    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    fig, ax = plt.subplots(figsize=(6.4, 3.2), dpi=160)

    fig.patch.set_facecolor("#ffffff")

    ax.set_facecolor("#ffffff")



    x_idx = np.arange(len(labels))

    bar_w = 0.48

    bars = ax.bar(x_idx, heights, bottom=bottoms, width=bar_w, color=colors, zorder=3)



    # Đường nối bậc thang giữa các cột liên tiếp

    for i in range(len(steps) - 1):

        y_conn = run_levels[i][1]

        ax.plot(

            [x_idx[i] + bar_w / 2.0, x_idx[i + 1] - bar_w / 2.0],

            [y_conn, y_conn],

            color="#94a3b8",

            linestyle="--",

            linewidth=0.95,

            zorder=2,

        )



    ax.axhline(0, color="#64748b", linewidth=1.0, zorder=2)

    ax.grid(axis="y", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)

    ax.spines["top"].set_visible(False)

    ax.spines["right"].set_visible(False)

    ax.spines["left"].set_color("#cbd5e1")

    ax.spines["bottom"].set_color("#cbd5e1")



    all_tops = [max(b, b + h, 0.0) for b, h in zip(bottoms, heights)]

    all_bots = [min(b, b + h, 0.0) for b, h in zip(bottoms, heights)]

    y_max = max(all_tops) if all_tops else 1.0

    y_min = min(all_bots) if all_bots else 0.0

    span = max(y_max - y_min, 1.0)

    ax.set_ylim(y_min - span * 0.16, y_max + span * 0.18)



    ax.set_xticks(x_idx)

    ax.set_xticklabels(labels, fontsize=8.5, color="#1e293b")

    ax.set_ylabel("Giá trị (VND)", fontsize=8.5, color="#475569")

    ax.tick_params(axis="y", labelsize=8, colors="#475569")

    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{int(y):,}".replace(",", ".")))



    for idx_b, (b, h, val, kind) in enumerate(zip(bottoms, heights, values, kinds)):

        top_edge = max(b, b + h)

        bot_edge = min(b, b + h)

        if kind == "base":

            txt = f"+{val:,.0f}".replace(",", ".")

            tc = "#123B68"

            y_pos, va = top_edge + span * 0.03, "bottom"

        elif kind == "end":

            sg = "+" if val > 0 else ("-" if val < 0 else "")

            txt = f"{sg}{abs(val):,.0f}".replace(",", ".")

            tc = "#2E8B57" if val >= 0 else "#C43D4B"

            if val >= 0:

                y_pos, va = top_edge + span * 0.03, "bottom"

            else:

                y_pos, va = bot_edge - span * 0.03, "top"

        else:

            txt = f"-{abs(val):,.0f}".replace(",", ".")

            tc = "#b83a48"

            if b + h < 0 and b > 0:

                y_pos, va = top_edge + span * 0.03, "bottom"

            elif val < 0 and b <= 0:

                y_pos, va = bot_edge - span * 0.03, "top"

            else:

                y_pos, va = top_edge + span * 0.03, "bottom"



        ax.text(

            idx_b,

            y_pos,

            txt,

            ha="center",

            va=va,

            fontsize=8,

            fontweight="bold",

            color=tc,

            zorder=5,

        )



    fig.tight_layout()

    buf = io.BytesIO()

    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")

    plt.close(fig)

    b64 = base64.b64encode(buf.getvalue()).decode("ascii")



    return (

        f'<div class="miq-chart-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:14px 16px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">'

        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:4px;">'

        f'<span style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em;">Biểu Đồ Thác Nước Cấu Trúc Lợi Nhuận</span>'

        f'<div style="display:flex; gap:10px; font-size:10.5px; color:#475569;">'

        f'<span><span style="display:inline-block;width:9px;height:9px;background:#123B68;border-radius:2px;margin-right:4px;"></span>Doanh thu</span>'

        f'<span><span style="display:inline-block;width:9px;height:9px;background:#E06D75;border-radius:2px;margin-right:4px;"></span>Chi phí trừ</span>'

        f'<span><span style="display:inline-block;width:9px;height:9px;background:#2E8B57;border-radius:2px;margin-right:4px;"></span>Lãi / Lỗ ròng</span>'

        f'</div></div>'

        f'<div style="text-align:center; margin-top:6px;"><img src="data:image/png;base64,{b64}" style="width:100%; height:auto; border-radius:6px;" /></div>'

        f'</div>'

    )





def _render_sku_pareto_html(r):

    cost_items = []

    net_c = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)

    if net_c > 0:

        cost_items.append(("Giá vốn", net_c))



    comp_names = {

        "commission": "Hoa hồng sàn",

        "commission_fee": "Hoa hồng sàn",

        "service_fee": "Phí dịch vụ",

        "shipping_seller": "Phí vận chuyển",

        "seller_shipping": "Phí vận chuyển",

        "carrier_shipping": "Phí giao hàng",

        "seller_voucher": "Voucher shop",

        "discount": "Chiết khấu",

        "ads": "Quảng cáo",

        "affiliate": "Affiliate",

        "affiliate_fee": "Affiliate",

        "payment_fee": "Phí thanh toán",

        "adjustment": "Điều chỉnh",

    }

    if getattr(r, "event_costs", None):

        for k_c, v_c in r.event_costs.items():

            val = abs(float(v_c or 0))

            if val > 0:

                cost_items.append((comp_names.get(str(k_c), str(k_c).replace("_", " ").capitalize()), val))



    if len(cost_items) < 2:

        return ""



    cost_items.sort(key=lambda x: x[1], reverse=True)

    labels_x = [x[0] for x in cost_items]

    vals = np.array([x[1] for x in cost_items], dtype=float)

    tot_cost = float(vals.sum())

    if tot_cost <= 0:

        return ""



    cum_pct = np.cumsum(vals) / tot_cost * 100.0

    x_idx = np.arange(len(labels_x))



    vital_mask = []

    reached_80 = False

    vital_summary_parts = []

    for lbl, v, cp in zip(labels_x, vals, cum_pct):

        is_v = not reached_80

        vital_mask.append(is_v)

        if is_v:

            vital_summary_parts.append(f"{lbl} ({v / tot_cost * 100:.1f}%)")

        if cp >= 80.0:

            reached_80 = True



    bar_colors = ["#2F6FA5" if m else "#94a3b8" for m in vital_mask]



    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]

    fig, ax1 = plt.subplots(figsize=(6.4, 3.2), dpi=160)

    fig.patch.set_facecolor("#ffffff")

    ax1.set_facecolor("#ffffff")



    bars = ax1.bar(x_idx, vals, width=0.46, color=bar_colors, zorder=2)

    ax1.set_ylim(0, max(vals) * 1.26)

    ax1.set_xticks(x_idx)

    ax1.set_xticklabels(labels_x, fontsize=9, color="#1e293b")

    ax1.set_ylabel("Chi phí (VND)", fontsize=8.5, color="#475569")

    ax1.tick_params(axis="y", labelsize=8, colors="#475569")

    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{int(y):,}".replace(",", ".")))

    ax1.grid(axis="y", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)

    ax1.spines["top"].set_visible(False)



    for rect, v in zip(bars, vals):

        h = rect.get_height()

        ax1.text(

            rect.get_x() + rect.get_width() / 2.0,

            h + max(vals) * 0.025,

            f"{v:,.0f}".replace(",", "."),

            ha="center",

            va="bottom",

            fontsize=8,

            fontweight="bold",

            color="#0f172a",

            zorder=4,

        )



    ax2 = ax1.twinx()

    ax2.set_ylim(0, 114)

    ax2.set_ylabel("Tích lũy (%)", fontsize=8.5, color="#C43D4B")

    ax2.tick_params(axis="y", labelsize=8, colors="#C43D4B")

    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{int(y)}%"))

    ax2.spines["top"].set_visible(False)



    ax2.axhline(80, color="#d97706", linestyle="--", linewidth=1.1, zorder=3)

    ax2.text(

        len(x_idx) - 0.52,

        82.2,

        "Mốc 80%",

        ha="right",

        va="bottom",

        fontsize=7.5,

        fontweight="bold",

        color="#b45309",

        bbox=dict(boxstyle="round,pad=0.16", facecolor="#fffbeb", edgecolor="#fde68a", lw=0.8),

        zorder=5,

    )



    ax2.plot(x_idx, cum_pct, color="#C43D4B", marker="o", markersize=5, linewidth=1.9, zorder=6)

    for xi, cp in zip(x_idx, cum_pct):

        offset_y = 4.2 if cp < 104 else -8.0

        ax2.text(

            xi,

            cp + offset_y,

            f"{cp:.1f}%",

            ha="center",

            va="bottom",

            fontsize=8,

            fontweight="bold",

            color="#b83a48",

            bbox=dict(boxstyle="round,pad=0.15", facecolor="#ffffff", edgecolor="#fecaca", lw=0.7),

            zorder=7,

        )



    fig.tight_layout()

    buf = io.BytesIO()

    fig.savefig(buf, format="png", dpi=160, bbox_inches="tight", facecolor="#ffffff")

    plt.close(fig)

    b64 = base64.b64encode(buf.getvalue()).decode("ascii")



    vital_text = " + ".join(vital_summary_parts) if vital_summary_parts else labels_x[0]

    return (

        f'<div class="miq-chart-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:14px 16px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">'

        f'<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px; margin-bottom:4px;">'

        f'<span style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em;">Biểu Đồ Pareto Chi Phí (80/20)</span>'

        f'<span style="font-size:11px; color:#123B68; font-weight:600;">Trọng yếu: {vital_text}</span>'

        f'</div>'

        f'<div style="text-align:center; margin-top:6px;"><img src="data:image/png;base64,{b64}" style="width:100%; height:auto; border-radius:6px;" /></div>'

        f'</div>'

    )





def _render_threshold_gauges_html(fs, r):

    """Gom toàn bộ thanh so sánh Thực tế vs. Ngưỡng và Tỷ trọng vượt hòa vốn vào 1 khối biểu đồ gọn."""

    rev = float(r.revenue or 0)

    cogs = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)

    prof = float(r.scoped_profit or 0)

    blocks = []



    for f in fs:

        rid = getattr(f, "rule_id", "")

        issue = getattr(f, "issue", "")

        ev_str = str(getattr(f, "evidence", "")) + " " + str(getattr(f, "interpretation", ""))

        nums = re.findall(r"(\d+[.,]\d+)%", ev_str)



        if (rid == "R01" or "thua lỗ" in issue.lower()) and rev > 0:

            fee_tot = max(0.0, rev - cogs - prof)

            pct_cg = cogs / rev * 100

            pct_fe = fee_tot / rev * 100

            tot_pct = pct_cg + pct_fe

            scale = max(tot_pct, 100.0)

            w_cg = pct_cg / scale * 100

            w_fe = pct_fe / scale * 100

            w_100 = 100.0 / scale * 100

            blocks.append(

                f'<div style="margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid #f1f5f9;">'

                f'<div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:5px;">'

                f'<span style="font-weight:600; color:#0f172a;">[R01] Tổng chi phí / Doanh thu (Mốc hòa vốn 100%)</span>'

                f'<strong style="color:#C43D4B;">{tot_pct:.1f}%</strong></div>'

                f'<div style="position:relative; height:11px; background:#e2e8f0; border-radius:6px; overflow:hidden; margin-bottom:5px;">'

                f'<div style="display:flex; height:100%; width:100%;">'

                f'<div style="width:{w_cg:.1f}%; background:#123B68;"></div>'

                f'<div style="width:{w_fe:.1f}%; background:#C43D4B;"></div>'

                f'</div>'

                f'<div style="position:absolute; top:0; bottom:0; left:{w_100:.1f}%; width:2px; background:#0f172a;"></div>'

                f'</div>'

                f'<div style="display:flex; justify-content:space-between; font-size:11px; color:#64748b;">'

                f'<span>Giá vốn: <b>{pct_cg:.1f}%</b></span>'

                f'<span>Tổng phí &amp; VC: <b style="color:#C43D4B;">{pct_fe:.1f}%</b></span>'

                f'</div></div>'

            )

        elif ("Kênh" in issue or rid in ("R05", "R06")) and len(nums) >= 2:

            v1 = float(nums[0].replace(",", "."))

            v2 = float(nums[1].replace(",", "."))

            mx = max(v1, v2, 1.0)

            blocks.append(

                f'<div style="margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid #f1f5f9;">'

                f'<div style="font-size:12px; font-weight:600; color:#0f172a; margin-bottom:5px;">[{rid}] Đối chiếu biên lợi nhuận đa kênh</div>'

                f'<div style="display:flex; align-items:center; gap:8px; font-size:11.5px; margin-bottom:4px;">'

                f'<span style="width:92px; color:#475569;">Kênh chuẩn</span>'

                f'<div style="flex:1; background:#e2e8f0; height:7px; border-radius:4px;"><div style="width:{int(v1/mx*100)}%; background:#2E8B57; height:100%; border-radius:4px;"></div></div>'

                f'<strong style="width:44px; text-align:right; color:#2E8B57;">{v1:.1f}%</strong></div>'

                f'<div style="display:flex; align-items:center; gap:8px; font-size:11.5px;">'

                f'<span style="width:92px; color:#475569;">Kênh đang xem</span>'

                f'<div style="flex:1; background:#e2e8f0; height:7px; border-radius:4px;"><div style="width:{int(v2/mx*100)}%; background:#D69E2E; height:100%; border-radius:4px;"></div></div>'

                f'<strong style="width:44px; text-align:right; color:#D69E2E;">{v2:.1f}%</strong></div>'

                f'</div>'

            )

        elif len(nums) >= 2:

            actual_v = float(nums[0].replace(",", "."))

            thresh_v = float(nums[1].replace(",", "."))

            mx = max(actual_v, thresh_v, 1.0)

            short_lbl = issue.split("(")[0].strip()

            blocks.append(

                f'<div style="margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid #f1f5f9;">'

                f'<div style="font-size:12px; font-weight:600; color:#0f172a; margin-bottom:5px;">[{rid}] {short_lbl}</div>'

                f'<div style="display:flex; align-items:center; gap:8px; font-size:11.5px; margin-bottom:4px;">'

                f'<span style="width:92px; color:#475569;">Thực tế</span>'

                f'<div style="flex:1; background:#e2e8f0; height:7px; border-radius:4px;"><div style="width:{int(actual_v/mx*100)}%; background:#C43D4B; height:100%; border-radius:4px;"></div></div>'

                f'<strong style="width:44px; text-align:right; color:#C43D4B;">{actual_v:.1f}%</strong></div>'

                f'<div style="display:flex; align-items:center; gap:8px; font-size:11.5px;">'

                f'<span style="width:92px; color:#475569;">Ngưỡng Shop</span>'

                f'<div style="flex:1; background:#e2e8f0; height:7px; border-radius:4px;"><div style="width:{int(thresh_v/mx*100)}%; background:#64748b; height:100%; border-radius:4px;"></div></div>'

                f'<strong style="width:44px; text-align:right; color:#475569;">{thresh_v:.1f}%</strong></div>'

                f'</div>'

            )



    if not blocks:

        return ""



    return (

        f'<div class="miq-chart-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:14px 16px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">'

        f'<div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:10px;">Chỉ Số Thực Tế So Với Ngưỡng Cảnh Báo</div>'

        f'{"".join(blocks)}'

        f'</div>'

    )





def _render_sku_cross_channel_section(a, r):

    """Mục 3: Đối chiếu đa sàn cho từng SKU theo Comparison Gate CMP-01..04 & LOCK-02/12/13/15."""

    cat, end = a.catalog, a.period.end

    iid, _ = cat.resolve(*r.key, end)

    cur_plat = str(r.key[0]).upper()

    cur_plat_lbl = "Shopee" if cur_plat == "SHOPEE" else ("TikTok Shop" if cur_plat == "TIKTOK" else r.key[0])



    # Cổng CMP-01: Chưa liên kết mã nội bộ (Crosswalk) — Editorial Split Banner

    if not iid:

        st.markdown(

            c.h(

                f"""

                <div style="background:linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%); border:1px solid #cbd5e1; border-radius:14px; padding:16px 20px; box-shadow:0 4px 14px rgba(15,23,42,0.04); display:flex; align-items:flex-start; gap:16px;">

                    <div style="width:42px; height:42px; min-width:42px; border-radius:11px; background:#263238; color:#ffffff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:13px; letter-spacing:0.03em;">

                        LINK

                    </div>

                    <div style="flex:1;">

                        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:5px;">

                            <span style="font-size:14.5px; font-weight:700; color:#0f172a;">Chưa thể đối chiếu đa sàn do thiếu liên kết mã nội bộ</span>

                            <span style="background:#ffffff; color:#334155; border:1px solid #cbd5e1; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:0.04em;">CMP-01 · CROSSWALK</span>

                        </div>

                        <div style="font-size:13px; color:#475569; line-height:1.55;">

                            Mã SKU <b style="color:#0f172a;">{r.key[2]}</b> trên <b style="color:#0f172a;">{cur_plat_lbl}</b> chưa được gán <b>Mã nội bộ</b> trong Danh mục sản phẩm.

                            Hệ thống không tự ghép theo tên để tránh nhầm biến thể; hãy liên kết cùng mã nội bộ cho các sàn tương ứng để mở khóa biểu đồ đối chiếu.

                        </div>

                    </div>

                </div>

                """

            ),

            unsafe_allow_html=True,

        )

        if st.button("Liên kết mã nội bộ trong Danh mục & Giá vốn →", key="btn_cmp01_cost"):

            st.session_state["cost_focus_filter"] = "MISSING"

            st.switch_page("views/cost.py")

        return



    # Tìm tất cả bản ghi có cùng Mã nội bộ (iid) trong kỳ phân tích

    same_iid_results = []

    for res in a.results:

        res_iid, _ = cat.resolve(*res.key, end)

        if res_iid == iid:

            same_iid_results.append(res)



    by_plat = {}

    for res in same_iid_results:

        p_code = str(res.key[0]).upper()

        by_plat.setdefault(p_code, []).append(res)



    other_plats = [p for p in by_plat if p != cur_plat]



    # Cổng CMP-02: Chỉ phát sinh dữ liệu trên 1 sàn — Single-Channel Editorial Banner

    if not other_plats:

        st.markdown(

            c.h(

                f"""

                <div style="background:linear-gradient(135deg, #f0f9ff 0%, #f8fafc 100%); border:1px solid #bae6fd; border-radius:14px; padding:16px 20px; box-shadow:0 4px 14px rgba(2,132,199,0.05); display:flex; align-items:flex-start; gap:16px;">

                    <div style="width:42px; height:42px; min-width:42px; border-radius:11px; background:#0369a1; color:#ffffff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:13px;">

                        1-CH

                    </div>

                    <div style="flex:1;">

                        <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:5px;">

                            <span style="font-size:14.5px; font-weight:700; color:#0c4a6e;">Sản phẩm hiện chỉ phát sinh dữ liệu trên {cur_plat_lbl}</span>

                            <span style="background:#ffffff; color:#0369a1; border:1px solid #7dd3fc; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:0.04em;">CMP-02 · ĐƠN KÊNH</span>

                        </div>

                        <div style="font-size:13px; color:#334155; line-height:1.55;">

                            Mã nội bộ <b style="color:#0f172a;">{iid}</b> chưa ghi nhận đơn hàng hoặc chưa nạp tệp báo cáo của sàn đối ứng trong kỳ

                            <b>{a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</b>.

                        </div>

                    </div>

                </div>

                """

            ),

            unsafe_allow_html=True,

        )

        return



    # Chọn bản ghi đại diện trên sàn đối ứng

    other_plat = "TIKTOK" if ("TIKTOK" in other_plats and cur_plat == "SHOPEE") else ("SHOPEE" if "SHOPEE" in other_plats else other_plats[0])

    other_candidates = sorted(

        by_plat[other_plat],

        key=lambda x: (1 if x.eligible else 0, float(x.revenue or 0)),

        reverse=True,

    )

    r_other = other_candidates[0]

    other_plat_lbl = "TikTok Shop" if other_plat == "TIKTOK" else ("Shopee" if other_plat == "SHOPEE" else r_other.key[0])



    # Cổng CMP-03 & LOCK-02 / LOCK-12: Chặn so sánh thiếu căn cứ — Structured Gate Card

    if (not r.eligible) or (not r_other.eligible):

        def _status_pill(res_obj, p_lbl):

            if res_obj.eligible:

                return (

                    f"<div style='background:#ffffff; border:1px solid #bbf7d0; border-radius:10px; padding:9px 12px; display:flex; align-items:center; justify-content:space-between; gap:10px;'>"

                    f"<span style='font-size:12.8px; color:#0f172a;'><b>{p_lbl}</b> · <code>{res_obj.key[2]}</code></span>"

                    f"<span style='background:#dcfce7; color:#166534; font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px;'>Đủ căn cứ</span></div>"

                )

            st_val = getattr(res_obj.status, "value", str(res_obj.status))

            if "INCOMPLETE" in st_val.upper():

                msg = "Thiếu đơn giá vốn hoặc phạm vi chi phí"

            elif "NO_SALES" in st_val.upper():

                msg = "Không có đơn bán hoàn tất trong kỳ"

            else:

                msg = f"Bị chặn phạm vi ({st_val})"

            return (

                f"<div style='background:#ffffff; border:1px solid #fecaca; border-radius:10px; padding:9px 12px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;'>"

                f"<span style='font-size:12.8px; color:#0f172a;'><b>{p_lbl}</b> · <code>{res_obj.key[2]}</code></span>"

                f"<span style='background:#fee2e2; color:#991b1b; font-size:11px; font-weight:700; padding:2px 9px; border-radius:999px;'>{msg}</span></div>"

            )



        st.markdown(

            c.h(

                f"""

                <div style="background:linear-gradient(180deg, #fff5f5 0%, #ffffff 100%); border:1px solid #fecaca; border-top:3px solid #C43D4B; border-radius:14px; padding:16px 20px; box-shadow:0 4px 16px rgba(196,61,75,0.06);">

                    <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:6px;">

                        <span style="font-size:14.5px; font-weight:700; color:#881337;">Chưa thể dựng biểu đồ đối chiếu Shopee &amp; TikTok Shop cho mã {iid}</span>

                        <span style="background:#ffe4e6; color:#9f1239; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:0.04em;">CMP-03 · LOCK-02</span>

                    </div>

                    <div style="font-size:12.8px; color:#475569; margin-bottom:12px; line-height:1.5;">

                        Hệ thống không tự mặc định chi phí thiếu bằng 0. Cả hai sàn phải đủ điều kiện định giá trước khi vẽ biểu đồ so sánh:

                    </div>

                    <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px;">

                        {_status_pill(r, cur_plat_lbl)}

                        {_status_pill(r_other, other_plat_lbl)}

                    </div>

                </div>

                """

            ),

            unsafe_allow_html=True,

        )

        return



    # Cổng CMP-04: Kiểm tra cùng đơn vị tiền tệ

    if str(r.currency or "VND") != str(r_other.currency or "VND"):

        st.markdown(

            c.h(

                f"""

                <div style="background:#fffbeb; border:1px solid #fde68a; border-top:3px solid #D69E2E; border-radius:14px; padding:15px 18px;">

                    <div style="display:flex; align-items:center; justify-content:space-between; gap:8px;">

                        <span style="font-size:13.5px; font-weight:700; color:#78350f;">Không thể đối chiếu trực tiếp do khác đơn vị tiền tệ: {cur_plat_lbl} ({r.currency}) vs. {other_plat_lbl} ({r_other.currency}).</span>

                        <span style="background:#fef3c7; color:#92400e; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px;">CMP-04</span>

                    </div>

                </div>

                """

            ),

            unsafe_allow_html=True,

        )

        return



    # Sắp xếp cố định thứ tự trái = Shopee, phải = TikTok Shop

    pair_map = {cur_plat: r, other_plat: r_other}

    if "SHOPEE" in pair_map and "TIKTOK" in pair_map:

        r_sp, r_tt = pair_map["SHOPEE"], pair_map["TIKTOK"]

        lbl_a, lbl_b = "Shopee", "TikTok Shop"

        col_a, col_b = "#ee4d2d", "#1f6b43"

    else:

        r_sp, r_tt = r, r_other

        lbl_a, lbl_b = cur_plat_lbl, other_plat_lbl

        col_a, col_b = "#123B68", "#2F6FA5"



    def _extract_metrics(res_obj):

        rv = float(res_obj.revenue or 0)

        cg = float(((res_obj.cogs or Z) - (res_obj.cogs_reversal or Z)) if res_obj.cogs is not None else 0)

        fe = float(sum(res_obj.event_costs.values(), Z))

        pf = float(res_obj.scoped_profit or 0)

        mg = (pf / rv * 100.0) if rv > 0 else 0.0

        cg_p = (cg / rv * 100.0) if rv > 0 else 0.0

        fe_p = (fe / rv * 100.0) if rv > 0 else 0.0

        return rv, cg, fe, pf, mg, cg_p, fe_p



    sp_rv, sp_cg, sp_fe, sp_pf, sp_mg, sp_cg_p, sp_fe_p = _extract_metrics(r_sp)

    tt_rv, tt_cg, tt_fe, tt_pf, tt_mg, tt_cg_p, tt_fe_p = _extract_metrics(r_tt)



    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]



    # Biểu đồ trái: Quy mô tiền tuyệt đối (VND)

    fig1, ax1 = plt.subplots(figsize=(6.2, 3.0), dpi=160)

    fig1.patch.set_facecolor("#ffffff")

    ax1.set_facecolor("#ffffff")

    cats1 = ["Lợi nhuận\nròng", "Tổng phí\n& vận hành", "Giá vốn\nhàng bán", "Doanh thu\nhợp lệ"]

    vals_a = [sp_pf, sp_fe, sp_cg, sp_rv]

    vals_b = [tt_pf, tt_fe, tt_cg, tt_rv]

    y1 = np.arange(len(cats1))

    h1 = 0.34

    ax1.barh(y1 + h1 / 2, vals_a, height=h1, color=col_a, label=f"{lbl_a} ({r_sp.key[2]})", zorder=3)

    ax1.barh(y1 - h1 / 2, vals_b, height=h1, color=col_b, label=f"{lbl_b} ({r_tt.key[2]})", zorder=3)



    all_v1 = vals_a + vals_b

    mx1 = max(max(all_v1), 1.0)

    mn1 = min(min(all_v1), 0.0)

    spn1 = max(mx1 - mn1, 1.0)

    ax1.set_xlim(mn1 - spn1 * 0.14, mx1 + spn1 * 0.28)

    for yi, (va, vb) in enumerate(zip(vals_a, vals_b)):

        ax1.text(va + (spn1 * 0.015 if va >= 0 else -spn1 * 0.015), yi + h1 / 2, f"{va:,.0f}đ".replace(",", "."), va="center", ha="left" if va >= 0 else "right", fontsize=7.6, fontweight="bold", color=col_a, zorder=4)

        ax1.text(vb + (spn1 * 0.015 if vb >= 0 else -spn1 * 0.015), yi - h1 / 2, f"{vb:,.0f}đ".replace(",", "."), va="center", ha="left" if vb >= 0 else "right", fontsize=7.6, fontweight="bold", color=col_b, zorder=4)

    ax1.axvline(0, color="#64748b", linewidth=0.9, zorder=2)

    ax1.set_yticks(y1)

    ax1.set_yticklabels(cats1, fontsize=8.5, fontweight="bold", color="#0f172a")

    ax1.tick_params(axis="x", labelsize=7.5, colors="#475569")

    ax1.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x/1_000_000):,}tr" if abs(x) >= 1_000_000 else (f"{int(x/1_000):,}k" if abs(x) >= 1_000 else f"{int(x)}")))

    ax1.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)

    ax1.spines["top"].set_visible(False)

    ax1.spines["right"].set_visible(False)

    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=2, frameon=False, fontsize=8)

    fig1.subplots_adjust(left=0.20, right=0.96, top=0.82, bottom=0.15)

    buf1 = io.BytesIO()

    fig1.savefig(buf1, format="png", dpi=160, facecolor="#ffffff")

    plt.close(fig1)

    b64_left = base64.b64encode(buf1.getvalue()).decode("ascii")



    # Biểu đồ phải: Cơ cấu tỷ trọng trên Doanh thu (%)

    fig2, ax2 = plt.subplots(figsize=(6.2, 3.0), dpi=160)

    fig2.patch.set_facecolor("#ffffff")

    ax2.set_facecolor("#ffffff")

    cats2 = [lbl_b, lbl_a]

    y2 = np.arange(len(cats2))

    cg_arr = np.array([tt_cg_p, sp_cg_p])

    fe_arr = np.array([tt_fe_p, sp_fe_p])

    mg_arr = np.array([tt_mg, sp_mg])

    mg_pos = np.maximum(mg_arr, 0.0)

    mg_neg = np.minimum(mg_arr, 0.0)



    ax2.barh(y2, cg_arr, height=0.42, color="#123B68", label="Giá vốn (%)", zorder=3)

    ax2.barh(y2, fe_arr, left=cg_arr, height=0.42, color="#D69E2E", label="Phí & VC (%)", zorder=3)

    ax2.barh(y2, mg_pos, left=cg_arr + fe_arr, height=0.42, color="#2E8B57", label="Biên lãi (%)", zorder=3)

    if np.any(mg_neg < 0):

        ax2.barh(y2, mg_neg, left=0.0, height=0.42, color="#C43D4B", label="Biên lỗ (%)", zorder=3)



    for idx_y in range(len(cats2)):

        if cg_arr[idx_y] >= 9:

            ax2.text(cg_arr[idx_y] / 2, y2[idx_y], f"{cg_arr[idx_y]:.1f}%", va="center", ha="center", color="#fff", fontsize=8, fontweight="bold", zorder=4)

        if fe_arr[idx_y] >= 9:

            ax2.text(cg_arr[idx_y] + fe_arr[idx_y] / 2, y2[idx_y], f"{fe_arr[idx_y]:.1f}%", va="center", ha="center", color="#fff", fontsize=8, fontweight="bold", zorder=4)

        end_x = cg_arr[idx_y] + fe_arr[idx_y] + mg_pos[idx_y]

        tc = "#1f6b43" if mg_arr[idx_y] >= 0 else "#b83a48"

        ax2.text(end_x + 1.8, y2[idx_y], f"Biên: {mg_arr[idx_y]:+.1f}%", va="center", ha="left", color=tc, fontsize=8.2, fontweight="bold", zorder=4)



    mx2 = max(float(np.max(cg_arr + fe_arr + mg_pos)) * 1.28, 118.0)

    mn2 = min(float(np.min(mg_neg)) * 1.2, 0.0)

    ax2.set_xlim(mn2, mx2)

    ax2.axvline(100, color="#94a3b8", linestyle="--", linewidth=0.9, zorder=2)

    ax2.set_yticks(y2)

    ax2.set_yticklabels(cats2, fontsize=9, fontweight="bold", color="#0f172a")

    ax2.tick_params(axis="x", labelsize=7.5, colors="#475569")

    ax2.grid(axis="x", linestyle=":", linewidth=0.7, color="#e2e8f0", zorder=1)

    ax2.spines["top"].set_visible(False)

    ax2.spines["right"].set_visible(False)

    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, 1.18), ncol=3, frameon=False, fontsize=7.8)

    fig2.subplots_adjust(left=0.20, right=0.96, top=0.82, bottom=0.15)

    buf2 = io.BytesIO()

    fig2.savefig(buf2, format="png", dpi=160, facecolor="#ffffff")

    plt.close(fig2)

    b64_right = base64.b64encode(buf2.getvalue()).decode("ascii")



    margin_diff = sp_mg - tt_mg

    profit_diff = sp_pf - tt_pf

    lead_lbl = lbl_a if margin_diff > 0.05 else (lbl_b if margin_diff < -0.05 else "Tương đương nhau")



    st.markdown(

        c.h(

            f"""

            <div style="background:linear-gradient(90deg, #f8fafc 0%, #f1f5f9 100%); border:1px solid #e2e8f0; border-radius:12px; padding:11px 16px; margin-bottom:14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; font-size:12.8px;">

                <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">

                    <span style="background:#263238; color:#fff; font-size:11px; font-weight:700; padding:2px 9px; border-radius:6px;">{iid}</span>

                    <span style="color:#334155;">{lbl_a}: <b>{r_sp.order_count} đơn ({int(r_sp.quantity)} sp)</b> · {lbl_b}: <b>{r_tt.order_count} đơn ({int(r_tt.quantity)} sp)</b></span>

                </div>

                <div style="background:#ffffff; border:1px solid #cbd5e1; border-radius:999px; padding:4px 12px; font-size:12.3px; color:#0f172a;">

                    Kênh biên cao hơn: <b style="color:#2E8B57;">{lead_lbl}</b> · chênh biên <b>{abs(margin_diff):.1f} điểm %</b> · chênh lãi <b>{c.vnd(abs(profit_diff))}</b>

                </div>

            </div>

            <div style="display:grid; grid-template-columns:1fr 1fr; gap:16px; align-items:stretch;">

                <div class="miq-chart-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:13px 15px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">

                    <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">

                        Đối Chiếu Giá Trị Tuyệt Đối Theo Sàn (VND)

                    </div>

                    <img src="data:image/png;base64,{b64_left}" style="width:100%; height:245px; object-fit:contain;" />

                </div>

                <div class="miq-chart-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:13px 15px; display:flex; flex-direction:column; justify-content:space-between; height:100%; box-sizing:border-box;">

                    <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:6px;">

                        Đối Chiếu Cấu Trúc Tỷ Trọng Trên Doanh Thu (%)

                    </div>

                    <img src="data:image/png;base64,{b64_right}" style="width:100%; height:245px; object-fit:contain;" />

                </div>

            </div>

            """

        ),

        unsafe_allow_html=True,

    )



    caveats = []

    min_ord_th = getattr(a.th, "min_orders", None)

    low_obs_plats = []

    if min_ord_th is not None:

        if (r_sp.order_count or 0) < min_ord_th:

            low_obs_plats.append(f"{lbl_a} ({r_sp.order_count} đơn < ngưỡng {min_ord_th} đơn)")

        if (r_tt.order_count or 0) < min_ord_th:

            low_obs_plats.append(f"{lbl_b} ({r_tt.order_count} đơn < ngưỡng {min_ord_th} đơn)")

    elif (r_sp.order_count or 0) < 3 or (r_tt.order_count or 0) < 3:

        if (r_sp.order_count or 0) < 3:

            low_obs_plats.append(f"{lbl_a} chỉ có {r_sp.order_count} đơn")

        if (r_tt.order_count or 0) < 3:

            low_obs_plats.append(f"{lbl_b} chỉ có {r_tt.order_count} đơn")



    if low_obs_plats:

        caveats.append(("CMP-04 · R07", f"Sản lượng mẫu còn mỏng tại <b>{', '.join(low_obs_plats)}</b> — tỷ trọng chi phí và biên % có thể biến động mạnh khi phát sinh thêm đơn."))



    sp_fee_keys = {k for k, v in (r_sp.event_costs or {}).items() if float(v or 0) != 0}

    tt_fee_keys = {k for k, v in (r_tt.event_costs or {}).items() if float(v or 0) != 0}

    if sp_fee_keys != tt_fee_keys:

        only_sp = sorted(sp_fee_keys - tt_fee_keys)

        only_tt = sorted(tt_fee_keys - sp_fee_keys)

        diff_parts = []

        if only_sp:

            diff_parts.append(f"{lbl_a} có ghi nhận <code>{', '.join(only_sp)}</code> trong khi {lbl_b} không có")

        if only_tt:

            diff_parts.append(f"{lbl_b} có ghi nhận <code>{', '.join(only_tt)}</code> trong khi {lbl_a} không có")

        caveats.append(("LOCK-13 · PHẠM VI PHÍ", f"Cấu trúc loại phí khác nhau giữa 2 sàn: {'; '.join(diff_parts)}."))



    if len(by_plat[cur_plat]) > 1 or len(by_plat[other_plat]) > 1:

        caveats.append(("CMP-04 · ĐA BIẾN THỂ", f"Mã <b>{iid}</b> có nhiều hơn 1 SKU trên cùng một sàn; biểu đồ đang đối chiếu cặp SKU đại diện có doanh thu lớn nhất của mỗi sàn."))



    ch_gap_th = getattr(a.th, "channel_gap", None)

    if ch_gap_th is not None and abs(margin_diff) > float(ch_gap_th * 100):
        cur_is_higher = (r.key == r_sp.key and margin_diff > 0) or (r.key == r_tt.key and margin_diff < 0)
        other_sku_code = r_other.key[2]
        if cur_is_higher:
            caveats.append((
                "ĐỐI CHIẾU ĐA SÀN · BIÊN CAO HƠN",
                f"Biên của <b>{cur_plat_lbl}</b> đang cao hơn <b>{other_plat_lbl}</b> (<code>{other_sku_code}</code>) <b>{abs(margin_diff):.1f} điểm %</b> (vượt ngưỡng lệch {float(ch_gap_th * 100):.0f} điểm %). Trên riêng {cur_plat_lbl} sản phẩm vẫn đạt chuẩn; cảnh báo <b>R06</b> được kích hoạt ở mã đối ứng <code>{other_sku_code}</code>."
            ))
        else:
            caveats.append((
                "RULE R06 · LỆCH BIÊN",
                f"Biên của <b>{cur_plat_lbl}</b> đang thấp hơn <b>{other_plat_lbl}</b> (<code>{other_sku_code}</code>) <b>{abs(margin_diff):.1f} điểm %</b>, vượt ngưỡng cảnh báo <b>{float(ch_gap_th * 100):.0f} điểm %</b> của shop."
            ))



    if caveats:

        rows_cv = "".join(

            f"<div style='background:#ffffff; border:1px solid #fde68a; border-radius:9px; padding:8px 12px; display:flex; align-items:flex-start; gap:10px;'>"

            f"<span style='background:#fef3c7; color:#92400e; font-size:10px; font-weight:700; padding:2px 8px; border-radius:6px; white-space:nowrap; margin-top:1px;'>{tag}</span>"

            f"<span style='font-size:12.5px; color:#451a03; line-height:1.45;'>{body}</span></div>"

            for tag, body in caveats

        )

        st.markdown(

            c.h(

                f"""

                <div style="background:linear-gradient(180deg, #fffdf5 0%, #fffbeb 100%); border:1px solid #fde68a; border-top:3px solid #D69E2E; border-radius:14px; padding:14px 18px; margin-top:14px; box-shadow:0 4px 14px rgba(214,158,46,0.06);">

                    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px;">

                        <span style="font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#92400e;">

                            Lưu Ý Chất Lượng &amp; Giới Hạn Khi Đối Chiếu Đa Sàn

                        </span>

                        <span style="font-size:11px; color:#b45309; font-weight:600;">{len(caveats)} điểm cần lưu ý</span>

                    </div>

                    <div style="display:flex; flex-direction:column; gap:7px;">

                        {rows_cv}

                    </div>

                </div>

                """

            ),

            unsafe_allow_html=True,

        )





    return caveats


a = require_analysis()



if not a.results:

    st.info("Chưa có dữ liệu SKU để hiển thị.")

    st.stop()



all_keys = [r.key for r in a.results]



# Uu tien 1: Query param ?sku=... (khi bam link tu bang)

_q_sku = st.query_params.get("sku", "")

if isinstance(_q_sku, list):

    _q_sku = _q_sku[0] if _q_sku else ""

if _q_sku:

    st.session_state["sku"] = _q_sku

    st.session_state.pop("selected_sku_key", None)



# Uu tien 2: Tuple key duoc truyen qua session_state["selected_sku_key"] (khi bam nut chuyen trang)

_sel_tuple = st.session_state.pop("selected_sku_key", None)

if _sel_tuple is not None:

    st.session_state["sku"] = key_str(_sel_tuple) if isinstance(_sel_tuple, tuple) else str(_sel_tuple)



cur_str = st.session_state.get("sku")

cur_key = next(

    (

        k

        for k in all_keys

        if k == _sel_tuple

        or key_str(k) == cur_str

        or (isinstance(k, tuple) and "|".join(str(x) for x in k) == cur_str)

        or (isinstance(k, tuple) and len(k) >= 3 and str(k[2]) == str(cur_str))

    ),

    all_keys[0],

)



def _on_pick_sku():

    _new_k = st.session_state.get("detail_sku_picker")

    if _new_k is not None:

        st.session_state["sku"] = key_str(_new_k)

        st.query_params["sku"] = key_str(_new_k)



picked = st.selectbox(

    "Chọn sản phẩm (SKU) cần xem phân tích chi tiết:",

    all_keys,

    index=all_keys.index(cur_key),

    key="detail_sku_picker",

    on_change=_on_pick_sku,

    format_func=lambda k: f"{k[2]} · {a.name(k)} ({k[0].title()} · {k[1]})",

)

st.session_state["sku"] = key_str(picked)

r = a.get(picked)

fs = a.findings(r.key)

_plan = a.plan(r.key) if hasattr(a, "plan") else None



st.markdown(
f"""<div style="border-bottom:1px solid #eaedf1; padding-bottom:0.9rem; margin:0.65rem 0 1.15rem 0;">
<div class="miq-eyebrow" style="color:#1f6b43;">{r.key[0]} · {r.key[1]} · MÃ SKU: {r.key[2]}</div>
<h1 style="font-size:26px; font-weight:700; color:#0f172a; margin:0.2rem 0;">{a.name(r.key)}</h1>
<div style="font-size:13px; color:#64748b;">Kỳ phân tích: {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y} · {r.order_count} đơn hàng · {int(r.quantity)} sản phẩm bán ra</div>
</div>""",
unsafe_allow_html=True,
)



rev = r.revenue or Z

net_cogs = ((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else None

gross_after_cogs = (rev - net_cogs) if net_cogs is not None else None

fee_tot = sum(r.event_costs.values(), Z)



# 1. Dải KPI tổng quan (CSS Grid: thẻ cao nhất hàng tự làm chiều cao chuẩn cho cả 4 thẻ)

cogs_share = f"{float(net_cogs / rev)*100:.1f}% doanh thu" if (net_cogs is not None and rev > 0) else "Chưa có giá vốn"

fee_share = f"{float(fee_tot / rev)*100:.1f}% doanh thu" if rev > 0 else "—"

prof_txt = c.vnd(r.scoped_profit) if r.eligible else "Chưa đủ dữ liệu"

prof_col = ("#1f6b43" if r.scoped_profit >= 0 else "#b83a48") if r.eligible else "#64748b"

marg_txt = f"Biên lợi nhuận: {c.pct(r.margin)}" if r.margin is not None else "Chưa xác định biên"



detail_kpi_grid = (

    '<div style="display:grid; grid-template-columns:repeat(4, minmax(0, 1fr)); gap:16px; align-items:stretch;">'

    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'

    '<div><div class="miq-eyebrow">1. Doanh Thu Hợp Lệ</div>'

    f'<div class="miq-kpi-val" style="font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap;">{c.vnd(rev)}</div></div>'

    f'<div class="miq-sub" style="margin-top:8px;">Đơn giá thực thu: {c.vnd(rev / max(r.quantity, D(1)))}/sp</div>'

    '</div>'

    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'

    '<div><div class="miq-eyebrow">Giá Vốn (Current Cost)</div>'

    f'<div class="miq-kpi-val" style="font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap;">{c.vnd(net_cogs) if net_cogs is not None else "Chưa nhập"}</div></div>'

    f'<div class="miq-sub" style="margin-top:8px;">{cogs_share}</div>'

    '</div>'

    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'

    '<div><div class="miq-eyebrow">Tổng Phí &amp; Vận Hành</div>'

    f'<div class="miq-kpi-val" style="font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap;">{c.vnd(fee_tot)}</div></div>'

    f'<div class="miq-sub" style="margin-top:8px;">{fee_share}</div>'

    '</div>'

    '<div class="miq-card" style="display:flex; flex-direction:column; justify-content:space-between; height:100%; margin:0; box-sizing:border-box;">'

    '<div><div class="miq-eyebrow">Lợi Nhuận Ròng Trong Phạm Vi</div>'

    f'<div class="miq-kpi-val" style="color:{prof_col}; font-size:clamp(19px, 1.65vw, 23px); white-space:nowrap;">{prof_txt}</div></div>'

    f'<div class="miq-sub" style="margin-top:8px;">{marg_txt}</div>'

    '</div>'

    '</div>'

)

st.markdown(c.h(detail_kpi_grid), unsafe_allow_html=True)



# 2. CỤM BIỂU ĐỒ PHÂN TÍCH TRỰC QUAN (GOM CHUNG 1 CHỖ)

st.markdown('<div class="miq-card">', unsafe_allow_html=True)

st.markdown("#### 2. Biểu Đồ Phân Tích Cấu Trúc Lợi Nhuận & Điểm Nghẽn")

st.caption("Trực quan hóa dòng chảy lợi nhuận, cơ cấu chi phí Pareto 80/20 và các chỉ số vượt ngưỡng.")



_s2_left, _s2_right = st.columns([1.22, 1.0], gap="large")

with _s2_left:

    st.markdown(c.h(_render_sku_waterfall_html(r)), unsafe_allow_html=True)

with _s2_right:

    comp_labels = {

        "commission": "Phí hoa hồng sàn",

        "service_fee": "Phí dịch vụ sàn",

        "shipping_seller": "Phí vận chuyển shop chịu",

        "carrier_shipping": "Phí giao hàng",

        "seller_voucher": "Voucher shop tài trợ",

        "discount": "Chiết khấu shop tài trợ",

        "ads": "Chi phí quảng cáo",

        "affiliate": "Tiếp thị liên kết (Affiliate)",

        "adjustment": "Điều chỉnh / Hoàn phí",

    }



    rows_bd = [{"Thành phần": "Doanh thu hợp lệ", "Số tiền": f"+{c.vnd(rev)}", "Tỷ trọng": "100,0%"}]

    if net_cogs is not None:

        rows_bd.append(

            {

                "Thành phần": "Giá vốn hàng bán",

                "Số tiền": f"-{c.vnd(net_cogs)}",

                "Tỷ trọng": f"{float(net_cogs/rev)*100:.1f}%".replace(".", ",") if rev > 0 else "—",

            }

        )

        rows_bd.append(

            {

                "Thành phần": "Đóng góp sau giá vốn",

                "Số tiền": c.vnd(gross_after_cogs),

                "Tỷ trọng": f"{float(gross_after_cogs/rev)*100:.1f}%".replace(".", ",") if rev > 0 else "—",

            }

        )

    for k_comp, v_comp in sorted(r.event_costs.items(), key=lambda x: x[1], reverse=True):

        if v_comp != 0:

            sign = "-" if v_comp > 0 else "+"

            rows_bd.append(

                {

                    "Thành phần": comp_labels.get(k_comp, k_comp.replace("_", " ").capitalize()),

                    "Số tiền": f"{sign}{c.vnd(abs(v_comp))}",

                    "Tỷ trọng": f"{float(abs(v_comp)/rev)*100:.1f}%".replace(".", ",") if rev > 0 else "—",

                }

            )

    if r.eligible:

        rows_bd.append(

            {

                "Thành phần": "Lợi nhuận ròng trong phạm vi",

                "Số tiền": c.vnd(r.scoped_profit),

                "Tỷ trọng": c.pct(r.margin),

            }

        )



    st.dataframe(pd.DataFrame(rows_bd), hide_index=True, use_container_width=True)



# Hàng biểu đồ 2: Pareto chi phí 80/20 + Đối chiếu ngưỡng cảnh báo (chỉ hiện khi có cảnh báo)

if fs:

    pareto_html = _render_sku_pareto_html(r)

    gauges_html = _render_threshold_gauges_html(fs, r)

    if pareto_html and gauges_html:

        ch_l, ch_r = st.columns([1.22, 1.0], gap="large")

        with ch_l:

            st.markdown(c.h(pareto_html), unsafe_allow_html=True)

        with ch_r:

            st.markdown(c.h(gauges_html), unsafe_allow_html=True)

    elif pareto_html:

        st.markdown(c.h(pareto_html), unsafe_allow_html=True)

    elif gauges_html:

        st.markdown(c.h(gauges_html), unsafe_allow_html=True)



st.markdown("</div>", unsafe_allow_html=True)

# 3. ĐỐI CHIẾU HIỆU QUẢ ĐA SÀN CHO SẢN PHẨM NÀY (MỌI SKU ĐỀU HIỂN THỊ)

st.markdown('<div class="miq-card">', unsafe_allow_html=True)

st.markdown("#### 3. Đối Chiếu Hiệu Quả Đa Sàn (Shopee vs. TikTok Shop)")

st.caption("So sánh độc lập hiệu quả kinh doanh của cùng mã sản phẩm nội bộ giữa các sàn trong kỳ phân tích.")

cross_caveats = _render_sku_cross_channel_section(a, r) or []

st.markdown("</div>", unsafe_allow_html=True)

# 4. TÓM TẮT THỰC TRẠNG & KẾ HOẠCH HÀNH ĐỘNG ƯU TIÊN

st.markdown('<div class="miq-card">', unsafe_allow_html=True)

st.markdown("#### 4. Tóm Tắt Thực Trạng & Đề Xuất Hành Động Ưu Tiên")



if not r.eligible:

    st.markdown(

        c.h(

            """

            <div style="background:linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); border:1px solid #fde68a; border-top:3px solid #D69E2E; border-radius:14px; padding:16px 20px; display:flex; align-items:flex-start; gap:15px;">

                <div style="width:40px; height:40px; min-width:40px; border-radius:10px; background:#D69E2E; color:#ffffff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:15px;">!</div>

                <div>

                    <div style="font-size:14px; font-weight:700; color:#78350f; margin-bottom:4px;">Chưa đủ căn cứ định giá để kết luận lãi/lỗ</div>

                    <div style="font-size:13px; color:#92400e; line-height:1.5;">

                        Sản phẩm này chưa có đơn giá vốn hợp lệ hoặc chưa xác nhận đủ phạm vi chi phí. Hệ thống không tự mặc định chi phí bằng 0 để tránh đưa ra khuyến nghị sai lệch.

                    </div>

                </div>

            </div>

            """

        ),

        unsafe_allow_html=True,

    )

    if st.button("Bổ sung giá vốn cho sản phẩm này →", type="primary"):

        st.session_state["cost_focus_filter"] = "MISSING"

        st.switch_page("views/cost.py")

elif not fs and cross_caveats:
    has_r06_loss = any("RULE R06" in tg for tg, _ in cross_caveats)
    status_badge = "CẦN RÀ SOÁT ĐA KÊNH" if has_r06_loss else "ỔN ĐỊNH NỘI SÀN · LƯU Ý ĐA KÊNH"
    summary_line = (
        f"Các chỉ số trên riêng sàn <b>{r.key[0]}</b> đều nằm trong ngưỡng mục tiêu, nhưng kênh này đang có biên thấp hơn sàn đối ứng (chi tiết đã nêu ở Mục 3)."
        if has_r06_loss
        else f"Hiệu quả trên riêng sàn <b>{r.key[0]}</b> đạt chuẩn mục tiêu (kênh biên cao hơn); chỉ có <b>{len(cross_caveats)} lưu ý</b> về cấu trúc phí và chênh lệch với sàn đối ứng ở Mục 3."
    )

    st.markdown(
        c.h(
            f"""
            <div style="background:#fffdf5; border:1px solid #fde68a; border-left:4px solid #D69E2E; border-radius:12px; padding:13px 16px; margin-bottom:14px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px;">
                <div style="font-size:13px; color:#263238; line-height:1.5; flex:1; min-width:240px;">
                    {summary_line}
                </div>
                <span style="background:#fef3c7; color:#92400e; border:1px solid #fde68a; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px; white-space:nowrap;">{status_badge}</span>
            </div>
            <div style="border:1px solid #e2e8f0; border-radius:14px; padding:15px 18px; background:#ffffff; box-shadow:0 3px 12px rgba(15,23,42,0.03);">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:8px;">
                    <div style="display:flex; align-items:center; gap:11px;">
                        <span style="width:28px; height:28px; min-width:28px; border-radius:8px; background:#D69E2E; color:#ffffff; display:inline-flex; align-items:center; justify-content:center; font-size:12px; font-weight:800;">01</span>
                        <span style="font-size:14.8px; font-weight:700; color:#263238;">Đối chiếu cấu trúc phí &amp; trợ giá giữa Shopee và TikTok Shop</span>
                    </div>
                    <span style="background:#fffbeb; color:#92400e; border:1px solid #fde68a; font-size:11px; font-weight:700; padding:3px 10px; border-radius:999px;">Nên kiểm tra</span>
                </div>
                <div style="font-size:13px; color:#475569; margin-bottom:10px; padding-bottom:10px; border-bottom:1px solid #f1f5f9; line-height:1.55;">
                    Đảm bảo phạm vi khoản phí được hạch toán đầy đủ trên cả hai sàn và tối ưu biên lợi nhuận ở kênh thấp hơn.
                </div>
                <div style="display:flex; align-items:flex-start; gap:8px; margin-bottom:5px; font-size:12.8px; color:#263238; line-height:1.5;">
                    <span style="color:#D69E2E; font-weight:800;">✓</span><span>Kiểm tra lại danh mục phí phát sinh trên từng sàn (phí dịch vụ, phí vận chuyển shop chịu, voucher tài trợ) để đảm bảo đã nạp đủ báo cáo tài chính.</span>
                </div>
                <div style="display:flex; align-items:flex-start; gap:8px; font-size:12.8px; color:#263238; line-height:1.5;">
                    <span style="color:#D69E2E; font-weight:800;">✓</span><span>Rà soát chính sách giá bán thực thu và tỷ lệ chiết khấu trên kênh có biên thấp hơn để tối ưu đồng đều lợi nhuận.</span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

elif not fs:

    st.markdown(

        c.h(

            """

            <div style="background:linear-gradient(135deg, #f0fdf4 0%, #ecfdf5 100%); border:1px solid #bbf7d0; border-radius:14px; padding:16px 20px; box-shadow:0 4px 14px rgba(46,139,87,0.06); display:flex; align-items:center; gap:16px;">

                <div style="width:42px; height:42px; min-width:42px; border-radius:11px; background:#2E8B57; color:#ffffff; display:flex; align-items:center; justify-content:center; font-weight:800; font-size:17px;">✓</div>

                <div style="flex:1;">

                    <div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:3px;">

                        <span style="font-size:14.5px; font-weight:700; color:#14532d;">Hiệu quả tài chính ổn định trong kỳ phân tích</span>

                        <span style="background:#ffffff; color:#2E8B57; border:1px solid #86efac; font-size:10.5px; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:0.04em;">SKU AN TOÀN</span>

                    </div>

                    <div style="font-size:13px; color:#166534; line-height:1.5;">

                        Toàn bộ tỷ trọng chi phí, phí sàn và biên lợi nhuận ròng của sản phẩm đều nằm trong ngưỡng mục tiêu đã thiết lập của cửa hàng.

                    </div>

                </div>

            </div>

            """

        ),

        unsafe_allow_html=True,

    )

else:

    # A. Diagnostic Alert Matrix (Header đậm + các thẻ tín hiệu con màu trắng bên trong)

    status_cards_html = []

    for f in fs:

        ev_vals = list((getattr(f, "evidence", None) or {}).values())

        key_fact = ev_vals[0] if ev_vals else ""

        status_cards_html.append(

            f"<div style='background:#ffffff; border:1px solid #fecdd3; border-radius:10px; padding:10px 14px; display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px;'>"

            f"<div style='display:flex; align-items:center; gap:10px;'>"

            f"<span style='background:#C43D4B; color:#ffffff; font-size:10.5px; font-weight:800; padding:3px 8px; border-radius:6px; letter-spacing:0.03em;'>{f.rule_id}</span>"

            f"<span style='font-size:13.2px; font-weight:700; color:#0f172a;'>{f.issue}</span>"

            f"</div>"

            f"{f'<span style="background:#fff1f2; color:#9f1239; font-size:12px; font-weight:600; padding:3px 10px; border-radius:999px;">{key_fact}</span>' if key_fact else ''}"

            f"</div>"

        )



    st.markdown(

        c.h(

            f"""

            <div style="background:linear-gradient(180deg, #fff1f2 0%, #fff8f8 100%); border:1px solid #fecdd3; border-radius:14px; overflow:hidden; margin-bottom:18px; box-shadow:0 4px 16px rgba(196,61,75,0.06);">

                <div style="background:#C43D4B; color:#ffffff; padding:9px 16px; display:flex; justify-content:space-between; align-items:center;">

                    <span style="font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em;">Tóm Tắt Thực Trạng Chẩn Đoán</span>

                    <span style="background:rgba(255,255,255,0.2); color:#ffffff; font-size:11px; font-weight:700; padding:2px 10px; border-radius:999px;">{len(fs)} tín hiệu kích hoạt</span>

                </div>

                <div style="padding:12px 14px; display:flex; flex-direction:column; gap:8px;">

                    {"".join(status_cards_html)}

                </div>

            </div>

            """

        ),

        unsafe_allow_html=True,

    )



    # B. Action Playbook Cards (Bỏ vạch dọc trái, thay bằng huy hiệu số thứ tự + cấu trúc 2 tầng)

    if _plan and _plan.actions:

        st.markdown("##### Đề Xuất Hành Động Ưu Tiên (Đã Hợp Nhất & Loại Trùng)")

        if _plan.resolved_conflicts:

            for cf in _plan.resolved_conflicts:

                st.markdown(

                    f"<div style='background:#fffbeb; border:1px solid #fde68a; border-radius:10px; padding:9px 14px; margin-bottom:10px; font-size:12.5px; color:#92400e;'>"

                    f"<b>Lưu ý điều phối:</b> {cf}</div>",

                    unsafe_allow_html=True,

                )



        prio_styles = {

            "Ưu tiên xác minh": ("#fff1f2", "#C43D4B", "#fecdd3"),

            "Nên kiểm tra": ("#eff6ff", "#123B68", "#bfdbfe"),

            "Theo dõi thêm": ("#fffbeb", "#b45309", "#fde68a"),

            "Chưa đủ căn cứ khuyến nghị": ("#f1f5f9", "#475569", "#cbd5e1"),

        }



        for idx_act, act in enumerate(_plan.actions, start=1):

            p_bg, p_fg, p_bd = prio_styles.get(act.priority_label, ("#f1f5f9", "#334155", "#cbd5e1"))

            rules_badges = "".join(

                f"<span style='background:#f8fafc; color:#334155; border:1px solid #cbd5e1; font-size:10.5px; font-weight:700; padding:2px 7px; border-radius:6px;'>{rid_tag}</span>"

                for rid_tag in act.supporting_findings

            )

            steps_li = "".join(

                f"<div style='display:flex; align-items:flex-start; gap:8px; margin-bottom:5px; font-size:12.8px; color:#1e293b; line-height:1.5;'>"

                f"<span style='color:{p_fg}; font-weight:800;'>✓</span><span>{st_item}</span></div>"

                for st_item in act.steps

            )

            pre_line = ""

            if act.blocked_by or act.preconditions:

                pre_line = (

                    f"<div style='background:#fffbeb; border-top:1px dashed #fde68a; margin:10px -18px -15px -18px; padding:8px 18px; font-size:11.8px; color:#92400e; border-radius:0 0 13px 13px;'>"

                    f"<b>Điều kiện tiên quyết:</b> {' · '.join(act.blocked_by + act.preconditions)}</div>"

                )



            st.markdown(

                c.h(

                    f"""

                    <div style="border:1px solid #e2e8f0; border-radius:14px; padding:15px 18px; margin-bottom:12px; background:#ffffff; box-shadow:0 3px 12px rgba(15,23,42,0.03);">

                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; margin-bottom:8px;">

                            <div style="display:flex; align-items:center; gap:11px;">

                                <span style="width:28px; height:28px; min-width:28px; border-radius:8px; background:{p_fg}; color:#ffffff; display:inline-flex; align-items:center; justify-content:center; font-size:12px; font-weight:800;">{idx_act:02d}</span>

                                <span style="font-size:14.8px; font-weight:700; color:#0f172a;">{act.title}</span>

                            </div>

                            <div style="display:flex; align-items:center; gap:6px; flex-wrap:wrap;">

                                {rules_badges}

                                <span style="background:{p_bg}; color:{p_fg}; border:1px solid {p_bd}; font-size:11px; font-weight:700; padding:3px 10px; border-radius:999px;">{act.priority_label}</span>

                            </div>

                        </div>

                        <div style="font-size:13px; color:#475569; margin-bottom:10px; padding-bottom:10px; border-bottom:1px solid #f1f5f9; line-height:1.55;">

                            {act.why}

                        </div>

                        <div>

                            {steps_li}

                        </div>

                        {pre_line}

                    </div>

                    """

                ),

                unsafe_allow_html=True,

            )





# Giới hạn phạm vi thu gọn trong expander để trang sạch mắt

all_lims = []

if fs:

    for lim in fs[0].limitations:

        if lim not in all_lims:

            all_lims.append(lim)

for lim in r.limitations:

    if lim not in all_lims:

        all_lims.append(lim)

if all_lims:

    with st.expander("Giới hạn dữ liệu & phạm vi kết luận"):

        for lim in all_lims:

            st.markdown(f"<div style='font-size:12px; color:#475569; margin-bottom:4px;'>• {lim}</div>", unsafe_allow_html=True)



st.markdown("</div>", unsafe_allow_html=True)

