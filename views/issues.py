import pandas as pd
import streamlit as st
from decimal import Decimal as D
from ui import components as c
from ui.state import require_analysis, key_str

Z = D(0)

BIZ_GROUP_ADVICE = {
    "R01": "Nhom SKU dang am loi nhuan: uu tien ra soat lai bai toan gia ban, muc tro gia khuyen mai va vai tro san pham truoc khi day them luu luong truy cap.",
    "R03": "Nhom SKU bi phi san/khuyen mai an mon manh: danh gia lai hieu qua chuyen doi cua cac goi chuong trinh/voucher va can doi lai gia ban tren tung muc uu dai.",
    "R04": "Nhom SKU co gia von cao: xem xet chien luoc dinh gia, ban kem combo tang gia tri don hang hoac dam phan gia nhap theo san luong.",
    "R05": "Nhom SKU lech hieu qua da kenh: dieu phoi lai ngan sach khuyen mai, tro ship va ton kho sang kenh mang lai bien loi nhuan tot hon.",
    "R06": "Nhom SKU chenh lech bien kenh: kiem tra su khac biet ve chinh sach gia, phi san va muc giam gia giua hai kenh de chuan hoa bai toan loi nhuan.",
    "R07": "Nhom SKU vuot nguong phi van chuyen: ra soat goi ho tro ship, gia tri don binh quan va co che freeship de tranh ban don nho bi am phi van chuyen.",
}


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

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#b83a48;">DIAGNOSTIC ISSUE GROUPS · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Tổng Hợp Sản Phẩm Cần Xử Lý</h1>
        <div style="font-size:13px; color:#64748b;">Gom nhóm các SKU cùng gặp vấn đề tài chính để đối chiếu ngang trước khi đi vào chẩn đoán chi tiết · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_c1, nav_c2 = st.columns([1.4, 4.6])
with nav_c1:
    if st.button("← Quay lại Chẩn đoán ưu tiên", use_container_width=True):
        st.query_params.clear()
        st.switch_page("views/priority.py")

rs = c.shared_filters(a, show_search=True)
visible_keys = {r.key for r in rs}
res_map = {r.key: r for r in rs}

priority_order = {"R01": 1, "R05": 2, "R03": 3, "R04": 4, "R06": 5, "R09": 6, "R02": 7, "R07": 8, "R08": 9}
grouped = {}
for f in a.diag.findings:
    if f.sku_key in visible_keys:
        title_clean = f.issue.split("(")[0].strip()
        grouped.setdefault((priority_order.get(f.rule_id, 99), f.rule_id, title_clean), []).append(f)

if not grouped:
    st.success("Không phát hiện sản phẩm nào gặp cảnh báo theo bộ lọc hiện tại.")
    st.stop()

sorted_groups = sorted(grouped.items())
rule_options = [rule_id for (_, rule_id, _), _ in sorted_groups]
rule_meta = {rule_id: (title_clean, flist) for (_, rule_id, title_clean), flist in sorted_groups}

q_rule = st.query_params.get("rule", "")
if isinstance(q_rule, list):
    q_rule = q_rule[0] if q_rule else ""
default_idx = rule_options.index(q_rule) if q_rule in rule_options else 0

selected_rule = st.selectbox(
    "Chọn nhóm cảnh báo cần rà soát:",
    rule_options,
    index=default_idx,
    format_func=lambda rid: f"[{rid}] {rule_meta[rid][0]} — {len(rule_meta[rid][1])} SKU bị ảnh hưởng",
)

sel_title, sel_findings = rule_meta[selected_rule]
sample_f = sel_findings[0]
is_severe = selected_rule in ("R01", "R05")
banner_bg = "#fef2f2" if is_severe else "#fffbeb"
banner_bd = "#fecaca" if is_severe else "#fde68a"
banner_accent = "#dc2626" if is_severe else "#d97706"
banner_fg = "#991b1b" if is_severe else "#92400e"

