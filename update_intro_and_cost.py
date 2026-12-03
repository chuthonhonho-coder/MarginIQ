from pathlib import Path

# ==============================================================================
# 1. CẬP NHẬT VIEWS/INTRO.PY: Xóa sạch nút HTML trùng trong <header> & giữ 1 nút duy nhất
# ==============================================================================
intro_code = '''import re
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.markdown(
    """
    <style>
    [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"], .main {
        overflow: hidden !important;
        height: 100vh !important;
        width: 100vw !important;
        margin: 0 !important;
        padding: 0 !important;
        background-color: #fbfbfd !important;
    }
    .block-container {
        padding: 0 !important;
        max-width: 100vw !important;
        margin: 0 !important;
        overflow: hidden !important;
    }
    iframe {
        border: none !important;
        display: block !important;
        width: 100vw !important;
        height: 100vh !important;
        overflow-x: hidden !important;
    }

    /* Nút Khám phá ngay DUY NHẤT: Ẩn trong lúc Preloader chạy, xuất hiện mượt sau 1.45s */
    @keyframes revealExploreBtn {
        0%, 88% { opacity: 0; pointer-events: none; transform: translateY(-6px); }
        100%    { opacity: 1; pointer-events: auto; transform: translateY(0); }
    }
    div[data-testid="stButton"] {
        position: fixed !important;
        top: 19px !important;
        right: 48px !important;
        width: auto !important;
        z-index: 9998 !important;
        animation: revealExploreBtn 1.55s ease forwards !important;
    }
    div[data-testid="stButton"] > button[kind="primary"] {
        width: auto !important;
        min-width: unset !important;
        border-radius: 9999px !important;
        padding: 0.55rem 1.45rem !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        border: 1px solid rgba(56, 189, 248, 0.6) !important;
        background: linear-gradient(135deg, #123B68 0%, #1d5fa3 55%, #238D8A 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 8px 24px -4px rgba(18, 59, 104, 0.48), 0 0 22px rgba(56, 189, 248, 0.45) !important;
        transition: transform 0.25s ease, box-shadow 0.25s ease !important;
    }
    div[data-testid="stButton"] > button[kind="primary"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 14px 30px -4px rgba(18, 59, 104, 0.62), 0 0 30px rgba(46, 139, 87, 0.55) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if st.button("Khám phá ngay →", type="primary", key="miq_enter_workspace_btn"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

raw_html = Path("landing.html").read_text(encoding="utf-8")

# Lọc bỏ hoàn toàn thẻ <a> chứa "Khám phá ngay" bên trong <header> để không bao giờ bị trùng 2 nút
def _strip_header_btn(m):
    hdr = m.group(0)
    hdr = re.sub(r'<a[^>]*>.*?Khám phá ngay.*?</a>', '<div style="width:185px;"></div>', hdr, flags=re.DOTALL)
    return hdr

raw_html = re.sub(r'<header\b.*?</header>', _strip_header_btn, raw_html, count=1, flags=re.DOTALL)
components.html(raw_html, height=900, scrolling=True)
'''
Path("views/intro.py").write_text(intro_code, encoding="utf-8")

