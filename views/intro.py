import re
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

    /* Ẩn lúc Preloader chạy (1.5s), sau đó neo chặt ở góc trên bên trái */
    @keyframes revealCornerLeft {
        0%, 88% { opacity: 0; pointer-events: none; transform: translateY(-8px); }
        100%    { opacity: 1; pointer-events: auto; transform: translateY(0); }
    }
    div[data-testid="stElementContainer"]:has(button),
    div.stButton {
        position: fixed !important;
        top: 24px !important;
        left: 32px !important;
        right: auto !important;
        bottom: auto !important;
        width: fit-content !important;
        max-width: fit-content !important;
        margin: 0 !important;
        padding: 0 !important;
        transform: none !important;
        z-index: 9999 !important;
        animation: revealCornerLeft 1.65s ease forwards !important;
    }
    div[data-testid="stButton"] {
        position: static !important;
        transform: none !important;
        width: auto !important;
        animation: none !important;
    }

    /* Hiệu ứng nút Slice (Uiverse.io by nikk7007) */
    .stButton button {
        --c1: #ffffff;
        --c2: #1f6b43;
        --size-letter: 14px;
        width: auto !important;
        min-height: unset !important;
        padding: 0.58em 1.35em !important;
        font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
        font-size: var(--size-letter) !important;
        background: rgba(251, 251, 253, 0.9) !important;
        backdrop-filter: blur(8px) !important;
        border: 2.5px solid #2E8B57 !important;
        border-radius: 0.35em !important;
        cursor: pointer !important;
        overflow: hidden !important;
        position: relative !important;
        box-shadow: 0 4px 14px rgba(46, 139, 87, 0.18) !important;
        transition: all 300ms cubic-bezier(0.83, 0, 0.17, 1) !important;
    }
    .stButton button * {
        font-weight: 700 !important;
        color: #2E8B57 !important;
        position: relative !important;
        z-index: 2 !important;
        margin: 0 !important;
        transition: color 700ms cubic-bezier(0.83, 0, 0.17, 1) !important;
    }
    .stButton button::after {
        content: "" !important;
        display: block !important;
        width: 0 !important;
        height: 420% !important;
        position: absolute !important;
        top: 50% !important;
        left: 50% !important;
        transform: translate(-50%, -50%) rotate(30deg) !important;
        background-color: #2E8B57 !important;
        z-index: 1 !important;
        pointer-events: none !important;
        transition: width 900ms cubic-bezier(0.83, 0, 0.17, 1) !important;
    }
    .stButton button:hover * {
        color: var(--c1) !important;
    }
    .stButton button:hover::after {
        width: 150% !important;
    }
    .stButton button:active {
        transform: scale(0.98) !important;
        filter: brightness(0.92) !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if st.button("Khám phá không gian phân tích ↗", type="primary", key="miq_enter_ws_direct"):
    st.session_state["in_workspace"] = True
    st.switch_page("views/home.py")

raw_html = Path("landing.html").read_text(encoding="utf-8")

raw_html = re.sub(
    r'<(?:button|a)[^>]*class="[^"]*btn-explore-glow[^"]*"[^>]*>.*?</(?:button|a)>',
    '',
    raw_html,
    flags=re.DOTALL,
)

components.html(raw_html, height=900, scrolling=True)