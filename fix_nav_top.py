from pathlib import Path
import re

# 1. Cập nhật hàm triggerEnterWorkspace() trong landing.html dùng window.top.location.href
p_html = Path("landing.html")
html = p_html.read_text(encoding="utf-8")

new_trigger = """function triggerEnterWorkspace() {
      let base = "http://localhost:8501";
      try {
        if (document.referrer) {
          const u = new URL(document.referrer);
          base = u.origin;
        }
      } catch (e) {}
      const targetUrl = base + "/home?workspace=1";
      try {
        window.top.location.href = targetUrl;
      } catch (err) {
        window.open(targetUrl, "_top");
      }
    }"""

html = re.sub(
    r"function triggerEnterWorkspace\(\)\s*\{.*?\n\s*\}",
    new_trigger,
    html,
    count=1,
    flags=re.DOTALL,
)
p_html.write_text(html, encoding="utf-8")

# 2. Đảm bảo app.py tự nhận diện ?workspace=1 để mở thẳng views/home.py mà không quay lại intro
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")
if 'query_params.get("workspace")' not in app_txt:
    app_txt = app_txt.replace(
        '_is_ws = st.session_state.get("in_workspace", False)',
        'if st.query_params.get("workspace") == "1":\n    st.session_state["in_workspace"] = True\n_is_ws = st.session_state.get("in_workspace", False)',
    )
    p_app.write_text(app_txt, encoding="utf-8")

print("FIXED_TOP_NAVIGATION_SUCCESSFULLY")
