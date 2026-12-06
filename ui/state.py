import os
from pathlib import Path
import streamlit as st
from marginiq.engine import Engine
from marginiq.store import Workspace


def home_dir() -> Path:
    return Path(os.environ.get("MARGINIQ_HOME", "marginiq_data"))


def workspace() -> Workspace:
    return Workspace(home_dir() / st.session_state.setdefault("ws_name", "main"))


def analysis():
    return Engine(workspace()).build()


def require_analysis():
    from ui.components import header, note
    a = analysis()
    if not a.results:
        header("Chưa có kết quả", "Cần hoàn tất dữ liệu trước", "Hoàn thành các mục còn thiếu ở trang Bắt đầu, sau đó quay lại.")
        for b in a.blockers:
            note(b)
        st.page_link("views/home.py", label="Mở trang Bắt đầu")
        st.stop()
    return a


def key_str(k):
    return "|".join(k)


def key_from(s):
    return tuple(s.split("|"))
