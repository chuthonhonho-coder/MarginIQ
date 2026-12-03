from pathlib import Path
import re

# 1. Tạo views/intro.py render toàn bộ giao diện Landing Page + Preloader + Nút "Khám phá ngay" nối thẳng st.switch_page("views/home.py")
intro_code = '''import streamlit as st
from pathlib import Path
import re

st.markdown(
    """
    <style>
    [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important;
    }
    .stApp {
        background-color: #fbfbfd !important;
    }
    .block-container {
        padding: 0 !important;
        max-width: 100% !important;
        margin: 0 !important;
    }
    /* Nút Streamlit native được biến hóa thành nút "Khám phá ngay" phát sáng nằm cố định ở góc phải Header */
    div[data-testid="stButton"] > button[kind="primary"] {
        position: fixed !important;
        top: 18px !important;
        right: 48px !important;
        z-index: 10000 !important;
        border-radius: 9999px !important;
        padding: 0.55rem 1.45rem !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-weight: 600 !important;
        font-size: 13.5px !important;
        letter-spacing: 0.01em !important;
        border: 1px solid rgba(56, 189, 248, 0.55) !important;
        background: linear-gradient(135deg, #123B68 0%, #1d5fa3 55%, #238D8A 100%) !important;
        color: #ffffff !important;
        box-shadow: 0 8px 24px -4px rgba(18, 59, 104, 0.48), 0 0 22px rgba(56, 189, 248, 0.42) !important;
        transition: all 0.25s ease !important;
    }
    div[data-testid="stButton"] > button[kind="primary"]:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 14px 30px -4px rgba(18, 59, 104, 0.6), 0 0 28px rgba(46, 139, 87, 0.5) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Nút bấm native Streamlit để chuyển thẳng sang http://localhost:8501/home
if st.button("Khám phá ngay →", type="primary", key="miq_enter_workspace_btn"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

# Đọc nội dung landing.html và hiển thị trực tiếp vào trang
raw_html = Path("landing.html").read_text(encoding="utf-8")
# Ẩn các nút HTML trùng lặp ở góc phải header để nhường đúng vị trí cho nút native Khám phá ngay
raw_html = re.sub(
    r'<!-- BÊN PHẢI: HIGHLIGHT SÁNG.*?</div>\s*</div>\s*</header>',
    '<!-- BÊN PHẢI: NÚT NATIVE STREAMLIT -->\n      <div class="w-44"></div>\n    </div>\n  </header>',
    raw_html,
    flags=re.DOTALL,
)
# Các nút CTA bên dưới tự cuộn mượt lên nút Khám phá ngay ở góc phải và nháy sáng thu hút
raw_html = re.sub(
    r'<a href="[^"]*" target="_top"([^>]*)>(.*?)</a>',
    r'<a href="#top" onclick="window.scrollTo({top:0,behavior:\'smooth\'}); return false;"\1>\2</a>',
    raw_html,
    flags=re.DOTALL,
)

st.html(raw_html)
'''

Path("views/intro.py").write_text(intro_code, encoding="utf-8")

# 2. Dọn sạch hook iframe cũ trong app.py và đưa views/intro.py vào st.navigation
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")

app_txt = re.sub(
    r'# === MARGINIQ LANDING PAGE & TRANSITION HOOK ===.*?# === END MARGINIQ LANDING PAGE HOOK ===\n*',
    '',
    app_txt,
    flags=re.DOTALL,
)

# Thêm hiệu ứng fade-in mượt cho các trang workspace
fade_css = '''@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}
.main .block-container {
    animation: fadeSlideIn 0.55s cubic-bezier(0.16, 1, 0.3, 1);
}'''
app_txt = re.sub(
    r'@keyframes fadeSlideIn \{.*?\.main \.block-container \{[^}]*\}',
    fade_css,
    app_txt,
    flags=re.DOTALL,
)

# Khai báo trang Giới thiệu (default=True khi chưa vào workspace) và đặt views/home.py làm trang chính của workspace
old_pages_block = '''pages = {
    "Không gian phân tích": [
        st.Page("views/home.py", title="Bắt đầu & Hướng dẫn", icon="🏠", default=True),'''

new_pages_block = '''_is_ws = st.session_state.get("in_workspace", False)
pages = {
    "Giới thiệu": [
        st.Page("views/intro.py", title="Trang giới thiệu", icon="✨", default=(not _is_ws)),
    ],
    "Không gian phân tích": [
        st.Page("views/home.py", title="Bắt đầu & Hướng dẫn", icon="🏠", default=_is_ws),'''

assert old_pages_block in app_txt, "Không tìm thấy khối pages trong app.py"
app_txt = app_txt.replace(old_pages_block, new_pages_block, 1)

# Cập nhật nút quay lại Trang giới thiệu ở cuối sidebar
old_back = '''    if st.button("← Trang giới thiệu MarginIQ", use_container_width=True):
        st.session_state["in_workspace"] = False
        st.query_params.clear()
        st.rerun()'''

new_back = '''    if st.button("← Trang giới thiệu MarginIQ", use_container_width=True):
        st.session_state["in_workspace"] = False
        st.switch_page("views/intro.py")'''

app_txt = app_txt.replace(old_back, new_back)

p_app.write_text(app_txt, encoding="utf-8")
print("DONE_NATIVE_INTRO_AND_HOME_ROUTE")
