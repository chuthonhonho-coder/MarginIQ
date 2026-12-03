from pathlib import Path
import re

p = Path("views/detail.py")
txt = p.read_text(encoding="utf-8")

# 1. Chuyển bố cục chia 2 cột chính (Mục 2 & Mục 3) thành 1 cột dọc full-width
# Tìm đoạn st.columns(...) chia Mục 2 và Mục 3
lines = txt.splitlines()
new_lines = []
skip_with_indent = None

for i, line in enumerate(lines):
    # Gỡ st.columns([..., ...]) bao quanh Mục 2 và Mục 3 nếu có
    if "st.columns(" in line and any(k in "\n".join(lines[i:i+15]) for k in ["2. Cấu Trúc Lợi Nhuận", "3. Chẩn Đoán Tác Động"]):
        indent = line[:len(line) - len(line.lstrip())]
        new_lines.append(f"{indent}# Bố cục dọc 1 hàng theo từng mục")
        continue
    if re.match(r'^\s*with\s+(?:c_left|c_right|col1|col2|c1|c2|left|right)\s*:\s*$', line):
        # Kiểm tra xem có phải cột của Mục 2 hoặc Mục 3 không
        lookahead = "\n".join(lines[i:i+20])
        if "2. Cấu Trúc Lợi Nhuận" in lookahead or "3. Chẩn Đoán Tác Động" in lookahead:
            skip_with_indent = line[:len(line) - len(line.lstrip())]
            continue
    if skip_with_indent is not None:
        if line.strip() == "":
            new_lines.append("")
            continue
        cur_ind = line[:len(line) - len(line.lstrip())]
        if len(cur_ind) > len(skip_with_indent):
            # Giảm 4 dấu cách thụt lề để đưa ra full-width
            new_lines.append(line[4:] if line.startswith("    ") else line.lstrip())
            continue
        else:
            skip_with_indent = None
    new_lines.append(line)

txt = "\n".join(new_lines)

# 2. Bên trong Mục 2: Xếp Biểu đồ thác nước (bên trái) song song Bảng số liệu (bên phải)
# Đưa biểu đồ thác nước vào cột trái và bảng số liệu vào cột phải
anchor_2 = "2. Cấu Trúc Lợi Nhuận"
if anchor_2 in txt and "miq-sec2-split" not in txt:
    idx2 = txt.find(anchor_2)
    sub2 = txt[idx2:]
    # Tìm khối biểu đồ thác nước đã chèn trước đó
    wf_marker = "Biểu đồ thác nước cấu trúc lợi nhuận"
    if wf_marker in sub2:
        wf_pos = idx2 + sub2.find(wf_marker)
        # Tìm dòng bắt đầu của st.markdown(...Biểu đồ thác nước...)
        line_start = txt.rfind("\n", 0, wf_pos) + 1
        indent2 = txt[line_start:line_start + len(txt[line_start:]) - len(txt[line_start:].lstrip())]
        line_end = txt.find("\n", wf_pos) + 1
        wf_stmt = txt[line_start:line_end]

        # Tìm khối bảng số liệu ngay sau biểu đồ thác nước (cho đến trước mục 3 hoặc mục 4/5)
        rest2 = txt[line_end:]
        m_next_sec = re.search(r'\n' + indent2 + r'(?:st\.markdown\(["\']###|\# ---|st\.divider|.*3\. Chẩn Đoán)', rest2)
        tbl_end = line_end + m_next_sec.start() if m_next_sec else len(txt)
        tbl_block = txt[line_end:tbl_end]
        tbl_indented = "\n".join(("    " + l if l.strip() else "") for l in tbl_block.splitlines())

        split_sec2 = f'''{indent2}# miq-sec2-split: Trái biểu đồ thác nước - Phải bảng đối chiếu
{indent2}_s2_left, _s2_right = st.columns([1.25, 1.0], gap="large")
{indent2}with _s2_left:
{indent2}    {wf_stmt.strip()}
{indent2}with _s2_right:
{tbl_indented}
{indent2}'''
        txt = txt[:line_start] + split_sec2 + txt[tbl_end:]

