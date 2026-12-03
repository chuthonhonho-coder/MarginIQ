import streamlit as st
from ui.state import analysis, workspace

st.set_page_config(
    page_title="MarginIQ · Profitability Intelligence",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #0f172a;
}
h1, h2, h3 {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
}
.stApp {
    background-color: #fafbfc;
}
section[data-testid="stSidebar"] {
    background-color: #fcfdfe !important;
    border-right: 1px solid rgba(226, 232, 240, 0.85) !important;
}
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2.5rem !important;
    padding-left: 2.2rem !important;
    padding-right: 2.2rem !important;
    max-width: 96% !important;
}
.miq-card:empty, div.miq-card:empty { display: none !important; margin: 0 !important; padding: 0 !important; border: none !important; }
.miq-card {
    background: #ffffff;
    border: 1px solid #eaedf1;
    border-radius: 12px;
    padding: 1.25rem 1.4rem;
    height: 100%;
    transition: border-color 0.2s ease;
}
.miq-card:hover {
    border-color: #cbd5e1;
}
.miq-eyebrow {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #64748b;
}
.miq-kpi-val {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.2;
    margin: 0.35rem 0 0.25rem 0;
}
.miq-sub {
    font-size: 12px;
    color: #64748b;
}
.miq-foot {
    margin-top: 0.85rem;
    padding-top: 0.65rem;
    border-top: 1px solid #f1f5f9;
    font-size: 12px;
    color: #475569;
}
.miq-badge-ok {
    display: inline-block;
    background: #ecfdf5;
    color: #065f46;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-warn {
    display: inline-block;
    background: #fffbeb;
    color: #92400e;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-err {
    display: inline-block;
    background: #fef2f2;
    color: #991b1b;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-muted {
    display: inline-block;
    background: #f1f5f9;
    color: #475569;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}
.main .block-container {
    animation: fadeSlideIn 0.55s cubic-bezier(0.16, 1, 0.3, 1);
}
.miq-field-error {
    border-left: 3px solid #dc2626;
    background: #fef2f2;
    padding: 6px 10px;
    border-radius: 6px;
    color: #991b1b;
    font-size: 12px;
    margin-top: 4px;
    margin-bottom: 8px;
}
@keyframes breathLive {
    0%, 100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.45); }
    50%      { box-shadow: 0 0 0 5px rgba(16, 185, 129, 0); }
}
.miq-live-dot {
    animation: breathLive 2.4s infinite cubic-bezier(0.4, 0, 0.6, 1);
}

/* Floating Pill Dropdown (st.selectbox) */
div[data-testid="stSelectbox"] label p {
    font-size: 11.5px !important;
    font-weight: 600 !important;
    color: #475569 !important;
}
div[data-testid="stSelectbox"] > div > div {
    background-color: rgba(255, 255, 255, 0.94) !important;
    border: 1px solid rgba(226, 232, 240, 0.9) !important;
    border-radius: 12px !important;
    padding: 3px 10px !important;
    min-height: 42px !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
}
div[data-testid="stSelectbox"] > div > div:hover {
    background-color: #ffffff !important;
    border-color: #6ee7b7 !important;
    box-shadow: 0 4px 12px rgba(16, 185, 129, 0.08) !important;
}
div[data-testid="stSelectbox"] > div > div:focus-within {
    border-color: #1f6b43 !important;
    box-shadow: 0 0 0 3px rgba(31, 107, 67, 0.12) !important;
}
div[data-testid="stSelectbox"] span {
    font-family: 'Inter', 'Plus Jakarta Sans', sans-serif !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    color: #0f172a !important;
}
ul[data-testid="stSelectboxVirtualDropdown"],
div[data-baseweb="popover"] > div {
    border-radius: 12px !important;
    border: 1px solid #e2e8f0 !important;
    box-shadow: 0 10px 25px -5px rgba(15, 23, 42, 0.08) !important;
}
ul[data-testid="stSelectboxVirtualDropdown"] li {
    border-radius: 8px !important;
    font-size: 13px !important;
    margin: 2px 4px !important;
    transition: background-color 0.15s ease !important;
}
ul[data-testid="stSelectboxVirtualDropdown"] li:hover {
    background-color: #ecf8f1 !important;
    color: #1f6b43 !important;
}

/* Ô tìm kiếm đồng bộ bo góc 12px */
div[data-testid="stTextInput"] > div > div {
    background-color: rgba(255, 255, 255, 0.94) !important;
    border: 1px solid rgba(226, 232, 240, 0.9) !important;
    border-radius: 12px !important;
    min-height: 42px !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
}
div[data-testid="stTextInput"] > div > div:hover {
    border-color: #cbd5e1 !important;
    background-color: #ffffff !important;
}
div[data-testid="stTextInput"] > div > div:focus-within {
    border-color: #1f6b43 !important;
    box-shadow: 0 0 0 3px rgba(31, 107, 67, 0.12) !important;
}

