from pathlib import Path
import re

p_ov = Path("views/overview.py")
txt = p_ov.read_text(encoding="utf-8")

# Xóa CSS cũ nếu có
txt = re.sub(r'<style>.*?min-height:\s*285px.*?</style>', '', txt, flags=re.S)

anchor = "Phát Hiện Chẩn Đoán Ưu Tiên"
idx = txt.find(anchor)
assert idx != -1, "Không tìm thấy mục Phát Hiện Chẩn Đoán Ưu Tiên"

sub = txt[idx:]
# Bắt mọi kiểu gọi st.columns(...) sau tiêu đề Phát Hiện Chẩn Đoán Ưu Tiên
m_cols = re.search(r'(\n[ \t]*)([^\n]*st\.columns\([^\n]*\))', sub)
assert m_cols, "Không tìm thấy st.columns"

indent = m_cols.group(1).lstrip("\n")
start_pos = idx + m_cols.start()

# Tìm điểm kết thúc khối 3 thẻ (ngay trước phần phân cách hoặc section tiếp theo)
rest = txt[start_pos:]
m_end = re.search(r'\n' + indent + r'(?:st\.markdown\("---"|st\.divider\(\)|st\.markdown\("###|st\.subheader|st\.header)', rest)
end_pos = start_pos + m_end.start() if m_end else len(txt)

new_cards_block = f'''
{indent}st.markdown("""
{indent}<style>
{indent}.miq-diag-card {{
{indent}    background: #ffffff;
{indent}    border: 1px solid #e2e8f0;
{indent}    border-radius: 14px;
{indent}    padding: 18px 20px;
{indent}    height: 275px;
{indent}    display: flex;
{indent}    flex-direction: column;
{indent}    justify-content: space-between;
{indent}    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
{indent}    transition: border-color 0.15s ease, box-shadow 0.15s ease;
{indent}}}
{indent}.miq-diag-card:hover {{
{indent}    border-color: #cbd5e1;
{indent}    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
{indent}}}
{indent}.miq-diag-desc {{
{indent}    font-size: 12.5px;
{indent}    color: #475569;
{indent}    line-height: 1.5;
{indent}    display: -webkit-box;
{indent}    -webkit-line-clamp: 3;
{indent}    -webkit-box-orient: vertical;
{indent}    overflow: hidden;
{indent}}}
{indent}.miq-diag-act {{
{indent}    font-size: 12px;
{indent}    color: #334155;
{indent}    line-height: 1.45;
{indent}    padding-top: 9px;
{indent}    border-top: 1px dashed #e2e8f0;
{indent}    display: -webkit-box;
{indent}    -webkit-line-clamp: 2;
{indent}    -webkit-box-orient: vertical;
{indent}    overflow: hidden;
{indent}}}
{indent}.miq-diag-link {{
{indent}    display: block;
{indent}    text-align: right;
{indent}    font-size: 12.5px;
{indent}    font-weight: 600;
{indent}    color: #b83a48 !important;
{indent}    text-decoration: none !important;
{indent}    margin-top: 8px;
{indent}}}
{indent}.miq-diag-link:hover {{
{indent}    color: #8f2431 !important;
{indent}    text-decoration: underline !important;
{indent}}}
{indent}</style>
{indent}""", unsafe_allow_html=True)

{indent}_seen_names = set()
{indent}_cards_data = []
{indent}for _f in sorted(a.diag.findings, key=lambda x: (0 if getattr(x, "rule_id", "") == "R01" else 1)):
{indent}    _sk = getattr(_f, "sku_key", None)
{indent}    _res = res_map.get(_sk) if _sk else None
{indent}    _nm = getattr(_res, "sku_name", None) or str(_sk or "Sản phẩm")
{indent}    if _nm in _seen_names:
{indent}        continue
{indent}    _seen_names.add(_nm)
{indent}    _cnt = sum(1 for x in a.diag.findings if getattr(x, "rule_id", "") == getattr(_f, "rule_id", ""))
{indent}    _cards_data.append((_f, _res, _nm, _cnt))
{indent}    if len(_cards_data) == 3:
{indent}        break

{indent}cols = st.columns(3)
{indent}for idx_c, (_f, _res, _nm, _cnt) in enumerate(_cards_data):
{indent}    with cols[idx_c]:
{indent}        is_loss = getattr(_f, "rule_id", "") == "R01"
{indent}        badge_bg = "#fde8ea" if is_loss else "#fef3c7"
{indent}        badge_fg = "#b83a48" if is_loss else "#b45309"
{indent}        act_clean = (getattr(_f, "suggested_action", "") or "").split("Ưu tiên 2")[0].strip()
{indent}        interp_clean = getattr(_f, "interpretation", "") or ""
{indent}        sk_param = str(getattr(_f, "sku_key", "") or "")
{indent}        href = f"?nav=sku&sku={{sk_param}}"
{indent}        st.markdown(f"""
{indent}        <div class="miq-diag-card">
{indent}            <div>
{indent}                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
{indent}                    <span style="background:{{badge_bg}}; color:{{badge_fg}}; font-size:11px; font-weight:600; padding:3px 9px; border-radius:999px;">{{_cnt}} SKU bị ảnh hưởng</span>
{indent}                    <span style="font-size:12px; font-weight:600; color:#1e293b;">{{_nm}}</span>
{indent}                </div>
{indent}                <div style="font-size:15px; font-weight:700; color:#0f172a; line-height:1.35; margin-bottom:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{{_f.issue}}</div>
{indent}                <div class="miq-diag-desc">{{interp_clean}}</div>
{indent}            </div>
{indent}            <div>
{indent}                <div class="miq-diag-act">💡 {{act_clean}}</div>
{indent}                <a class="miq-diag-link" href="{{href}}" target="_self">Xem chi tiết &rarr;</a>
{indent}            </div>
{indent}        </div>
{indent}        """, unsafe_allow_html=True)
'''

txt = txt[:start_pos] + new_cards_block + "\n" + txt[end_pos:]
p_ov.write_text(txt, encoding="utf-8")

p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")
if 'st.query_params.get("nav") == "sku"' not in app_txt:
    hook = '''if st.query_params.get("nav") == "sku":
    _q_sku = st.query_params.get("sku", "")
    if _q_sku:
        st.session_state["selected_sku"] = _q_sku
        st.session_state["sku_select"] = _q_sku
    st.query_params.clear()
    st.switch_page("views/sku.py")
'''
    app_txt = app_txt.replace("pg.run()", hook + "\npg.run()")
    p_app.write_text(app_txt, encoding="utf-8")

print("DONE_EDITORIAL_CARDS")
