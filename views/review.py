"""Step 8 — Review & Decide. Threshold edits re-run diagnostics ONLY (profit numbers are reused untouched, IH-11)."""
import io
from collections import defaultdict
from decimal import Decimal as D
import pandas as pd
import streamlit as st
from marginiq.diagnostics import Thresholds
from marginiq.engine import th_to_dict
from ui import components as c
from ui.state import key_str, require_analysis, workspace

RULE_TOOLTIPS = {
    "R01": "R01 · Thua lỗ ròng: Lợi nhuận ròng trong phạm vi đang âm (< 0đ); tổng giá vốn và phí sàn/vận hành vượt quá doanh thu hợp lệ.",
    "R02": "R02 · Biên lợi nhuận thấp: Biên lợi nhuận ròng thấp hơn ngưỡng mục tiêu hoặc ngưỡng cảnh báo của cửa hàng.",
    "R03": "R03 · Tỷ trọng phí cao: Tổng phí sàn, vận chuyển và chi phí phát sinh chiếm tỷ trọng cao vượt ngưỡng cảnh báo trên doanh thu.",
    "R04": "R04 · Giá vốn cao: Giá vốn hàng bán (COGS) chiếm tỷ trọng lớn trên doanh thu, làm co hẹp phần đóng góp còn lại.",
    "R05": "R05 · Lệch hiệu quả đa kênh: Cùng sản phẩm nhưng hiệu quả/biên lợi nhuận chênh lệch đáng kể giữa các kênh bán hàng.",
    "R06": "R06 · Chênh lệch biên kênh: Biên lợi nhuận trên một kênh thấp hơn kênh đối chiếu vượt ngưỡng chênh lệch thiết lập.",
    "R07": "R07 · Chi phí vận chuyển cao: Phí vận chuyển người bán chịu vượt ngưỡng cho phép so với doanh thu.",
    "R08": "R08 · Tỷ lệ hoàn trả cao: Tỷ lệ đơn hoàn/trả vượt ngưỡng cảnh báo, làm giảm doanh thu thực giữ lại và tăng chi phí xử lý.",
    "R09": "R09 · Dữ liệu mỏng / Ít quan sát: Số ngày hoặc số đơn quan sát còn thấp, cần thận trọng khi kết luận xu hướng dài hạn.",
}

a = require_analysis()
th = a.th
dec = st.session_state.setdefault("decisions", {})
options_dec = ["Chưa quyết định", "Chấp nhận", "Cần điều tra", "Bỏ qua"]

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">AUDIT &amp; DECISION LOG · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Rà Soát &amp; Ghi Nhận Quyết Định</h1>
        <div style="font-size:13.5px; color:#64748b;">Điều chỉnh ngưỡng cảnh báo của shop, rà soát theo sản phẩm, xuất CSV và chốt Snapshot lưu vết · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Gom phát hiện theo từng SKU (1 sản phẩm = 1 dòng thống nhất)
grouped_findings = defaultdict(list)
for item_f in a.diag.findings:
    grouped_findings[item_f.sku_key].append(item_f)

sku_groups = list(grouped_findings.items())
total_skus_review = len(sku_groups)
total_findings_cnt = len(a.diag.findings)
decided_sku_cnt = 0
for sku_k, _ in sku_groups:
    sku_dec_key = f"sku_dec_{key_str(sku_k)}"
    if dec.get(sku_dec_key, "Chưa quyết định") != "Chưa quyết định":
        decided_sku_cnt += 1

