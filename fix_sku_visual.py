from pathlib import Path
import re

target_file = Path("views/skus.py")
txt = target_file.read_text(encoding="utf-8")

# 1. Chèn biểu đồ Waterfall ngay trên bảng Cấu Trúc Lợi Nhuận (Mục 2)
anchor_2 = "2. Cấu Trúc Lợi Nhuận & Các Yếu Tố Ảnh Hưởng"
if anchor_2 in txt and "miq-waterfall-box" not in txt:
    idx2 = txt.find(anchor_2)
    sub2 = txt[idx2:]
    m_tbl = re.search(r'\n([ \t]*)(?:st\.dataframe|st\.table|st\.markdown\("<table)', sub2)
    if m_tbl:
        ind = m_tbl.group(1)
        ins_pos = idx2 + m_tbl.start()
        waterfall_code = f'''
{ind}# Biểu đồ thác nước trực quan hóa dòng chảy từ Doanh thu đến Lợi nhuận ròng
{ind}_rev = float(getattr(r, "revenue", 0) or 0)
{ind}_cogs = float(getattr(r, "cogs", 0) or 0)
{ind}_prof = float(getattr(r, "scoped_profit", getattr(r, "profit", 0)) or 0)
{ind}_fees_dict = getattr(r, "fees_by_component", None) or getattr(r, "fee_breakdown", None) or {{}}
{ind}_steps = [("Doanh thu hợp lệ", _rev, "base")]
{ind}if _cogs > 0:
{ind}    _steps.append(("Giá vốn hàng bán", -_cogs, "neg"))
{ind}if isinstance(_fees_dict, dict) and _fees_dict:
{ind}    for _fk, _fv in _fees_dict.items():
{ind}        _val = float(_fv or 0)
{ind}        if _val != 0:
{ind}            _lbl = str(_fk).replace("commission_fee", "Phí hoa hồng sàn").replace("seller_shipping", "Phí vận chuyển").replace("service_fee", "Phí dịch vụ").replace("payment_fee", "Phí thanh toán")
{ind}            _steps.append((_lbl, -abs(_val), "neg"))
{ind}else:
{ind}    _tot_fee = max(0.0, _rev - _cogs - _prof)
{ind}    if _tot_fee > 0:
{ind}        _steps.append(("Tổng phí sàn & vận chuyển", -_tot_fee, "neg"))
{ind}_steps.append(("Lợi nhuận ròng", _prof, "end"))

{ind}_max_v = max([abs(_rev), abs(_prof), 1.0])
{ind}_run = 0.0
{ind}_cols_html = []
{ind}for _lbl, _val, _kind in _steps:
{ind}    if _kind == "base":
{ind}        _bot, _h = 0.0, abs(_val) / _max_v * 100
{ind}        _run = _val
{ind}        _bg = "#123B68"
{ind}        _txt_c = "#123B68"
{ind}        _val_s = f"+{{_val:,.0f}}đ".replace(",", ".")
{ind}    elif _kind == "end":
{ind}        _bot = 0.0
{ind}        _h = max(6.0, abs(_val) / _max_v * 100)
{ind}        _bg = "#2E8B57" if _val >= 0 else "#C43D4B"
{ind}        _txt_c = _bg
{ind}        _sign = "+" if _val > 0 else ("-" if _val < 0 else "")
{ind}        _val_s = f"{{_sign}}{{abs(_val):,.0f}}đ".replace(",", ".")
{ind}    else:
{ind}        _new_run = _run + _val
{ind}        _top_v = max(_run, _new_run, 0.0)
{ind}        _bot_v = max(min(_run, _new_run), 0.0)
{ind}        _bot = _bot_v / _max_v * 100
{ind}        _h = max(5.0, (_top_v - _bot_v) / _max_v * 100) if _top_v > _bot_v else max(5.0, abs(_val) / _max_v * 100)
{ind}        _run = _new_run
{ind}        _bg = "#E06D75"
{ind}        _txt_c = "#C43D4B"
{ind}        _val_s = f"-{{abs(_val):,.0f}}đ".replace(",", ".")
{ind}    _cols_html.append(f"""
{ind}    <div style="flex:1; display:flex; flex-direction:column; align-items:center; min-width:72px;">
{ind}        <div style="font-size:11.5px; font-weight:700; color:{{_txt_c}}; margin-bottom:6px; white-space:nowrap;">{{_val_s}}</div>
{ind}        <div style="width:100%; height:135px; position:relative; display:flex; justify-content:center; border-bottom:1.5px solid #cbd5e1;">
{ind}            <div style="position:absolute; bottom:{{_bot:.1f}}%; width:38px; height:{{min(100-_bot, _h):.1f}}%; background:{{_bg}}; border-radius:5px;"></div>
{ind}        </div>
{ind}        <div style="font-size:11px; color:#475569; text-align:center; margin-top:7px; line-height:1.3; font-weight:500;">{{_lbl}}</div>
{ind}    </div>""")

{ind}st.markdown(f"""
{ind}<div class="miq-waterfall-box" style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:16px 14px 12px 14px; margin-bottom:14px;">
{ind}    <div style="font-size:11.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:12px;">Biểu đồ thác nước cấu trúc lợi nhuận</div>
{ind}    <div style="display:flex; gap:8px; align-items:flex-end;">{{"".join(_cols_html)}}</div>
{ind}</div>
{ind}""", unsafe_allow_html=True)
'''
        txt = txt[:ins_pos] + waterfall_code + "\n" + txt[ins_pos:]

