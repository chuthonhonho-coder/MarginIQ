from pathlib import Path

p = Path("views/skus.py")
txt = p.read_text(encoding="utf-8")
lines = txt.splitlines()

# 1. Tìm dòng chứa tiêu đề Mục 2 và chèn Biểu đồ thác nước ngay dưới đoạn mô tả của nó
for i, line in enumerate(lines):
    if "2. Cấu Trúc Lợi Nhuận" in line:
        indent = line[:len(line) - len(line.lstrip())]
        # Tìm dòng kết thúc khối mô tả (st.caption hoặc st.markdown ngay dưới tiêu đề)
        ins_idx = i + 1
        while ins_idx < len(lines) and (lines[ins_idx].strip() == "" or "caption" in lines[ins_idx] or "Lợi nhuận ròng" in lines[ins_idx]):
            ins_idx += 1
        wf_code = f'''{indent}_wf_obj = sel_res if "sel_res" in locals() else (res if "res" in locals() else r)
{indent}_wf_rev = float(getattr(_wf_obj, "revenue", 0) or 0)
{indent}_wf_cogs = float(getattr(_wf_obj, "cogs", 0) or 0)
{indent}_wf_prof = float(getattr(_wf_obj, "scoped_profit", getattr(_wf_obj, "profit", 0)) or 0)
{indent}_wf_fees = getattr(_wf_obj, "fees_by_component", None) or getattr(_wf_obj, "fee_breakdown", None) or {{}}
{indent}_wf_steps = [("Doanh thu", _wf_rev, "base")]
{indent}if _wf_cogs > 0:
{indent}    _wf_steps.append(("Giá vốn", -_wf_cogs, "neg"))
{indent}if isinstance(_wf_fees, dict) and _wf_fees:
{indent}    for _fk, _fv in _wf_fees.items():
{indent}        _val = float(_fv or 0)
{indent}        if _val != 0:
{indent}            _lbl = str(_fk).replace("commission_fee", "Hoa hồng sàn").replace("seller_shipping", "Phí vận chuyển").replace("service_fee", "Phí dịch vụ").replace("payment_fee", "Phí thanh toán")
{indent}            _wf_steps.append((_lbl, -abs(_val), "neg"))
{indent}else:
{indent}    _tot_f = max(0.0, _wf_rev - _wf_cogs - _wf_prof)
{indent}    if _tot_f > 0:
{indent}        _wf_steps.append(("Phí sàn & VC", -_tot_f, "neg"))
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
        lines.insert(ins_idx, wf_code)
        break

# 2. Tìm dòng chứa tiêu đề Mục 3 và chèn Banner SKU CẦN CHÚ Ý / SKU BÌNH THƯỜNG
for i, line in enumerate(lines):
    if "3. Chẩn Đoán Tác Động" in line:
        indent = line[:len(line) - len(line.lstrip())]
        ins_idx3 = i + 1
        while ins_idx3 < len(lines) and (lines[ins_idx3].strip() == "" or "caption" in lines[ins_idx3] or "Bước kiểm tra tiếp theo" in lines[ins_idx3]):
            ins_idx3 += 1
        bn_code = f'''{indent}_f_list = sku_findings if "sku_findings" in locals() else (findings if "findings" in locals() else [])
{indent}if _f_list:
{indent}    st.markdown(f'<div style="background:#fef2f2; border:1px solid #fecaca; border-left:4px solid #C43D4B; border-radius:10px; padding:10px 14px; margin:8px 0 14px 0;"><span style="background:#C43D4B; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU CẦN CHÚ Ý</span><span style="font-size:12.5px; font-weight:600; color:#7f1d1d;">Phát hiện {{len(_f_list)}} điểm nghẽn tài chính cần kiểm tra ưu tiên</span></div>', unsafe_allow_html=True)
{indent}else:
{indent}    st.markdown('<div style="background:#f0fdf4; border:1px solid #bbf7d0; border-left:4px solid #2E8B57; border-radius:10px; padding:11px 14px; margin:8px 0 14px 0;"><span style="background:#2E8B57; color:#fff; font-size:10.5px; font-weight:700; padding:2px 8px; border-radius:999px; margin-right:8px;">SKU BÌNH THƯỜNG</span><span style="font-size:12.5px; font-weight:600; color:#14532d;">Hiệu quả tài chính ổn định — Các khoản chi phí và biên lợi nhuận đều nằm trong ngưỡng an toàn.</span></div>', unsafe_allow_html=True)'''
        lines.insert(ins_idx3, bn_code)
        break

p.write_text("\n".join(lines), encoding="utf-8")
print("DONE_SKUS_VISUAL")
