from pathlib import Path
import re

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")

anchor = "Top Sản Phẩm Đóng Góp & Làm Hao Hụt Lợi Nhuận Nhiều Nhất"
idx = txt.find(anchor)
assert idx != -1, "Không tìm thấy tiêu đề mục Top Sản Phẩm"

# Tìm vùng code render danh sách/biểu đồ ngay dưới tiêu đề cho đến trước hộp thông báo chi phí cấp Shop
sub = txt[idx:]
m_start = re.search(r'\n([ \t]*)(?:st\.caption|st\.markdown\("<div|for\s+)', sub)
assert m_start, "Không tìm thấy điểm bắt đầu khối biểu đồ"

indent = m_start.group(1)
start_pos = idx + m_start.start()

# Tìm điểm kết thúc ngay trước hộp thông báo "Có 1 khoản chi phí cấp Shop" hoặc st.info / st.markdown cuối
rest = txt[start_pos:]
m_end = re.search(r'\n' + indent + r'(?:st\.info|if\s+.*unalloc|st\.markdown\(f?["\'].*chi phí cấp Shop)', rest, flags=re.I)
end_pos = start_pos + m_end.start() if m_end else len(txt)

butterfly_code = f'''
{indent}st.caption("Đối chiếu song song Top 5 sản phẩm làm hao hụt lợi nhuận (bên trái) và Top 5 sản phẩm đóng góp lợi nhuận cao nhất (bên phải).")
{indent}_valid_res = [r for r in a.results if getattr(r, "profit", None) is not None]
{indent}_losses = sorted([r for r in _valid_res if r.profit < 0], key=lambda x: x.profit)[:5]
{indent}_gains = sorted([r for r in _valid_res if r.profit > 0], key=lambda x: x.profit, reverse=True)[:5]

{indent}_max_loss = max([abs(r.profit) for r in _losses], default=1) or 1
{indent}_max_gain = max([r.profit for r in _gains], default=1) or 1
{indent}_n_rows = max(len(_losses), len(_gains), 1)

{indent}def _fmt_vnd(val):
{indent}    sign = "+" if val > 0 else ("-" if val < 0 else "")
{indent}    return f"{{sign}}{{abs(val):,.0f}}đ".replace(",", ".")

{indent}def _sku_label(r):
{indent}    k = getattr(r, "key", None)
{indent}    plat = k[0].capitalize() if isinstance(k, tuple) and len(k) >= 1 else ""
{indent}    code = k[2] if isinstance(k, tuple) and len(k) >= 3 else str(getattr(r, "sku_id", ""))
{indent}    nm = getattr(r, "name", None) or code
{indent}    tag = f"{{plat}} · {{code}}" if plat else code
{indent}    return f"{{nm}} ({{tag}})"

{indent}rows_html = []
{indent}for i in range(_n_rows):
{indent}    # Cánh trái: Hao hụt (Đỏ)
{indent}    if i < len(_losses):
{indent}        rl = _losses[i]
{indent}        pct_l = max(6, int(round(abs(rl.profit) / _max_loss * 100)))
{indent}        left_cell = f"""
{indent}        <div style="flex:1; padding-right:16px; border-right:2px solid #cbd5e1; display:flex; flex-direction:column; align-items:flex-end;">
{indent}            <div style="font-size:12.5px; color:#1e293b; font-weight:500; margin-bottom:4px; text-align:right;">
{indent}                {{_sku_label(rl)}} <span style="color:#C43D4B; font-weight:700; margin-left:6px;">{{_fmt_vnd(rl.profit)}}</span>
{indent}            </div>
{indent}            <div style="width:100%; background:#f1f5f9; border-radius:6px; height:12px; display:flex; justify-content:flex-end; overflow:hidden;">
{indent}                <div style="width:{{pct_l}}%; background:#C43D4B; height:100%; border-radius:6px 0 0 6px;"></div>
{indent}            </div>
{indent}        </div>"""
{indent}    else:
{indent}        empty_msg = "Không còn SKU nào thua lỗ" if i == 0 and len(_losses) == 0 else "&nbsp;"
{indent}        left_cell = f"""
{indent}        <div style="flex:1; padding-right:16px; border-right:2px solid #cbd5e1; display:flex; align-items:center; justify-content:flex-end; color:#94a3b8; font-size:12px; font-style:italic;">
{indent}            {{empty_msg}}
{indent}        </div>"""

{indent}    # Cánh phải: Đóng góp (Xanh)
{indent}    if i < len(_gains):
{indent}        rg = _gains[i]
{indent}        pct_g = max(6, int(round(rg.profit / _max_gain * 100)))
{indent}        right_cell = f"""
{indent}        <div style="flex:1; padding-left:16px; display:flex; flex-direction:column; align-items:flex-start;">
{indent}            <div style="font-size:12.5px; color:#1e293b; font-weight:500; margin-bottom:4px; text-align:left;">
{indent}                <span style="color:#2E8B57; font-weight:700; margin-right:6px;">{{_fmt_vnd(rg.profit)}}</span> {{_sku_label(rg)}}
{indent}            </div>
{indent}            <div style="width:100%; background:#f1f5f9; border-radius:6px; height:12px; display:flex; justify-content:flex-start; overflow:hidden;">
{indent}                <div style="width:{{pct_g}}%; background:#2E8B57; height:100%; border-radius:0 6px 6px 0;"></div>
{indent}            </div>
{indent}        </div>"""
{indent}    else:
{indent}        right_cell = '<div style="flex:1; padding-left:16px;">&nbsp;</div>'

{indent}    rows_html.append(f'<div style="display:flex; align-items:stretch; margin-bottom:14px;">{{left_cell}}{{right_cell}}</div>')

{indent}header_html = """
{indent}<div style="display:flex; margin-bottom:12px; padding-bottom:8px; border-bottom:1px solid #e2e8f0;">
{indent}    <div style="flex:1; padding-right:16px; text-align:right; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:#C43D4B;">
{indent}        &larr; Làm hao hụt lợi nhuận (Top Lỗ)
{indent}    </div>
{indent}    <div style="flex:1; padding-left:16px; text-align:left; font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.04em; color:#2E8B57;">
{indent}        Đóng góp lợi nhuận (Top Lãi) &rarr;
{indent}    </div>
{indent}</div>
{indent}"""

{indent}st.markdown(
{indent}    f'<div style="background:#ffffff; border:1px solid #e2e8f0; border-radius:14px; padding:20px 22px; margin-bottom:16px;">{{header_html}}{{"".join(rows_html)}}</div>',
{indent}    unsafe_allow_html=True,
{indent})
'''

txt = txt[:start_pos] + butterfly_code + "\n" + txt[end_pos:]
p.write_text(txt, encoding="utf-8")
print("DONE_BUTTERFLY_CHART")