# 1. Dải 3 thẻ KPI tóm tắt
k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Sản Phẩm Cần Rà Soát</div>
            <div class="miq-kpi-val">{total_skus_review} <span style="font-size:15px;font-weight:500;color:#64748b;">SKU ({total_findings_cnt} tín hiệu)</span></div>
            <div class="miq-sub">Đã gom theo từng SKU theo bộ rule {th.version}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Tiến Độ Quyết Định</div>
            <div class="miq-kpi-val" style="color:#1f6b43;">{decided_sku_cnt} / {total_skus_review}</div>
            <div class="miq-sub">Còn {max(0, total_skus_review - decided_sku_cnt)} SKU chưa ghi nhận quyết định</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Phiên Bản Ngưỡng Hiện Hành</div>
            <div class="miq-kpi-val" style="color:#123B68;">{th.version}</div>
            <div class="miq-sub">Đổi ngưỡng chỉ chạy lại chẩn đoán, giữ nguyên lợi nhuận.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# 2. Khối thiết lập ngưỡng cảnh báo
st.markdown('<div class="miq-card">', unsafe_allow_html=True)
st.markdown("#### Ngưỡng Cảnh Báo Cửa Hàng")
st.caption("Giá trị 0 nghĩa là không đặt ngưỡng: rule tương ứng được ghi là “chưa đánh giá”, không dùng số mặc định của ngành.")

with st.form("th"):
    x1, x2, x3, x4 = st.columns(4)
    tm = x1.number_input("Margin mục tiêu (%)", 0.0, 100.0, float((th.target_margin or D(0)) * 100), 1.0)
    wm = x2.number_input("Margin cảnh báo (%)", 0.0, 100.0, float((th.warning_margin or D(0)) * 100), 1.0)
    fs = x3.number_input("Tỷ trọng phí cảnh báo (%)", 0.0, 100.0, float((th.fee_share_warning or D(0)) * 100), 1.0)
    cs = x4.number_input("Tỷ trọng giá vốn cảnh báo (%)", 0.0, 100.0, float((th.cost_share_warning or D(0)) * 100), 1.0)

    y1, y2, y3, y4 = st.columns(4)
    cg = y1.number_input(
        "Chênh lệch margin kênh (%)",
        0.0,
        100.0,
        float((th.channel_gap or D(0)) * 100),
        1.0,
        help="Dùng cho rule R06 khi so sánh hai kênh tương thích.",
    )
    od = y2.number_input("Số ngày quan sát tối thiểu", 0, 60, th.low_obs_min_days or 0)
    oo = y3.number_input("Số đơn quan sát tối thiểu", 0, 500, th.low_obs_min_orders or 0)
    rr = y4.number_input("Ngưỡng hoàn trả (%)", 0.0, 100.0, float((th.return_rate_threshold or D(0)) * 100), 1.0)

    if st.form_submit_button("Áp dụng và chạy lại chẩn đoán", type="primary"):
        d = lambda v: (D(str(v)) / 100) if v else None
        new = Thresholds(
            version=f"th-{int(th.version.split('-')[1]) + 1}",
            target_margin=d(tm),
            warning_margin=d(wm),
            fee_share_warning=d(fs),
            cost_share_warning=d(cs),
            channel_gap=d(cg),
            low_obs_min_days=od or None,
            low_obs_min_orders=oo or None,
            return_rate_threshold=d(rr),
            benchmark_min_population=th.benchmark_min_population,
            top_revenue_share=th.top_revenue_share,
        )
        ws_cur = workspace()
        before = [r.scoped_profit for r in a.results]
        ws_cur.set_settings("global", {**ws_cur.get_settings("global", {}), "thresholds": th_to_dict(new)})
        a = __import__("ui.state", fromlist=["analysis"]).analysis()
        assert before == [r.scoped_profit for r in a.results]
        c.note(f"Đã lưu ngưỡng {new.version} và chạy lại chẩn đoán: {len(a.diag.findings)} tín hiệu trên {len(set(f.sku_key for f in a.diag.findings))} SKU. Số lợi nhuận không đổi.", "g")
st.markdown("</div>", unsafe_allow_html=True)

# 3. Danh sách sản phẩm & ghi nhận quyết định (1 SKU = 1 Dòng)
st.markdown('<div class="miq-card">', unsafe_allow_html=True)
st.markdown("#### Danh Sách Sản Phẩm Cần Rà Soát (1 SKU = 1 Dòng)")
st.caption("Di chuột vào từng thẻ rule (R01, R03, R04...) để xem giải thích nhanh; chọn 1 quyết định chung cho cả sản phẩm hoặc bấm Chi tiết.")

