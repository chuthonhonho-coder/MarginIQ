import streamlit as st
from decimal import Decimal as D
from urllib.parse import quote as _url_quote
from ui import components as c
from ui.state import require_analysis

Z = D(0)
a = require_analysis()

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#b83a48;">PRIORITY DIAGNOSTICS · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Phát Hiện Chẩn Đoán Ưu Tiên</h1>
        <div style="font-size:13px; color:#64748b;">Các nhóm vấn đề được sắp xếp theo mức độ tác động trực tiếp đến hiệu quả tài chính — chọn một nhóm để xem danh sách SKU bị ảnh hưởng · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

rs = c.shared_filters(a, show_search=False)
visible_keys = {r.key for r in rs}
res_map = {r.key: r for r in rs}

priority_order = {"R01": 1, "R05": 2, "R03": 3, "R04": 4, "R06": 5, "R09": 6, "R02": 7, "R07": 8, "R08": 9}
grouped = {}
for f in a.diag.findings:
    if f.sku_key in visible_keys:
        title_clean = f.issue.split("(")[0].strip()
        grouped.setdefault((priority_order.get(f.rule_id, 99), f.rule_id, title_clean), []).append(f)

if not grouped:
    st.success("Không phát hiện cảnh báo bất thường nào trên tập SKU đang hiển thị.")
    st.stop()

# Thống kê tóm tắt nhanh đầu trang
tot_findings = sum(len(v) for v in grouped.values())
tot_affected_skus = len({f.sku_key for flist in grouped.values() for f in flist})
s1, s2, s3 = st.columns(3)
with s1:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Nhóm Vấn Đề Phát Hiện</div>
            <div class="miq-kpi-val" style="color:#b83a48;">{len(grouped)} <span style="font-size:14px;font-weight:500;color:#64748b;">nhóm lỗi</span></div>
            <div class="miq-sub">Phân loại theo bộ quy tắc chẩn đoán tài chính</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with s2:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Tổng Số SKU Bị Ảnh Hưởng</div>
            <div class="miq-kpi-val">{tot_affected_skus} <span style="font-size:14px;font-weight:500;color:#64748b;">/ {len(rs)} SKU</span></div>
            <div class="miq-sub">Tổng cộng {tot_findings} lượt cảnh báo cần rà soát</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with s3:
    top_rule_id = sorted(grouped.keys())[0][1]
    top_rule_title = sorted(grouped.keys())[0][2]
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Ưu Tiên Xử Lý Số 1</div>
            <div class="miq-kpi-val" style="font-size:18px;color:#0f172a;line-height:1.35;">[{top_rule_id}] {top_rule_title}</div>
            <div class="miq-sub">Tác động lớn nhất đến biên lợi nhuận ròng</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("""
<style>
.miq-diag-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 18px 20px;
    min-height: 270px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.miq-diag-card:hover {
    border-color: #cbd5e1;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
}
.miq-diag-desc {
    font-size: 12.5px;
    color: #475569;
    line-height: 1.5;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
.miq-diag-act {
    font-size: 12px;
    color: #334155;
    line-height: 1.45;
    padding-top: 9px;
    border-top: 1px dashed #e2e8f0;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
.miq-diag-link {
    display: block;
    text-align: right;
    font-size: 12.5px;
    font-weight: 600;
    color: #b83a48 !important;
    text-decoration: none !important;
    margin-top: 8px;
}
.miq-diag-link:hover {
    color: #8f2431 !important;
    text-decoration: underline !important;
}
</style>
""", unsafe_allow_html=True)

sorted_groups = sorted(grouped.items())
for row_start in range(0, len(sorted_groups), 3):
    chunk = sorted_groups[row_start:row_start + 3]
    cols = st.columns(3)
    for idx_c, ((_, rule_id, title_clean), group_findings) in enumerate(chunk):
        with cols[idx_c]:
            _f = group_findings[0]
            _cnt = len(group_findings)
            is_loss = rule_id in ("R01", "R05")
            badge_bg = "#fde8ea" if is_loss else "#fef3c7"
            badge_fg = "#b83a48" if is_loss else "#b45309"
            act_clean = (getattr(_f, "suggested_action", "") or "").split("Ưu tiên 2")[0].strip()
            interp_clean = getattr(_f, "interpretation", "") or ""
            href = f"/issues?rule={_url_quote(rule_id)}"
            st.markdown(f"""
            <div class="miq-diag-card">
                <div>
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span style="background:{badge_bg}; color:{badge_fg}; font-size:11px; font-weight:600; padding:3px 9px; border-radius:999px;">{_cnt} SKU bị ảnh hưởng</span>
                        <span style="font-size:11.5px; font-weight:700; color:#475569; background:#f1f5f9; padding:2px 8px; border-radius:6px; font-family:monospace;">RULE {rule_id}</span>
                    </div>
                    <div style="font-size:15px; font-weight:700; color:#0f172a; line-height:1.35; margin-bottom:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{title_clean}</div>
                    <div class="miq-diag-desc">{interp_clean}</div>
                </div>
                <div>
                    <div class="miq-diag-act">{act_clean}</div>
                    <a class="miq-diag-link" href="{href}" target="_self">Xem danh sách {_cnt} SKU &rarr;</a>
                </div>
            </div>
            """, unsafe_allow_html=True)
