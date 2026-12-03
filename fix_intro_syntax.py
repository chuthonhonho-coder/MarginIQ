from pathlib import Path

intro_code = """import re
from pathlib import Path
import streamlit as st

st.markdown(
    '''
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
    ''',
    unsafe_allow_html=True,
)

if st.button("Khám phá ngay →", type="primary", key="miq_enter_workspace_btn"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

raw_html = Path("landing.html").read_text(encoding="utf-8")
raw_html = re.sub(
    r"<!-- BÊN PHẢI: HIGHLIGHT SÁNG.*?</div>\\s*</div>\\s*</header>",
    '<!-- BÊN PHẢI: NÚT NATIVE STREAMLIT -->\\n      <div class="w-44"></div>\\n    </div>\\n  </header>',
    raw_html,
    flags=re.DOTALL,
)
raw_html = re.sub(
    r'<a href="[^"]*" target="_top"([^>]*)>(.*?)</a>',
    r'<a href="#top" onclick="window.scrollTo({top:0,behavior:\\'smooth\\'}); return false;"\\1>\\2</a>',
    raw_html,
    flags=re.DOTALL,
)

st.html(raw_html)
"""

Path("views/intro.py").write_text(intro_code, encoding="utf-8")
print("FIXED_INTRO_PY_CLEAN")