if not sku_groups:
    c.note("Không có sản phẩm nào trong tín hiệu cảnh báo theo ngưỡng hiện tại.", "g")
else:
    for sku_k, sku_fs in sku_groups:
        sku_key_s = key_str(sku_k)
        sku_dec_key = f"sku_dec_{sku_key_s}"
        cur_val = dec.get(sku_dec_key, "Chưa quyết định")

        badges_html = []
        issues_li_html = []
        seen_rules = []
        for f in sku_fs:
            rid = f.rule_id
            if rid not in seen_rules:
                seen_rules.append(rid)
                is_crit = rid in ("R01", "R05")
                p_bg = "#fef2f2" if is_crit else "#fffbeb"
                p_fg = "#b83a48" if is_crit else "#b45309"
                p_bd = "#fecaca" if is_crit else "#fde68a"
                tip_txt = RULE_TOOLTIPS.get(rid, f.suggested_action or f.issue).replace('"', "&quot;")
                badges_html.append(
                    f'<span title="{tip_txt}" style="cursor:help; background:{p_bg}; color:{p_fg}; border:1px solid {p_bd}; font-size:11.5px; font-weight:700; padding:1px 8px; border-radius:999px;">{rid}</span>'
                )
            issues_li_html.append(f"<li style='margin-bottom:2px;'><b>[{rid}]</b> {f.issue}</li>")

        col1, col2, col3 = st.columns([3.4, 1.55, 0.95], vertical_alignment="center")
        with col1:
            st.markdown(
                c.h(
                    f'<div style="border-bottom:1px solid #f1f5f9; padding-bottom:12px; margin-bottom:10px;">'
                    f'<div style="display:flex; align-items:center; gap:7px; flex-wrap:wrap; margin-bottom:6px;">'
                    f'<span style="font-size:15.5px; font-weight:700; color:#0f172a;">{a.name(sku_k)}</span>'
                    f'<span style="font-size:12.5px; color:#64748b;">· {sku_k[2]} ({sku_k[0].title()})</span>'
                    f'{"".join(badges_html)}'
                    f'</div>'
                    f'<ul style="margin:0; padding-left:18px; font-size:12.5px; color:#475569; line-height:1.45;">{"".join(issues_li_html)}</ul>'
                    f'</div>'
                ),
                unsafe_allow_html=True,
            )
        with col2:
            chosen = st.selectbox(
                "Quyết định",
                options_dec,
                index=options_dec.index(cur_val) if cur_val in options_dec else 0,
                key=f"d-{sku_key_s}",
                label_visibility="collapsed",
            )
            dec[sku_dec_key] = chosen
            for idx_f, item_f in enumerate(a.diag.findings):
                if item_f.sku_key == sku_k:
                    dec[f"{item_f.rule_id}_{key_str(item_f.sku_key)}_{idx_f}"] = chosen
        with col3:
            if st.button("Chi tiết", key=f"v-{sku_key_s}", use_container_width=True):
                st.session_state.sku = sku_key_s
                st.switch_page("views/detail.py")

st.markdown("</div>", unsafe_allow_html=True)

# 4. Xuất báo cáo CSV & Chốt Snapshot lưu vết
rows = [
    dict(
        platform=r.key[0],
        shop=r.key[1],
        sku=r.key[2],
        name=a.name(r.key),
        status=r.status.value,
        currency=r.currency,
        revenue=r.revenue,
        quantity=r.quantity,
        scoped_profit=r.scoped_profit,
        partial_contribution=r.partial_contribution,
        margin=r.margin,
        calculation_version=r.calculation_version,
        decision=dec.get(f"sku_dec_{key_str(r.key)}", "Chưa quyết định"),
        findings=",".join(sorted({x.rule_id for x in a.findings(r.key)})),
        limitations=" | ".join(dict.fromkeys(r.limitations)),
    )
    for r in a.results
]
fr = [
    dict(
        finding_id=f"{item_f.rule_id}_{key_str(item_f.sku_key)}_{idx_f}",
        rule=item_f.rule_id,
        sku=item_f.sku_key[2],
        issue=item_f.issue,
        decision=dec.get(f"sku_dec_{key_str(item_f.sku_key)}", "Chưa quyết định"),
        thresholds=getattr(item_f, "versions", {}).get("thresholds", a.th.version) if isinstance(getattr(item_f, "versions", None), dict) else a.th.version,
        interpretation=getattr(item_f, "interpretation", getattr(item_f, "detail", "")),
    )
    for idx_f, item_f in enumerate(a.diag.findings)
]