/* === CUSTOM FIXED SIDEBAR NAVIGATION (KHÔNG NHẢY BỐ CỤC, CÓ ICON, ĐỒNG BỘ #2E8B57) === */
section[data-testid="stSidebar"] {
    min-width: 276px !important;
    max-width: 276px !important;
    background-color: #fbfcfd !important;
    border-right: 1px solid #e2e8f0 !important;
}
section[data-testid="stSidebar"] > div:first-child {
    padding: 1.1rem 0.95rem 1.25rem 0.95rem !important;
}
section[data-testid="stSidebar"] * {
    scrollbar-width: none !important;
    -ms-overflow-style: none !important;
}
section[data-testid="stSidebar"] *::-webkit-scrollbar {
    display: none !important;
    width: 0 !important;
    height: 0 !important;
}
/* Ẩn hoàn toàn nav mặc định nếu còn sót */
[data-testid="stSidebarNav"] {
    display: none !important;
}
/* Nhãn phân nhóm trong Sidebar */
.miq-nav-group {
    font-size: 10.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.07em !important;
    text-transform: uppercase !important;
    color: #94a3b8 !important;
    padding: 12px 10px 4px 10px !important;
    margin: 0 !important;
    white-space: nowrap !important;
}
/* Từng mục st.page_link */
section[data-testid="stSidebar"] [data-testid="stPageLink"] {
    margin: 1px 0 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    display: flex !important;
    align-items: center !important;
    gap: 9px !important;
    padding: 7px 11px !important;
    border-radius: 9px !important;
    border-left: 3px solid transparent !important;
    text-decoration: none !important;
    background: transparent !important;
    transition: background-color 0.16s ease, border-color 0.16s ease, color 0.16s ease !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background-color: #f1f5f9 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a p {
    font-size: 13.5px !important;
    font-weight: 500 !important;
    color: #334155 !important;
    margin: 0 !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a span[data-testid="stIconMaterial"] {
    font-size: 18px !important;
    color: #64748b !important;
    flex-shrink: 0 !important;
}
/* Trạng thái trang đang chọn (Active) — Nổi bật rõ nét khi thuyết trình demo */
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"],
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.miq-active-marker) + div[data-testid="stElementContainer"] [data-testid="stPageLink"] a {
    background: linear-gradient(90deg, #dff3e8 0%, #edf8f2 100%) !important;
    border: 1px solid #9ad8b8 !important;
    border-left: 4px solid #2E8B57 !important;
    box-shadow: 0 2px 8px rgba(46, 139, 87, 0.12) !important;
    position: relative !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]::after,
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.miq-active-marker) + div[data-testid="stElementContainer"] [data-testid="stPageLink"] a::after {
    content: "" !important;
    width: 7px !important;
    height: 7px !important;
    border-radius: 999px !important;
    background-color: #2E8B57 !important;
    margin-left: auto !important;
    flex-shrink: 0 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] p,
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.miq-active-marker) + div[data-testid="stElementContainer"] [data-testid="stPageLink"] a p {
    color: #14532d !important;
    font-weight: 700 !important;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] span[data-testid="stIconMaterial"],
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.miq-active-marker) + div[data-testid="stElementContainer"] [data-testid="stPageLink"] a span[data-testid="stIconMaterial"] {
    color: #2E8B57 !important;
}
div[data-testid="stElementContainer"]:has(.miq-active-marker) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
}

/* Nâng cỡ chữ tổng thể */
html, body, [class*="css"] {
    font-size: 15px !important;
}
.main .block-container {
    max-width: 97% !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}
.miq-eyebrow {
    font-size: 12.5px !important;
}
.miq-kpi-val {
    font-size: 28px !important;
}
.miq-sub, .miq-foot {
    font-size: 13.5px !important;
}
.miq-badge-ok, .miq-badge-warn, .miq-badge-err, .miq-badge-muted {
    font-size: 12px !important;
    padding: 3px 9px !important;
}
div[data-testid="stCaptionContainer"] p,
.stCaption {
    font-size: 13.5px !important;
}
div[data-testid="stSelectbox"] span,
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input {
    font-size: 14px !important;
}
button[kind="primary"], button[kind="secondary"], .stButton button {
    font-size: 14px !important;
    min-height: 40px !important;
    border-radius: 10px !important;
}
[data-testid="stDataFrame"] *,
[data-testid="stDataEditor"] * {
    font-size: 14px !important;
}

