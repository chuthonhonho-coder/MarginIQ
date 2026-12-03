from pathlib import Path
import re

# ==============================================================================
# 1. SỬA LANDING.HTML: Xóa nút HTML thứ 2 ở Header & chuẩn hóa thanh cuộn mảnh 6px
# ==============================================================================
p_html = Path("landing.html")
html = p_html.read_text(encoding="utf-8")

# Xóa nút HTML trùng ở góc phải Header (nhường chỗ duy nhất cho 1 nút native)
html = re.sub(
    r'<!-- BÊN PHẢI: HIGHLIGHT SÁNG.*?</div>\s*</div>\s*</header>',
    '<!-- BÊN PHẢI: CHỖ TRỐNG CHO 1 NÚT DUY NHẤT -->\n      <div style="width:185px;"></div>\n    </div>\n  </header>',
    html,
    flags=re.DOTALL,
)
# Phòng trường hợp comment hơi khác trong bản landing.html đang lưu
html = re.sub(
    r'<div class="flex items-center gap-4">\s*<a[^>]*>.*?Khám phá ngay.*?</a>\s*</div>\s*</div>\s*</header>',
    '<div style="width:185px;"></div>\n    </div>\n  </header>',
    html,
    flags=re.DOTALL,
)

# Nút CTA ở Hero & Footer cuộn mượt lên góc phải và nháy sáng
html = re.sub(
    r'<a([^>]*?)href="[^"]*"([^>]*)>(\s*<span>Khám phá[^<]*</span>.*?)</a>',
    r'<a\1href="#top" onclick="window.scrollTo({top:0,behavior:\'smooth\'}); return false;"\2>\3</a>',
    html,
    flags=re.DOTALL,
)

# Thanh cuộn dọc mảnh 6px duy nhất, triệt tiêu thanh cuộn ngang
slim_scroll_css = """
    html, body {
      max-width: 100vw !important;
      overflow-x: hidden !important;
    }
    ::-webkit-scrollbar {
      width: 6px;
      height: 0px;
    }
    ::-webkit-scrollbar-track {
      background: #f1f5f9;
    }
    ::-webkit-scrollbar-thumb {
      background: #94a3b8;
      border-radius: 999px;
    }
    ::-webkit-scrollbar-thumb:hover {
      background: #123B68;
    }
"""
html = html.replace("</style>", slim_scroll_css + "\n  </style>", 1)
p_html.write_text(html, encoding="utf-8")

# ==============================================================================
# 2. SỬA VIEWS/INTRO.PY: Ẩn nút trong lúc Preloader chạy & khóa 2 lớp thanh cuộn
# ==============================================================================
intro_code = '''import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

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

    /* Nút Khám phá ngay duy nhất: Ẩn suốt lúc Preloader chạy, chỉ hiện mượt sau 1.45s */
    @keyframes revealExploreBtn {
        0%, 85% { opacity: 0; pointer-events: none; transform: translateY(-6px); }
        100%    { opacity: 1; pointer-events: auto; transform: translateY(0); }
    }
    div[data-testid="stButton"] {
        position: fixed !important;
        top: 20px !important;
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
components.html(raw_html, height=900, scrolling=True)
'''
Path("views/intro.py").write_text(intro_code, encoding="utf-8")

# ==============================================================================
# 3. NÂNG CẤP VIEWS/COST.PY: Bố cục 3 thẻ KPI ngang + Highlight đỏ nổi bật SKU lỗi
# ==============================================================================
p_cost = Path("views/cost.py")
cost_txt = p_cost.read_text(encoding="utf-8")
print("--- CURRENT COST.PY ---")
print(cost_txt)