# ==============================================================================
# 2. NÂNG CẤP VIEWS/COST.PY: 3 Thẻ KPI ngang + Cảnh báo đỏ SKU thiếu giá vốn
# ==============================================================================
cost_code = '''from datetime import date
import pandas as pd
import streamlit as st

from marginiq.ingest import slug
from marginiq.store import MANUAL_ID
from ui import components as c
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

cat, end = a.catalog, a.period.end
rows = []
for r in sorted(a.results, key=lambda r: r.key):
    iid, rec = cat.resolve(*r.key, end)
    rows.append(
        {
            "Nền tảng": r.key[0],
            "Shop": r.key[1],
            "SKU": r.key[2],
            "Tên": a.name(r.key),
            "Mã nội bộ": iid or "",
            "Giá vốn/đơn vị": float(rec.unit_cost) if rec and rec.unit_cost is not None else None,
            "Tiền tệ": (rec.currency if rec else (r.currency or "VND")),
            "Hiệu lực từ": rec.effective_from if rec else date(end.year, 1, 1),
        }
    )
orig = pd.DataFrame(rows)
if "cost_edit_base" not in st.session_state or st.session_state.get("cost_rev") != ws.rev():
    st.session_state.cost_edit_base, st.session_state.cost_rev = orig, ws.rev()
base = st.session_state.cost_edit_base

n_total = len(base)
n_unmapped = int((base["Mã nội bộ"] == "").sum())
n_nocost = int(base["Giá vốn/đơn vị"].isna().sum())
n_ready = int(((base["Mã nội bộ"] != "") & (base["Giá vốn/đơn vị"].notna())).sum())

# 3 Thẻ KPI nằm ngang (Editorial Strip) với highlight đỏ cho các SKU thiếu dữ liệu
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
    unmap_border = "border:1.5px solid #fecaca; background:#fef2f2;" if n_unmapped > 0 else ""
    unmap_col = "#b83a48" if n_unmapped > 0 else "#1f6b43"
    unmap_badge = '<span class="miq-badge-err">Cần liên kết</span>' if n_unmapped > 0 else '<span class="miq-badge-ok">Đã liên kết đủ</span>'
    st.markdown(
        f"""
        <div class="miq-card" style="{unmap_border}">
            <div class="miq-eyebrow" style="color:{unmap_col};">Chưa Có Mã Nội Bộ</div>
            <div class="miq-kpi-val" style="color:{unmap_col};">{n_unmapped} {unmap_badge}</div>
            <div class="miq-sub">Cần liên kết mã nội bộ để đối chiếu đa kênh Shopee &amp; TikTok</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    nocost_border = "border:1.5px solid #fca5a5; background:#fef2f2;" if n_nocost > 0 else ""
    nocost_col = "#b83a48" if n_nocost > 0 else "#1f6b43"
    nocost_badge = '<span class="miq-badge-err">Thiếu giá vốn</span>' if n_nocost > 0 else '<span class="miq-badge-ok">Đầy đủ giá vốn</span>'
    st.markdown(
        f"""
        <div class="miq-card" style="{nocost_border}">
            <div class="miq-eyebrow" style="color:{nocost_col};">Thiếu Đơn Giá Vốn</div>
            <div class="miq-kpi-val" style="color:{nocost_col};">{n_nocost} {nocost_badge}</div>
            <div class="miq-sub">Không tự mặc định bằng 0 — SKU sẽ bị tách khỏi báo cáo lãi/lỗ</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# Banner cảnh báo đỏ liệt kê cụ thể các SKU đang bị thiếu giá vốn / mã nội bộ
missing_rows = base[(base["Mã nội bộ"] == "") | (base["Giá vốn/đơn vị"].isna())]
if not missing_rows.empty:
    chips = []
    for _, mr in missing_rows.iterrows():
        reasons = []
        if pd.isna(mr["Giá vốn/đơn vị"]):
            reasons.append("Thiếu giá vốn")
        if str(mr["Mã nội bộ"]).strip() == "":
            reasons.append("Thiếu mã nội bộ")
        chips.append(
            f'<span style="display:inline-flex;align-items:center;gap:6px;background:#ffffff;border:1px solid #fca5a5;color:#991b1b;padding:4px 10px;border-radius:8px;font-size:12px;font-weight:600;margin:4px 6px 0 0;">'
            f'● {mr["Nền tảng"].upper()} · {mr["SKU"]} ({mr["Tên"]}) — <span style="color:#dc2626;">{" & ".join(reasons)}</span></span>'
        )
    st.markdown(
        f"""
        <div style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #dc2626; border-radius:12px; padding:14px 18px; margin-bottom:1.1rem;">
            <div style="font-size:13.5px; font-weight:700; color:#991b1b; margin-bottom:4px;">
                ⚠️ Phát hiện {len(missing_rows)} SKU chưa đủ thông tin định giá (đang tạm loại khỏi tổng hợp lợi nhuận ròng)
            </div>
            <div style="font-size:12.5px; color:#7f1d1d; margin-bottom:6px;">
                Nhấp trực tiếp vào cột <b>Giá vốn/đơn vị</b> ở bảng bên dưới để nhập đơn giá nhập kho và bấm <b>Lưu thay đổi danh mục</b>:
            </div>
            <div>{"".join(chips)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <div style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #1f6b43; border-radius:12px; padding:12px 16px; margin-bottom:1.1rem; font-size:13px; color:#14532d; font-weight:600;">
            ✓ Tất cả sản phẩm trong danh mục đều đã có mã nội bộ và đơn giá vốn hợp lệ.
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown('<div class="miq-card">', unsafe_allow_html=True)
default_filter = st.session_state.pop("cost_focus_filter", "ALL")
filter_mode = st.radio(
    "Chế độ hiển thị danh mục:",
    ["ALL", "MISSING"],
    index=1 if default_filter == "MISSING" else 0,
    horizontal=True,
    format_func=lambda x: f"Tất cả sản phẩm ({n_total} SKU)" if x == "ALL" else f"⚠️ Chỉ hiển thị SKU thiếu giá vốn hoặc mã nội bộ ({len(missing_rows)} dòng)",
)

if n_unmapped > 0 and st.button("Tự động điền Mã nội bộ = Mã SKU cho các dòng đang trống"):
    base = base.copy()
    base.loc[base["Mã nội bộ"] == "", "Mã nội bộ"] = base["SKU"]
    st.session_state.cost_edit_base = base
    st.session_state.cost_ed_n = st.session_state.get("cost_ed_n", 0) + 1
    st.rerun()

view_df = missing_rows if filter_mode == "MISSING" else base

# Bảng hiển thị trực quan trạng thái màu đỏ/xanh trước khi chỉnh sửa
status_df = view_df.copy()
def _row_status(row):
    miss_c = pd.isna(row["Giá vốn/đơn vị"])
    miss_i = str(row["Mã nội bộ"]).strip() == ""
    if miss_c and miss_i:
        return "🔴 Thiếu giá vốn & mã nội bộ"
    if miss_c:
        return "🔴 Thiếu đơn giá vốn"
    if miss_i:
        return "🟠 Thiếu mã nội bộ"
    return "🟢 Đã sẵn sàng"

status_df.insert(0, "Trạng thái", status_df.apply(_row_status, axis=1))

def _highlight_missing(row):
    is_err = "🔴" in str(row["Trạng thái"]) or "🟠" in str(row["Trạng thái"])
    return ["background-color: #fef2f2; color: #991b1b; font-weight: 600;" if is_err else "" for _ in row]

st.caption("Bảng đối soát trạng thái dữ liệu (các dòng thiếu thông tin được tô đỏ):")
st.dataframe(
    status_df.style.apply(_highlight_missing, axis=1).format({"Giá vốn/đơn vị": lambda v: "CHƯA NHẬP" if pd.isna(v) else f"{v:,.0f}"}),
    hide_index=True,
    use_container_width=True,
)

st.caption("Bảng nhập liệu trực tiếp (nhấp đúp vào ô Giá vốn/đơn vị hoặc Mã nội bộ để chỉnh sửa):")
ed = st.data_editor(
    view_df,
    hide_index=True,
    use_container_width=True,
    disabled=["Nền tảng", "Shop", "SKU"],
    key=f"cost_ed_{filter_mode}_{st.session_state.get('cost_ed_n', 0)}",
    column_config={
        "Giá vốn/đơn vị": st.column_config.NumberColumn(min_value=0, format="%.0f", help="Nhập đơn giá vốn của 1 đơn vị sản phẩm"),
        "Hiệu lực từ": st.column_config.DateColumn(),
    },
)

if st.button("Lưu thay đổi danh mục", type="primary"):
    manual = {k: b for bid, k, b in ws.facts("cost", active_only=False) if bid == MANUAL_ID}
    n = 0
    orig_idx = orig.set_index(["Nền tảng", "Shop", "SKU"])
    for _, new in ed.iterrows():
        iid = str(new["Mã nội bộ"] or "").strip()
        if not iid:
            continue
        old = orig_idx.loc[(new["Nền tảng"], new["Shop"], new["SKU"])]
        same = all((new[k] == old[k]) or (pd.isna(new[k]) and pd.isna(old[k])) for k in ("Mã nội bộ", "Giá vốn/đơn vị", "Tiền tệ", "Hiệu lực từ", "Tên"))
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
        dict(id=MANUAL_ID, shop="*", platform="*", family="CO-01", role="COST_CATALOG", file_name="Nhập tay", file_hash="manual", n_rows=len(manual)),
        [("cost", k, v) for k, v in manual.items()],
    )
    st.toast(f"Đã lưu {n} cập nhật giá vốn")
    st.rerun()
st.markdown("</div>", unsafe_allow_html=True)
'''
Path("views/cost.py").write_text(cost_code, encoding="utf-8")
print("ALL_UPDATED_SUCCESSFULLY")
