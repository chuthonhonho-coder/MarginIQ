from pathlib import Path
import re

# 1. Cập nhật app.py: Bắt tham số ?sku=... trên URL (kể cả khi đang ở /detail) và nạp đúng vào session_state["sku"]
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")

old_nav_hook = '''if st.query_params.get("nav") == "sku":
    _q_sku = st.query_params.get("sku", "")
    if _q_sku:
        st.session_state["sku"] = _q_sku
        st.session_state["sku_select"] = _q_sku
    st.query_params.clear()
    st.switch_page("views/detail.py")'''

new_nav_hook = '''_q_sku = st.query_params.get("sku", "")
if _q_sku:
    st.session_state["sku"] = _q_sku
    st.session_state["in_workspace"] = True
    if st.query_params.get("nav") == "sku":
        st.query_params["nav"] = "done"
        st.switch_page("views/detail.py")'''

if old_nav_hook in app_txt:
    app_txt = app_txt.replace(old_nav_hook, new_nav_hook, 1)
p_app.write_text(app_txt, encoding="utf-8")

# 2. Cập nhật views/overview.py (và các view khác): Trỏ link "Xem chi tiết" sang /detail?nav=sku&sku=...
for vf in Path("views").glob("*.py"):
    vtxt = vf.read_text(encoding="utf-8")
    orig = vtxt
    # Sửa href="/skus?nav=sku..." hoặc href="?nav=sku..." thành href="/detail?nav=sku..."
    vtxt = vtxt.replace('href="/skus?nav=sku', 'href="/detail?nav=sku')
    vtxt = vtxt.replace('href="skus?nav=sku', 'href="/detail?nav=sku')
    vtxt = vtxt.replace('href="?nav=sku', 'href="/detail?nav=sku')
    # Sửa st.switch_page("views/skus.py") nếu đi kèm gán session_state["sku"]
    vtxt = re.sub(
        r'(st\.session_state\[["\']sku["\']\]\s*=\s*[^\n]+\n\s*)st\.switch_page\(["\']views/skus\.py["\']\)',
        r'\1st.switch_page("views/detail.py")',
        vtxt,
    )
    if vtxt != orig:
        vf.write_text(vtxt, encoding="utf-8")
        print(f"UPDATED_LINK_IN: {vf}")

print("DONE_DIRECT_SKU_DETAIL_LINK")
