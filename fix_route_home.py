from pathlib import Path
import re

# 1. Cập nhật landing.html: Trỏ nút "Khám phá ngay" thẳng sang /home?workspace=1
p_html = Path("landing.html")
html = p_html.read_text(encoding="utf-8")

html = html.replace('href="/?workspace=1"', 'href="http://localhost:8501/home?workspace=1"')
html = html.replace('+ "/?workspace=1"', '+ "/home?workspace=1"')

p_html.write_text(html, encoding="utf-8")

# 2. Cập nhật app.py: Nhận diện cả đường dẫn /home lẫn ?workspace=1 để vào thẳng giao diện chính
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")

old_cond = 'if st.query_params.get("workspace") != "1" and not st.session_state.get("in_workspace", False):'
new_cond = '''_cur_path = ""
try:
    _cur_path = st.context.headers.get("X-Forwarded-Uri", "") or ""
except Exception:
    pass
if st.query_params.get("workspace") != "1" and "/home" not in _cur_path and not st.session_state.get("in_workspace", False):'''

if old_cond in app_txt:
    app_txt = app_txt.replace(old_cond, new_cond, 1)

p_app.write_text(app_txt, encoding="utf-8")
print("FIXED_ROUTE_TO_HOME")