/* === GLOBAL EQUAL-HEIGHT CARDS & CONTAINERS ACROSS ALL PAGES === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    box-sizing: border-box !important;
}
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
}


/* === STRICT MAX-HEIGHT ROW SYNC ACROSS ALL PAGES === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    margin-bottom: 0 !important;
    box-sizing: border-box !important;
}


/* === STRICT EQUAL-HEIGHT ROW SYNC (KPI CARDS + CHARTS + TABLES) === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stDataFrame"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card,
div[data-testid="stHorizontalBlock"] .miq-chart-box {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    margin-bottom: 0 !important;
    box-sizing: border-box !important;
}


/* === STYLING CHO THÔNG BÁO TRẠNG THÁI CHƯA CÓ DỮ LIỆU & CẢNH BÁO LẺ TOÀN APP === */
/* 1. Khối chặn require_analysis() trên tất cả các trang (nhận diện chính xác qua stPageLink trực tiếp) */
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]),
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) {
    max-width: 680px !important;
    margin: 2.2rem auto !important;
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    border-left: 4px solid #D69E2E !important;
    border-radius: 14px !important;
    padding: 1.75rem 2rem !important;
    box-shadow: 0 10px 28px -10px rgba(38, 50, 56, 0.09) !important;
}

/* Tiêu đề chính của khối chặn ("Cần hoàn tất dữ liệu trước") */
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) > div[data-testid="stMarkdown"]:first-of-type p,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) > div[data-testid="stElementContainer"]:first-of-type p {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    font-size: 19px !important;
    font-weight: 700 !important;
    color: #263238 !important;
    margin-bottom: 0.25rem !important;
}

/* Dòng hướng dẫn phụ ("Hoàn thành các mục còn thiếu...") */
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) > div[data-testid="stMarkdown"]:nth-of-type(2) p,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) > div[data-testid="stElementContainer"]:nth-of-type(2) p {
    font-size: 14px !important;
    color: #64748b !important;
    padding-bottom: 0.75rem !important;
    border-bottom: 1px dashed #e2e8f0 !important;
    margin-bottom: 0.45rem !important;
}

/* Các dòng liệt kê thiếu dữ liệu bên dưới */
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) > div[data-testid="stMarkdown"]:nth-of-type(n+3) p,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) > div[data-testid="stElementContainer"]:nth-of-type(n+3):not(:has([data-testid="stPageLink"])) p {
    font-size: 13.5px !important;
    color: #334155 !important;
    background: #fffbeb !important;
    border: 1px solid #fde68a !important;
    border-radius: 8px !important;
    padding: 8px 12px !important;
    margin: 4px 0 !important;
}

/* Nút "Mở trang Bắt đầu" */
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) [data-testid="stPageLink"] a,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) [data-testid="stPageLink"] a {
    margin-top: 0.75rem !important;
    background-color: #2E8B57 !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.55rem 1.3rem !important;
    font-weight: 600 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    box-shadow: 0 4px 12px rgba(46, 139, 87, 0.22) !important;
    transition: background-color 0.2s ease, transform 0.15s ease !important;
}
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) [data-testid="stPageLink"] a:hover,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) [data-testid="stPageLink"] a:hover {
    background-color: #1f6b43 !important;
    transform: translateY(-1px) !important;
}
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stPageLink"]) [data-testid="stPageLink"] a *,
.main div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] [data-testid="stPageLink"]) [data-testid="stPageLink"] a * {
    color: #ffffff !important;
}

/* 2. Đồng bộ giao diện cho các hộp thông báo lẻ (st.info / st.warning / st.error) trong từng trang */
.main div[data-testid="stAlert"] {
    border-radius: 12px !important;
    border: 1px solid #e2e8f0 !important;
    padding: 0.9rem 1.15rem !important;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03) !important;
}