st.markdown(
    f"""
    <div style="background:{banner_bg}; border:1px solid {banner_bd}; border-left:4px solid {banner_accent};
                border-radius:12px; padding:16px 20px; margin:0.75rem 0 1.25rem 0;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
            <span title="{RULE_TOOLTIPS.get(selected_rule, sel_title)}" style="cursor:help; font-size:15px; font-weight:700; color:{banner_fg};">[{selected_rule}] {sel_title}</span>
            <span style="background:#ffffff; border:1px solid {banner_bd}; color:{banner_fg};
                         font-size:12px; font-weight:700; padding:3px 10px; border-radius:999px;">
                {len(sel_findings)} SKU bị ảnh hưởng
            </span>
        </div>
        <div style="font-size:13px; color:#334155; line-height:1.55; margin-bottom:8px;">
            {getattr(sample_f, "interpretation", "") or ""}
        </div>
        <div style="font-size:12.5px; color:#1e293b; background:rgba(255,255,255,0.75);
                    padding:8px 12px; border-radius:8px; border:1px dashed {banner_bd};">
            <b>Hướng xử lý chung:</b> {BIZ_GROUP_ADVICE.get(selected_rule, (getattr(sample_f, "suggested_action", "") or "").split("Ưu tiên 2")[0].strip())}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

rows = []
for f in sel_findings:
    r = res_map.get(f.sku_key)
    if not r:
        continue
    k = r.key
    plat = k[0].title() if isinstance(k, tuple) and len(k) >= 1 else ""
    sku_code = k[2] if isinstance(k, tuple) and len(k) >= 3 else str(getattr(r, "sku_id", ""))
    prod_name = a.name(k)
    rev = float(r.revenue or 0)
    cogs = float((r.cogs or Z) - (r.cogs_reversal or Z))
    fees = float(sum(r.event_costs.values(), Z)) if getattr(r, "event_costs", None) else 0.0
    prof = float(r.scoped_profit or 0)
    margin = (prof / rev * 100) if rev > 0 else 0.0
    fee_ratio = (fees / rev * 100) if rev > 0 else 0.0
    rows.append({
        "_key": k,
        "Nền tảng": plat,
        "SKU": sku_code,
        "Tên sản phẩm": prod_name,
        "Doanh thu": rev,
        "Giá vốn": cogs,
        "Tổng phí sàn & VC": fees,
        "Tỷ trọng phí": fee_ratio,
        "Lợi nhuận ròng": prof,
        "Biên LN": margin,
        "Chi tiết cảnh báo": f.issue,
    })

df_err = pd.DataFrame(rows).sort_values(by="Lợi nhuận ròng", ascending=True).reset_index(drop=True)

st.markdown('<div class="miq-card">', unsafe_allow_html=True)
st.markdown(f"#### Danh Sách {len(df_err)} Sản Phẩm Mắc Cảnh Báo [{selected_rule}]")
st.caption("Sắp xếp theo mức độ ảnh hưởng lợi nhuận ròng tăng dần. Chọn sản phẩm bên dưới bảng để mở chẩn đoán chi tiết từng SKU.")

c_sel, c_btn = st.columns([3.5, 1.3])
with c_sel:
    chosen_idx = st.selectbox(
        "Đi sâu vào chẩn đoán chi tiết từng SKU:",
        list(range(len(df_err))),
        format_func=lambda i: f"{df_err.loc[i, 'SKU']} · {df_err.loc[i, 'Tên sản phẩm']} ({df_err.loc[i, 'Nền tảng']}) — Lợi nhuận: {df_err.loc[i, 'Lợi nhuận ròng']:,.0f} đ",
        key="issues_pick_sku",
    )
with c_btn:
    if st.button("Xem chẩn đoán chi tiết →", type="primary", use_container_width=True, key="issues_go_detail"):
        sk_str = key_str(df_err.loc[chosen_idx, "_key"])
        st.session_state["sku"] = sk_str
        st.query_params["sku"] = sk_str
        st.switch_page("views/detail.py")

disp_df = df_err.drop(columns=["_key"]).copy()
st.dataframe(
    disp_df.style.format({
        "Doanh thu": "{:,.0f} đ",
        "Giá vốn": "{:,.0f} đ",
        "Tổng phí sàn & VC": "{:,.0f} đ",
        "Tỷ trọng phí": "{:.1f}%",
        "Lợi nhuận ròng": "{:,.0f} đ",
        "Biên LN": "{:.1f}%",
    }),
    hide_index=True,
    use_container_width=True,
)
st.markdown("</div>", unsafe_allow_html=True)
