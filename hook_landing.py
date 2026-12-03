from pathlib import Path

p = Path("app.py")
txt = p.read_text(encoding="utf-8")

hook_marker = "# === MARGINIQ LANDING PAGE & TRANSITION HOOK ==="
if hook_marker not in txt:
    landing_hook = '''# === MARGINIQ LANDING PAGE & TRANSITION HOOK ===
import streamlit.components.v1 as _stc

if st.query_params.get("workspace") != "1" and not st.session_state.get("in_workspace", False):
    st.set_page_config(page_title="MarginIQ — Chẩn Đoán Lợi Nhuận Đa Kênh", layout="wide", initial_sidebar_state="collapsed")
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer { display: none !important; }
        .block-container { padding: 0 !important; max-width: 100% !important; margin: 0 !important; }
        iframe { border: none !important; display: block !important; width: 100vw !important; height: 100vh !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    _landing_html = Path("landing.html").read_text(encoding="utf-8")
    _stc.html(_landing_html, height=900, scrolling=True)
    st.stop()
else:
    st.session_state["in_workspace"] = True
    # Hiệu ứng mở màn mượt mà khi chuyển từ Landing Page sang Workspace chính
    st.markdown(
        """
        <style>
        @keyframes miqWorkspaceReveal {
            0% { opacity: 0; transform: translateY(14px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        .main .block-container {
            animation: miqWorkspaceReveal 0.65s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
# === END MARGINIQ LANDING PAGE HOOK ===
'''
    # Chèn ngay sau các lệnh import đầu file (hoặc ngay sau st.set_page_config nếu có)
    if "st.set_page_config(" in txt:
        idx = txt.find("st.set_page_config(")
        end_cfg = txt.find(")", idx) + 1
        txt = txt[:end_cfg] + "\n" + landing_hook + "\n" + txt[end_cfg:]
    else:
        lines = txt.splitlines()
        ins = 0
        for i, l in enumerate(lines):
            if l.startswith("import ") or l.startswith("from "):
                ins = i + 1
        lines.insert(ins, landing_hook)
        txt = "\n".join(lines)

    # Thêm nút nhỏ ở cuối sidebar để quay lại trang giới thiệu khi cần demo lại
    if "pg.run()" in txt:
        back_btn = '''
with st.sidebar:
    if st.button("← Trang giới thiệu MarginIQ", use_container_width=True):
        st.session_state["in_workspace"] = False
        st.query_params.clear()
        st.rerun()
pg.run()'''
        txt = txt.replace("pg.run()", back_btn)

    p.write_text(txt, encoding="utf-8")
    print("HOOKED_LANDING_TO_APP_PY")
