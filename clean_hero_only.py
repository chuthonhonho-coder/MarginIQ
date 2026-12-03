from pathlib import Path
import re

# 1. Cập nhật landing.html: Xóa <header>, bỏ pt-20 trên <main> để Section 1 cân giữa màn hình
p_html = Path("landing.html")
html = p_html.read_text(encoding="utf-8")
html = re.sub(r'<!-- TOP MINIMAL EDITORIAL NAVIGATION.*?</header>', '', html, flags=re.DOTALL)
html = re.sub(r'<header\b.*?</header>', '', html, flags=re.DOTALL)
html = html.replace('<main class="w-full pt-20">', '<main class="w-full pt-4">')
p_html.write_text(html, encoding="utf-8")

# 2. Cập nhật views/intro.py: Giấu nút Streamlit khỏi tầm nhìn (1x1px), kích hoạt qua nút ở Section 1 & Section 7
intro_code = '''from pathlib import Path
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
    /* Giấu nút native khỏi góc màn hình — chỉ dùng làm cầu nối chuyển trang khi bấm nút ở Section 1 */
    div[data-testid="stButton"] {
        position: fixed !important;
        top: -200px !important;
        left: -200px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if st.button("EnterWorkspace", key="miq_enter_ws_bridge"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

raw_html = Path("landing.html").read_text(encoding="utf-8")
components.html(raw_html, height=900, scrolling=True)
'''
Path("views/intro.py").write_text(intro_code, encoding="utf-8")
print("CLEAN_NO_HEADER_HERO_CTA_READY")
