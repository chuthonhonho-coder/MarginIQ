from datetime import date
import pandas as pd
import streamlit as st

from marginiq.store import MANUAL_ID
from ui.state import analysis, workspace

ws = workspace()
a = analysis()

st.markdown(
    """
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">PRODUCT & COST CATALOG</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Danh Mục Sản Phẩm & Giá Vốn</h1>
        <div style="font-size:13px; color:#64748b;">Liên kết SKU trên từng sàn với mã sản phẩm nội bộ và cập nhật đơn giá vốn để tính lợi nhuận chính xác.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not a.results:
    st.info("Chưa có danh sách SKU từ dữ liệu bán hàng. Vui lòng nạp báo cáo bán hàng trước.")
    if st.button("Mở trang Nạp & Ánh xạ báo cáo"):
        st.switch_page("views/data.py")
    st.stop()


def _build_real_name_lookup() -> dict[tuple[str, str, str], str]:
    names: dict[tuple[str, str, str], str] = {}
    for _, _, fact in ws.facts("cost"):
        k = (str(fact.get("platform", "")), str(fact.get("shop", "")), str(fact.get("sku", "")))
        nm = str(fact.get("name") or "").strip()
        if nm and nm != k[2]:
            names[k] = nm
    for _, _, fact in ws.facts("sales"):
        k = (str(fact.get("platform", "")), str(fact.get("shop", "")), str(fact.get("sku", "")))
        nm = str(fact.get("product_name") or fact.get("name") or "").strip()
        if nm and nm != k[2] and k not in names:
            names[k] = nm
    return names


real_names = _build_real_name_lookup()
cat, end = a.catalog, a.period.end
rows = []
for r in sorted(a.results, key=lambda r: r.key):
    iid, rec = cat.resolve(*r.key, end)
    uc_val = float(rec.unit_cost) if rec and rec.unit_cost is not None else None
    resolved_name = real_names.get(r.key) or (rec.name if rec and getattr(rec, "name", None) else None) or a.name(r.key)
    rows.append(
        {
            "Nền tảng": r.key[0],
            "Shop": r.key[1],
            "SKU": r.key[2],
            "Tên": resolved_name,
            "Mã nội bộ": iid or "",
            "Giá vốn/đơn vị": uc_val,
            "Tiền tệ": (rec.currency if rec else (r.currency or "VND")),
            "Hiệu lực từ": rec.effective_from if rec else date(end.year, 1, 1),
        }
    )
orig = pd.DataFrame(rows)
if "cost_edit_base" not in st.session_state or st.session_state.get("cost_rev") != ws.rev():
    st.session_state.cost_edit_base, st.session_state.cost_rev = orig, ws.rev()
base = st.session_state.cost_edit_base.copy()

n_total = len(base)
n_unmapped = int((base["Mã nội bộ"].astype(str).str.strip() == "").sum())
n_nocost = int((base["Giá vốn/đơn vị"].isna() | (base["Giá vốn/đơn vị"].fillna(0) <= 0)).sum())
n_ready = int(((base["Mã nội bộ"].astype(str).str.strip() != "") & (base["Giá vốn/đơn vị"].fillna(0) > 0)).sum())

# 3 Thẻ KPI nằm ngang: Tô đỏ nổi bật tại 2 thẻ thiếu dữ liệu
k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Tổng Số SKU Danh Mục</div>
            <div class="miq-kpi-val">{n_total} <span style="font-size:14px;font-weight:500;color:#64748b;">SKU</span></div>
            <div class="miq-sub">Đã hoàn thiện giá vốn: <b style="color:#1f6b43;">{n_ready}/{n_total} SKU</b></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    unmap_border = "border:1.5px solid #dc2626; background:#fef2f2;" if n_unmapped > 0 else ""
    unmap_col = "#dc2626" if n_unmapped > 0 else "#1f6b43"
    unmap_badge = '<span class="miq-badge-err">Cần liên kết</span>' if n_unmapped > 0 else '<span class="miq-badge-ok">Đã liên kết đủ</span>'
    st.markdown(
        f"""
        <div class="miq-card" style="{unmap_border}">
            <div class="miq-eyebrow" style="color:{unmap_col}; font-weight:700;">Chưa Có Mã Nội Bộ</div>
            <div class="miq-kpi-val" style="color:{unmap_col};">{n_unmapped} {unmap_badge}</div>
            <div class="miq-sub">Cần liên kết mã nội bộ để đối chiếu đa kênh Shopee &amp; TikTok</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    nocost_border = "border:1.5px solid #dc2626; background:#fef2f2;" if n_nocost > 0 else ""
    nocost_col = "#dc2626" if n_nocost > 0 else "#1f6b43"
    nocost_badge = '<span class="miq-badge-err">Thiếu giá vốn</span>' if n_nocost > 0 else '<span class="miq-badge-ok">Đầy đủ giá vốn</span>'
    st.markdown(
        f"""
        <div class="miq-card" style="{nocost_border}">
            <div class="miq-eyebrow" style="color:{nocost_col}; font-weight:700;">Thiếu Đơn Giá Vốn</div>
            <div class="miq-kpi-val" style="color:{nocost_col};">{n_nocost} {nocost_badge}</div>
            <div class="miq-sub">Không tự mặc định bằng 0 — SKU sẽ bị tách khỏi báo cáo lãi/lỗ</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

_is_missing_mask = (
    (base["Mã nội bộ"].astype(str).str.strip() == "")
    | base["Giá vốn/đơn vị"].isna()
    | (base["Giá vốn/đơn vị"].fillna(0) <= 0)
)
view_df = base[_is_missing_mask].sort_values(by=["Nền tảng", "SKU"]).reset_index(drop=True)

# Thanh hành động gọn chỉ gồm 2 nút điều phối chính
_c_info, _c_save, _c_next = st.columns([3.0, 1.0, 1.25])
with _c_info:
    if view_df.empty:
        st.success("Tất cả sản phẩm đã có đủ mã nội bộ và đơn giá vốn.")
    else:
        st.caption(
            f"Danh sách **{len(view_df)}** sản phẩm đang thiếu dữ liệu — nhấp đúp vào ô trống để điền, sau đó bấm **Lưu thay đổi**:"
        )
with _c_save:
    _save_clicked = st.button("Lưu thay đổi", type="primary", use_container_width=True, key="save_cost_top_btn")
with _c_next:
    if st.button("Tiếp tục: Ngưỡng tính →", use_container_width=True, key="go_thresholds_btn"):
        st.switch_page("views/thresholds.py")

if not view_df.empty:
    ed = st.data_editor(
        view_df,
        hide_index=True,
        use_container_width=True,
        disabled=["Nền tảng", "Shop", "SKU"],
        key=f"cost_ed_{st.session_state.get('cost_ed_n', 0)}",
        column_config={
            "Giá vốn/đơn vị": st.column_config.NumberColumn(min_value=0, format="%.0f", help="Nhập đơn giá vốn của 1 đơn vị sản phẩm"),
            "Hiệu lực từ": st.column_config.DateColumn(),
        },
    )

    if not ed.equals(view_df):
        updated_base = base.set_index(["Nền tảng", "Shop", "SKU"])
        for _, er in ed.iterrows():
            k_idx = (er["Nền tảng"], er["Shop"], er["SKU"])
            if k_idx in updated_base.index:
                updated_base.loc[k_idx, "Tên"] = er["Tên"]
                updated_base.loc[k_idx, "Mã nội bộ"] = er["Mã nội bộ"]
                updated_base.loc[k_idx, "Giá vốn/đơn vị"] = er["Giá vốn/đơn vị"]
                updated_base.loc[k_idx, "Tiền tệ"] = er["Tiền tệ"]
                updated_base.loc[k_idx, "Hiệu lực từ"] = er["Hiệu lực từ"]
        st.session_state.cost_edit_base = updated_base.reset_index()
        st.rerun()

if _save_clicked:
    manual = {k: b for bid, k, b in ws.facts("cost", active_only=False) if bid == MANUAL_ID}
    n = 0
    orig_idx = orig.set_index(["Nền tảng", "Shop", "SKU"])
    full_to_save = st.session_state.cost_edit_base
    for _, new in full_to_save.iterrows():
        iid = str(new["Mã nội bộ"] or "").strip()
        if not iid:
            continue
        old = orig_idx.loc[(new["Nền tảng"], new["Shop"], new["SKU"])]
        same = all(
            (new[k] == old[k]) or (pd.isna(new[k]) and pd.isna(old[k]))
            for k in ("Mã nội bộ", "Giá vốn/đơn vị", "Tiền tệ", "Hiệu lực từ", "Tên")
        )
        if same:
            continue
        ef = pd.to_datetime(new["Hiệu lực từ"]).date().isoformat()
        uc = None if pd.isna(new["Giá vốn/đơn vị"]) else str(new["Giá vốn/đơn vị"])
        manual[f"{new['Nền tảng']}|{new['Shop']}|{new['SKU']}|{ef}"] = dict(
            internal_id=iid,
            platform=new["Nền tảng"],
            shop=new["Shop"],
            sku=new["SKU"],
            name=new["Tên"],
            unit_cost=uc,
            currency=new["Tiền tệ"],
            effective_from=ef,
            weight=None,
            source="manual",
        )
        n += 1
    ws.upsert_batch(
        dict(
            id=MANUAL_ID,
            shop="*",
            platform="*",
            family="CO-01",
            role="COST_CATALOG",
            file_name="Nhập tay",
            file_hash="manual",
            n_rows=len(manual),
        ),
        [("cost", k, v) for k, v in manual.items()],
    )
    st.session_state.pop("cost_edit_base", None)
    st.toast(f"Đã lưu {n} cập nhật giá vốn")
    st.rerun()