# 3. Bên trong Mục 3: Mỗi vấn đề chẩn đoán là 1 thẻ ngang rộng — Trái là biểu đồ trực quan riêng cho vấn đề đó, Phải là phân tích & bước kiểm tra
# Chèn hàm vẽ mini-chart cho từng finding ngay trên vòng lặp render finding của Mục 3
helper_fn = '''
def _render_finding_chart_html(f, r):
    rev = float(r.revenue or 0)
    cogs = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)
    prof = float(r.scoped_profit or 0)
    rid = getattr(f, "rule_id", "")
    issue = getattr(f, "issue", "")

    # Trường hợp 1: Thua lỗ (R01) -> Cột Doanh thu vs Tổng chi phí
    if rid == "R01" or prof < 0:
        tot_cost = max(0.0, rev - prof)
        mx = max(rev, tot_cost, 1.0)
        p_rev = int(round(rev / mx * 100))
        p_cost = int(round(tot_cost / mx * 100))
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:14px;">
            <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; margin-bottom:10px;">Tương quan Thu – Chi của SKU</div>
            <div style="margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Doanh thu hợp lệ</span><strong style="color:#123B68;">{rev:,.0f}đ</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{p_rev}%; background:#123B68; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Tổng giá vốn & phí</span><strong style="color:#C43D4B;">{tot_cost:,.0f}đ</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{p_cost}%; background:#C43D4B; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="font-size:12px; color:#991b1b; background:#fef2f2; padding:6px 10px; border-radius:6px; font-weight:600;">
                Thâm hụt ròng: {prof:,.0f}đ ({(prof/rev*100 if rev else 0):.1f}% doanh thu)
            </div>
        </div>""".replace(",", ".")

    # Trường hợp 2: Chênh lệch đa kênh (R05 / Kênh A vs Kênh B) -> Trích xuất 2 con số % từ bằng chứng
    nums = re.findall(r'(\\d+[.,]\\d+)%', str(getattr(f, "evidence", "")) + " " + str(getattr(f, "interpretation", "")))
    if ("Kênh" in issue or rid == "R05") and len(nums) >= 2:
        v1 = float(nums[0].replace(",", "."))
        v2 = float(nums[1].replace(",", "."))
        mx = max(v1, v2, 1.0)
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:14px;">
            <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; margin-bottom:10px;">So sánh biên lợi nhuận đa kênh</div>
            <div style="margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Kênh hiệu quả cao</span><strong style="color:#2E8B57;">{v1:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{int(v1/mx*100)}%; background:#2E8B57; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Kênh đang phân tích</span><strong style="color:#D69E2E;">{v2:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{int(v2/mx*100)}%; background:#D69E2E; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="font-size:11.5px; color:#475569; margin-top:6px;">Chênh lệch hiệu suất: <strong>{abs(v1-v2):.1f} điểm %</strong></div>
        </div>"""

    # Trường hợp 3: Vượt ngưỡng chi phí / Biên thấp -> Thanh thực tế vs ngưỡng cấu hình
    if len(nums) >= 2:
        actual_v = float(nums[0].replace(",", "."))
        thresh_v = float(nums[1].replace(",", "."))
        mx = max(actual_v, thresh_v, 1.0)
        is_bad = actual_v > thresh_v if "vượt ngưỡng" in issue.lower() else actual_v < thresh_v
        bar_c = "#C43D4B" if is_bad else "#2E8B57"
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:14px;">
            <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; margin-bottom:10px;">Đối chiếu Thực tế vs. Ngưỡng Shop</div>
            <div style="margin-bottom:10px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Mức thực tế ghi nhận</span><strong style="color:{bar_c};">{actual_v:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{int(actual_v/mx*100)}%; background:{bar_c}; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;"><span>Ngưỡng mục tiêu thiết lập</span><strong style="color:#475569;">{thresh_v:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:10px; border-radius:5px;"><div style="width:{int(thresh_v/mx*100)}%; background:#64748b; height:100%; border-radius:5px;"></div></div>
            </div>
            <div style="font-size:11.5px; color:#991b1b; margin-top:6px;">Độ lệch so với ngưỡng: <strong>{abs(actual_v-thresh_v):.1f} điểm %</strong></div>
        </div>"""

    # Mặc định: Cơ cấu Doanh thu = Giá vốn + Phí + Lợi nhuận
    fee_tot = max(0.0, rev - cogs - prof)
    p_cg = int(round(cogs / rev * 100)) if rev else 0
    p_fe = int(round(fee_tot / rev * 100)) if rev else 0
    p_pr = max(0, 100 - p_cg - p_fe)
    return f"""
    <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:10px; padding:14px;">
        <div style="font-size:11px; font-weight:700; color:#64748b; text-transform:uppercase; margin-bottom:10px;">Tỷ trọng cấu thành doanh thu</div>
        <div style="display:flex; height:14px; border-radius:7px; overflow:hidden; margin-bottom:10px;">
            <div style="width:{p_cg}%; background:#64748b;" title="Giá vốn"></div>
            <div style="width:{p_fe}%; background:#E06D75;" title="Phí sàn & VC"></div>
            <div style="width:{p_pr}%; background:#2E8B57;" title="Lợi nhuận"></div>
        </div>
        <div style="font-size:11.5px; color:#334155; line-height:1.6;">
            <div>▪ Giá vốn: <strong>{p_cg}%</strong></div>
            <div>▪ Phí vận hành: <strong>{p_fe}%</strong></div>
            <div>▪ Lợi nhuận ròng: <strong style="color:#2E8B57;">{p_pr}%</strong></div>
        </div>
    </div>"""
'''

if "_render_finding_chart_html" not in txt:
    txt = "import re\n" + helper_fn + "\n" + txt

p.write_text(txt, encoding="utf-8")
print("DONE_VERTICAL_DASHBOARD_LAYOUT")