buf_sku = io.StringIO()
pd.DataFrame(rows).to_csv(buf_sku, index=False)
buf_find = io.StringIO()
pd.DataFrame(fr).to_csv(buf_find, index=False)

exp_col, snap_col = st.columns(2, gap="large")

with exp_col:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Xuất Dữ Liệu Báo Cáo (.CSV)")
    st.caption("Tệp xuất ghi rõ trạng thái, phiên bản tính toán và giới hạn; SKU chưa đầy đủ không có Scoped Profit.")
    b1, b2 = st.columns(2)
    b1.download_button(
        "Kết quả theo SKU (.csv)",
        buf_sku.getvalue().encode("utf-8-sig"),
        "marginiq_sku_results.csv",
        use_container_width=True,
        key="dl_sku_csv",
    )
    b2.download_button(
        "Phát hiện & quyết định (.csv)",
        buf_find.getvalue().encode("utf-8-sig"),
        "marginiq_findings.csv",
        use_container_width=True,
        key="dl_find_csv",
    )
    st.markdown("</div>", unsafe_allow_html=True)

with snap_col:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Chốt Kết Quả (Lưu Snapshot)")
    st.caption("Lưu lại bản chụp trạng thái kỳ phân tích hiện tại để đối chiếu về sau.")
    ws = workspace()
    snap_label = st.text_input(
        "Tên bản chốt kết quả",
        value=f"Kỳ {a.period.start:%d/%m/%Y} - {a.period.end:%d/%m/%Y}",
        key="snap_lbl",
    )
    if st.button("Chốt kết quả hiện tại", type="secondary", use_container_width=True):
        active_batches = [
            dict(
                id=b["id"],
                platform=b["platform"],
                shop=b["shop"],
                role=b["role"],
                file_name=b["file_name"],
                file_hash=b["file_hash"],
                mapping_version=b["mapping_version"],
                date_basis=b.get("date_basis", "ORDER_DATE"),
            )
            for b in ws.list_batches()
            if b["active"]
        ]
        sid = ws.save_snapshot(
            label=snap_label.strip() or "Snapshot",
            period_start=a.period.start.isoformat(),
            period_end=a.period.end.isoformat(),
            date_basis=a.period.date_basis,
            thresholds_version=a.th.version,
            calculation_version="SCOPED_PROFIT_V1",
            batches=active_batches,
            summary={"total_skus": len(a.results), "eligible_skus": sum(1 for r in a.results if r.eligible), "findings": len(a.diag.findings), "review_skus": total_skus_review},
            results=rows,
            findings=fr,
        )
        c.note(f"Đã lưu Snapshot {sid} kèm phiên bản ngưỡng ({a.th.version}) và {len(active_batches)} nguồn dữ liệu.", "g")

    snaps = ws.list_snapshots()
    if snaps:
        with st.expander(f"Lịch sử các bản đã chốt ({len(snaps)} snapshot)"):
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Mã": s["id"],
                            "Tên": s["label"],
                            "Thời điểm chốt": s["created_at"],
                            "Kỳ": f"{s['period_start']} → {s['period_end']}",
                            "Ngưỡng": s["thresholds_version"],
                            "Phiên bản tính": s["calculation_version"],
                        }
                        for s in snaps
                    ]
                ),
                hide_index=True,
                use_container_width=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)