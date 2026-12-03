from pathlib import Path

p = Path("views/detail.py")
txt = p.read_text(encoding="utf-8")

# 1. Thay thế hàm _render_finding_chart_html bằng cắt vị trí trực tiếp (không dùng re.sub)
fn_start = txt.find("def _render_finding_chart_html(f, r):")
fn_end = txt.find("import pandas as pd")
assert fn_start != -1 and fn_end != -1, "Không tìm thấy vùng hàm helper"

new_helper = '''def _render_finding_chart_html(f, r):
    rev = float(r.revenue or 0)
    cogs = float(((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else 0)
    prof = float(r.scoped_profit or 0)
    rid = getattr(f, "rule_id", "")
    issue = getattr(f, "issue", "")
    ev_str = str(getattr(f, "evidence", "")) + " " + str(getattr(f, "interpretation", ""))
    nums = re.findall(r"(\\d+[.,]\\d+)%", ev_str)

    # 1) Chênh lệch đa kênh -> So sánh biên lợi nhuận 2 kênh
    if ("Kênh" in issue or rid == "R05") and len(nums) >= 2:
        v1 = float(nums[0].replace(",", "."))
        v2 = float(nums[1].replace(",", "."))
        mx = max(v1, v2, 1.0)
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:9px; padding:11px 13px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.03em; margin-bottom:8px;">Biên lợi nhuận theo kênh</div>
            <div style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:3px;"><span>Kênh hiệu quả cao</span><strong style="color:#2E8B57;">{v1:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:8px; border-radius:4px;"><div style="width:{int(v1/mx*100)}%; background:#2E8B57; height:100%; border-radius:4px;"></div></div>
            </div>
            <div>
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:3px;"><span>Kênh đang phân tích</span><strong style="color:#D69E2E;">{v2:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:8px; border-radius:4px;"><div style="width:{int(v2/mx*100)}%; background:#D69E2E; height:100%; border-radius:4px;"></div></div>
            </div>
        </div>"""

    # 2) Vượt ngưỡng chi phí / Biên thấp hơn mục tiêu -> Thực tế vs Ngưỡng thiết lập
    if ("ngưỡng" in issue.lower() or "mục tiêu" in issue.lower() or rid in ("R02", "R03", "R04", "R06")) and len(nums) >= 2:
        actual_v = float(nums[0].replace(",", "."))
        thresh_v = float(nums[1].replace(",", "."))
        mx = max(actual_v, thresh_v, 1.0)
        is_bad = actual_v > thresh_v if "vượt" in issue.lower() else actual_v < thresh_v
        bar_c = "#C43D4B" if is_bad else "#2E8B57"
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:9px; padding:11px 13px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.03em; margin-bottom:8px;">Thực tế vs. Ngưỡng thiết lập</div>
            <div style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:3px;"><span>Thực tế ghi nhận</span><strong style="color:{bar_c};">{actual_v:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:8px; border-radius:4px;"><div style="width:{int(actual_v/mx*100)}%; background:{bar_c}; height:100%; border-radius:4px;"></div></div>
            </div>
            <div>
                <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:3px;"><span>Ngưỡng mục tiêu Shop</span><strong style="color:#475569;">{thresh_v:.1f}%</strong></div>
                <div style="background:#e2e8f0; height:8px; border-radius:4px;"><div style="width:{int(thresh_v/mx*100)}%; background:#64748b; height:100%; border-radius:4px;"></div></div>
            </div>
        </div>"""

    # 3) Thua lỗ (R01) -> Thanh tỷ trọng chi phí vượt mốc hòa vốn 100% doanh thu
    if (rid == "R01" or "thua lỗ" in issue.lower()) and rev > 0:
        fee_tot = max(0.0, rev - cogs - prof)
        pct_cg = cogs / rev * 100
        pct_fe = fee_tot / rev * 100
        tot_pct = pct_cg + pct_fe
        scale = max(tot_pct, 100.0)
        w_cg = pct_cg / scale * 100
        w_fe = pct_fe / scale * 100
        w_100 = 100.0 / scale * 100
        return f"""
        <div style="background:#f8fafc; border:1px solid #e2e8f0; border-radius:9px; padding:11px 13px;">
            <div style="font-size:10.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.03em; margin-bottom:8px;">Cơ cấu chi phí trên 100% doanh thu</div>
            <div style="position:relative; height:12px; background:#e2e8f0; border-radius:6px; overflow:hidden; margin-bottom:6px;">
                <div style="display:flex; height:100%; width:100%;">
                    <div style="width:{w_cg:.1f}%; background:#475569;" title="Giá vốn"></div>
                    <div style="width:{w_fe:.1f}%; background:#C43D4B;" title="Phí sàn & VC"></div>
                </div>
                <div style="position:absolute; top:0; bottom:0; left:{w_100:.1f}%; width:2px; background:#0f172a;" title="Mốc hòa vốn 100%"></div>
            </div>
            <div style="display:flex; justify-content:space-between; font-size:11.5px; color:#334155;">
                <span>▪ Giá vốn: <b>{pct_cg:.1f}%</b></span>
                <span>▪ Phí: <b style="color:#C43D4B;">{pct_fe:.1f}%</b></span>
                <span>Tổng: <b style="color:#C43D4B;">{tot_pct:.1f}%</b></span>
            </div>
        </div>"""

    return ""

'''

txt = txt[:fn_start] + new_helper + txt[fn_end:]

# 2. Xóa khoảng trống thừa ở cột phải (bỏ justify-content:space-between, dùng gap:10px tự nhiên)
txt = txt.replace(
    'display:flex; flex-wrap:wrap; gap:18px; align-items:stretch;',
    'display:flex; flex-wrap:wrap; gap:16px; align-items:flex-start;'
)
txt = txt.replace(
    '<div style="flex:1 1 260px; max-width:340px; display:flex; flex-direction:column; justify-content:space-between;">',
    '<div style="flex:1 1 270px; max-width:340px;">'
)
txt = txt.replace(
    '<div style="flex:2 1 360px; display:flex; flex-direction:column; justify-content:space-between;">',
    '<div style="flex:2 1 380px; display:flex; flex-direction:column; gap:10px;">'
)
txt = txt.replace(
    'style="background:#f8fafc; border-radius:8px; padding:9px 12px; margin-top:10px; border:1px solid #f1f5f9;"',
    'style="background:#f8fafc; border-radius:8px; padding:9px 12px; margin-top:8px; border:1px solid #f1f5f9;"'
)

p.write_text(txt, encoding="utf-8")
print("DONE_CLEAN_COMPACT_CARDS")
