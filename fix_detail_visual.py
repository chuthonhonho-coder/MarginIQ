from pathlib import Path

# 1. Cập nhật views/detail.py: Biểu đồ thác nước + Nhãn phân tầng trạng thái
p = Path("views/detail.py")
txt = p.read_text(encoding="utf-8")
lines = txt.splitlines()

# Tìm dòng mô tả Mục 2 và Mục 3 trong views/detail.py
for i, line in enumerate(lines):
    if "Dòng chảy số học từ Doanh thu hợp lệ" in line or "2. Cấu Trúc Lợi Nhuận" in line:
        # Chèn sau khối mô tả (tìm dòng tiếp theo không phải caption/markdown mô tả)
        ins2 = i + 1
        while ins2 < len(lines) and ("caption" in lines[ins2] or "Lợi nhuận ròng." in lines[ins2] or lines[ins2].strip() in ("", ")", '")', '""", unsafe_allow_html=True)')):
            ins2 += 1
        indent = lines[ins2][:len(lines[ins2]) - len(lines[ins2].lstrip())] if ins2 < len(lines) else ""
        wf_code = f'''{indent}_wf_rev = float(r.revenue or 0)
{indent}_wf_cogs = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)
{indent}_wf_prof = float(r.scoped_profit or 0)
{indent}_wf_steps = [("Doanh thu hợp lệ", _wf_rev, "base")]
{indent}if _wf_cogs > 0:
{indent}    _wf_steps.append(("Giá vốn hàng bán", -_wf_cogs, "neg"))
{indent}if getattr(r, "event_costs", None):
{indent}    _fee_names = {{
{indent}        "commission_fee": "Phí hoa hồng sàn",
{indent}        "seller_shipping": "Phí vận chuyển",
{indent}        "service_fee": "Phí dịch vụ",
{indent}        "payment_fee": "Phí thanh toán",
{indent}        "affiliate_fee": "Phí tiếp thị liên kết",
{indent}    }}
{indent}    for _fk, _fv in r.event_costs.items():
{indent}        _val = float(_fv or 0)
{indent}        if _val != 0:
{indent}            _wf_steps.append((_fee_names.get(str(_fk), str(_fk)), -abs(_val), "neg"))
{indent}_wf_steps.append(("Lợi nhuận ròng", _wf_prof, "end"))

{indent}_wf_max = max([abs(_wf_rev), abs(_wf_prof), 1.0])
{indent}_wf_run = 0.0
{indent}_wf_cols = []
{indent}for _lbl, _val, _kind in _wf_steps:
{indent}    if _kind == "base":
{indent}        _bot, _h = 0.0, abs(_val) / _wf_max * 100
{indent}        _wf_run = _val
{indent}        _bg, _tc = "#123B68", "#123B68"
{indent}        _vs = f"+{{_val:,.0f}}".replace(",", ".")
{indent}    elif _kind == "end":
{indent}        _bot = 0.0
{indent}        _h = max(7.0, abs(_val) / _wf_max * 100)
{indent}        _bg = "#2E8B57" if _val >= 0 else "#C43D4B"
{indent}        _tc = _bg
{indent}        _sg = "+" if _val > 0 else ("-" if _val < 0 else "")
{indent}        _vs = f"{{_sg}}{{abs(_val):,.0f}}".replace(",", ".")
{indent}    else:
{indent}        _nr = _wf_run + _val
{indent}        _tv, _bv = max(_wf_run, _nr, 0.0), max(min(_wf_run, _nr), 0.0)
{indent}        _bot = _bv / _wf_max * 100
{indent}        _h = max(6.0, (_tv - _bv) / _wf_max * 100) if _tv > _bv else max(6.0, abs(_val) / _wf_max * 100)
{indent}        _wf_run = _nr
{indent}        _bg, _tc = "#E06D75", "#C43D4B"
{indent}        _vs = f"-{{abs(_val):,.0f}}".replace(",", ".")
{indent}    _wf_cols.append(f'<div style="flex:1; display:flex; flex-direction:column; align-items:center;"><div style="font-size:11px; font-weight:700; color:{{_tc}}; margin-bottom:5px;">{{_vs}}</div><div style="width:100%; height:115px; position:relative; display:flex; justify-content:center; border-bottom:1.5px solid #cbd5e1;"><div style="position:absolute; bottom:{{_bot:.1f}}%; width:34px; height:{{min(100-_bot, _h):.1f}}%; background:{{_bg}}; border-radius:4px;"></div></div><div style="font-size:10.5px; color:#475569; text-align:center; margin-top:6px; line-height:1.25;">{{_lbl}}</div></div>')

{indent}st.markdown(f'<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:12px; padding:16px 14px 12px 14px; margin:8px 0 14px 0;"><div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.04em; margin-bottom:10px;">Biểu đồ thác nước cấu trúc lợi nhuận</div><div style="display:flex; gap:6px; align-items:flex-end;">{{"".join(_wf_cols)}}</div></div>', unsafe_allow_html=True)'''
        lines.insert(ins2, wf_code)
        break

for i, line in enumerate(lines):
    if "Bước kiểm tra tiếp theo." in line or "3. Chẩn Đoán Tác Động" in line:
        ins3 = i + 1
        while ins3 < len(lines) and ("caption" in lines[ins3] or "Bước kiểm tra tiếp theo." in lines[ins3] or lines[ins3].strip() in ("", ")", '")', '""", unsafe_allow_html=True)')):
            ins3 += 1
        indent = lines[ins3][:len(lines[ins3]) - len(lines[ins3].lstrip())] if ins3 < len(lines) else ""
        bn_code = f'''{indent}_sku_fs = [f for f in a.diag.findings if f.sku_key == r.key]
{indent}if _sku_fs:
{indent}    st.markdown(f'<div style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #C43D4B; border-radius:10px; padding:10px 14px; margin:8px 0 14px 0;"><span style="background:#C43D4B; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU CẦN CHÚ Ý</span><span style="font-size:12.5px; font-weight:600; color:#7f1d1d;">Phát hiện {{len(_sku_fs)}} điểm nghẽn tài chính cần kiểm tra ưu tiên</span></div>', unsafe_allow_html=True)
{indent}else:
{indent}    st.markdown('<div style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #2E8B57; border-radius:10px; padding:11px 14px; margin:8px 0 14px 0;"><span style="background:#2E8B57; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU BÌNH THƯỜNG</span><span style="font-size:12.5px; font-weight:600; color:#14532d;">Hiệu quả tài chính ổn định — Các khoản chi phí và biên lợi nhuận đều nằm trong ngưỡng an toàn.</span></div>', unsafe_allow_html=True)'''
        lines.insert(ins3, bn_code)
        break

p.write_text("\n".join(lines), encoding="utf-8")

# 2. Đồng bộ đường dẫn views/detail.py và st.session_state.sku trong app.py
p_app = Path("app.py")
app_txt = p_app.read_text(encoding="utf-8")
app_txt = app_txt.replace('st.switch_page("views/skus.py")', 'st.switch_page("views/detail.py")')
app_txt = app_txt.replace('st.session_state["selected_sku"] = _q_sku', 'st.session_state["sku"] = _q_sku')
p_app.write_text(app_txt, encoding="utf-8")

print("DONE_DETAIL_PY_UPDATED")