# 2. Gắn banner phân biệt rõ "SKU CẦN CHÚ Ý" vs "SKU BÌNH THƯỜNG" ở đầu Mục 3
anchor_3 = "3. Chẩn Đoán Tác Động & Bước Kiểm Tra Đề Xuất"
if anchor_3 in txt and "miq-sku-status-banner" not in txt:
    idx3 = txt.find(anchor_3)
    sub3 = txt[idx3:]
    m_cap = re.search(r'\n([ \t]*)(?:st\.caption|if\s+not\s+sku_findings|if\s+sku_findings)', sub3)
    if m_cap:
        ind3 = m_cap.group(1)
        ins3 = idx3 + m_cap.end()
        line_end = txt.find("\n", ins3)
        if "st.caption" in m_cap.group(0) and line_end != -1:
            ins3 = line_end + 1
        banner_code = f'''{ind3}if sku_findings:
{ind3}    st.markdown(f"""
{ind3}    <div class="miq-sku-status-banner" style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #C43D4B; border-radius:10px; padding:11px 14px; margin-bottom:14px; display:flex; align-items:center; justify-content:space-between;">
{ind3}        <div>
{ind3}            <span style="background:#C43D4B; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU CẦN CHÚ Ý</span>
{ind3}            <span style="font-size:13px; font-weight:600; color:#7f1d1d;">Phát hiện {{len(sku_findings)}} điểm nghẽn tài chính cần kiểm tra ưu tiên</span>
{ind3}        </div>
{ind3}    </div>
{ind3}    """, unsafe_allow_html=True)
{ind3}else:
{ind3}    st.markdown("""
{ind3}    <div class="miq-sku-status-banner" style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #2E8B57; border-radius:10px; padding:12px 14px; margin-bottom:14px;">
{ind3}        <span style="background:#2E8B57; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU BÌNH THƯỜNG</span>
{ind3}        <span style="font-size:13px; font-weight:600; color:#14532d;">Hiệu quả tài chính ổn định — Các khoản chi phí và biên lợi nhuận đều nằm trong ngưỡng an toàn của cửa hàng.</span>
{ind3}    </div>
{ind3}    """, unsafe_allow_html=True)
'''
        txt = txt[:ins3] + banner_code

target_file.write_text(txt, encoding="utf-8")

# 3. Cập nhật đường dẫn views/skus.py trong app.py
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")
app_txt = app_txt.replace('st.switch_page("views/sku.py")', 'st.switch_page("views/skus.py")')
p_app.write_text(app_txt, encoding="utf-8")

print("DONE_SKUS_PY_UPDATED")