</style>
""",
    unsafe_allow_html=True,
)

ws = workspace()
a = analysis()

if st.query_params.get("workspace") == "1":
    st.session_state["in_workspace"] = True
_is_ws = st.session_state.get("in_workspace", False)

# Khai báo các trang với Material Icon sắc nét
p_home = st.Page("views/home.py", title="Bắt đầu & Hướng dẫn", icon=":material/home:", default=_is_ws)
p_data = st.Page("views/data.py", title="Nạp & Ánh xạ báo cáo", icon=":material/upload_file:")
p_cost = st.Page("views/cost.py", title="Danh mục & Giá vốn", icon=":material/inventory_2:")
p_sett = st.Page("views/settings.py", title="Ngưỡng & Phạm vi tính", icon=":material/tune:")

p_over = st.Page("views/overview.py", title="Tổng quan & Đối chiếu Sàn", icon=":material/monitoring:")
p_skus = st.Page("views/skus.py", title="Danh mục & Cảnh báo SKU", icon=":material/format_list_bulleted:")
p_detl = st.Page("views/detail.py", title="Chẩn đoán chi tiết SKU", icon=":material/troubleshoot:")
p_issu = st.Page("views/issues.py", title="Tổng hợp sản phẩm lỗi", url_path="issues")

p_scen = st.Page("views/scenario.py", title="Độ nhạy biên lợi nhuận", icon=":material/sliders:", url_path="scenario")
p_port = st.Page("views/portfolio.py", title="Chiến lược & Danh mục", icon=":material/grid_view:", url_path="portfolio")
p_revi = st.Page("views/review.py", title="Rà soát & Kiểm toán", icon=":material/fact_check:", url_path="review")

p_intr = st.Page("views/intro.py", title="Trang giới thiệu", url_path="intro", default=(not _is_ws))

pg = st.navigation(
    [p_home, p_data, p_cost, p_sett, p_over, p_skus, p_detl, p_issu, p_scen, p_port, p_revi, p_intr],
    position="hidden",
)

_q_sku = st.query_params.get("sku", "")
if _q_sku:
    st.session_state["sku"] = _q_sku
    st.session_state["in_workspace"] = True
    if st.query_params.get("nav") == "sku":
        st.query_params["nav"] = "done"
        st.switch_page("views/detail.py")

with st.sidebar:
    # A. Thương hiệu ở đỉnh Sidebar
    st.markdown(
        """
        <div style="display:flex; align-items:center; justify-content:space-between; padding:2px 4px 12px 4px; border-bottom:1px solid #e2e8f0; margin-bottom:10px;">
            <div style="display:flex; align-items:center; gap:9px;">
                <div style="width:28px; height:28px; border-radius:8px; background:#2E8B57; color:#ffffff; font-family:'Plus Jakarta Sans',sans-serif; font-weight:800; font-size:14px; display:flex; align-items:center; justify-content:center;">M</div>
                <div>
                    <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:16px; font-weight:800; color:#263238; line-height:1.1;">MarginIQ</div>
                    <div style="font-size:11px; color:#64748b; margin-top:1px;">Profitability DSS</div>
                </div>
            </div>
            <span style="font-size:10px; font-weight:700; color:#1f6b43; background:#ecfdf5; border:1px solid #a7f3d0; padding:2px 7px; border-radius:6px;">v1.4</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # B. Thẻ Kỳ phân tích (có icon lịch rõ ràng, không còn ô vuông trống)
    n_batches = len([b for b in ws.list_batches() if b["active"]])
    n_skus = len(a.results)
    if a.period:
        st.markdown(
            f"""
            <div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:10px; padding:9px 11px; margin-bottom:6px; display:flex; align-items:center; gap:10px;">
                <div style="position:relative; width:30px; height:30px; border-radius:8px; background:#ecfdf5; color:#2E8B57; display:flex; align-items:center; justify-content:center; flex-shrink:0;">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>
                    <span class="miq-live-dot" style="position:absolute; top:-2px; right:-2px; width:7px; height:7px; border-radius:999px; background:#2E8B57;"></span>
                </div>
                <div style="min-width:0; flex:1;">
                    <div style="font-size:11.5px; font-weight:700; color:#263238; line-height:1.2;">{a.period.start.strftime('%d/%m/%Y')} – {a.period.end.strftime('%d/%m/%Y')}</div>
                    <div style="font-size:11px; color:#2E8B57; font-weight:600; margin-top:2px;">{n_skus} SKU · {n_batches} nguồn dữ liệu</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # C. 3 Phân khu điều hướng cố định + Highlight xanh lá rõ nét cho trang đang mở
    def _nav_item(page_obj):
        if pg == page_obj:
            st.markdown('<span class="miq-active-marker"></span>', unsafe_allow_html=True)
        st.page_link(page_obj)

    st.markdown('<div class="miq-nav-group">1 · Chuẩn bị dữ liệu</div>', unsafe_allow_html=True)
    _nav_item(p_home)
    _nav_item(p_data)
    _nav_item(p_cost)
    _nav_item(p_sett)

    st.markdown('<div class="miq-nav-group">2 · Phân tích &amp; Chẩn đoán</div>', unsafe_allow_html=True)
    _nav_item(p_over)
    _nav_item(p_skus)
    _nav_item(p_detl)

    st.markdown('<div class="miq-nav-group">3 · Hoạch định &amp; Kiểm toán</div>', unsafe_allow_html=True)
    _nav_item(p_scen)
    _nav_item(p_port)
    _nav_item(p_revi)

    st.markdown("<div style='height:12px; border-top:1px solid #e2e8f0; margin-top:12px;'></div>", unsafe_allow_html=True)
    if st.button("← Trang giới thiệu MarginIQ", use_container_width=True):
        st.session_state["in_workspace"] = False
        st.switch_page("views/intro.py")

pg.run()
