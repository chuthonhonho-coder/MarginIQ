from pathlib import Path

ROOT = Path(".")


def write_file(rel_path: str, content: str):
    p = ROOT / rel_path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"Đã cập nhật: {rel_path}")


# 1. app.py — Sidebar trái cố định & phong cách Editorial
APP_PY = '''import streamlit as st
from ui.state import analysis, workspace

st.set_page_config(
    page_title="MarginIQ · Profitability Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #0f172a;
}
h1, h2, h3 {
    font-family: 'Plus Jakarta Sans', 'Inter', sans-serif !important;
    letter-spacing: -0.02em;
}
.stApp {
    background-color: #fafbfc;
}
section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #eaedf1;
}
.block-container {
    padding-top: 1.75rem;
    padding-bottom: 3rem;
    max-width: 1320px;
}
.miq-card:empty, div.miq-card:empty { display: none !important; margin: 0 !important; padding: 0 !important; border: none !important; }
.miq-card {
    background: #ffffff;
    border: 1px solid #eaedf1;
    border-radius: 12px;
    padding: 1.25rem 1.4rem;
    height: 100%;
    transition: border-color 0.2s ease;
}
.miq-card:hover {
    border-color: #cbd5e1;
}
.miq-eyebrow {
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: #64748b;
}
.miq-kpi-val {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.2;
    margin: 0.35rem 0 0.25rem 0;
}
.miq-sub {
    font-size: 12px;
    color: #64748b;
}
.miq-foot {
    margin-top: 0.85rem;
    padding-top: 0.65rem;
    border-top: 1px solid #f1f5f9;
    font-size: 12px;
    color: #475569;
}
.miq-badge-ok {
    display: inline-block;
    background: #ecfdf5;
    color: #065f46;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-warn {
    display: inline-block;
    background: #fffbeb;
    color: #92400e;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-err {
    display: inline-block;
    background: #fef2f2;
    color: #991b1b;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
.miq-badge-muted {
    display: inline-block;
    background: #f1f5f9;
    color: #475569;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
}
@keyframes fadeSlideIn {
    from { opacity: 0; transform: translateY(6px); }
    to   { opacity: 1; transform: translateY(0); }
}
.main .block-container {
    animation: fadeSlideIn 0.28s ease-out;
}
.miq-field-error {
    border-left: 3px solid #dc2626;
    background: #fef2f2;
    padding: 6px 10px;
    border-radius: 6px;
    color: #991b1b;
    font-size: 12px;
    margin-top: 4px;
    margin-bottom: 8px;
}
</style>
""",
    unsafe_allow_html=True,
)

ws = workspace()
a = analysis()

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 4px 0 14px 0; border-bottom: 1px solid #eaedf1; margin-bottom: 12px;">
            <div style="font-family:'Plus Jakarta Sans',sans-serif; font-size:18px; font-weight:700; color:#0f172a;">
                MarginIQ
            </div>
            <div style="font-size:11.5px; color:#64748b;">Profitability Intelligence</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    n_batches = len([b for b in ws.list_batches() if b["active"]])
    n_skus = len(a.results)
    if a.period:
        st.markdown(
            f"""
            <div style="background:#f8fafc; border:1px solid #eaedf1; border-radius:8px; padding:10px 12px; margin-bottom:14px; font-size:12px;">
                <div style="font-weight:600; color:#0f172a;">Kỳ phân tích</div>
                <div style="color:#475569; margin-top:2px;">{a.period.start.strftime('%d/%m/%Y')} – {a.period.end.strftime('%d/%m/%Y')}</div>
                <div style="color:#1f6b43; font-weight:500; margin-top:4px;">● {n_skus} SKU · {n_batches} nguồn dữ liệu</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

pages = {
    "Không gian phân tích": [
        st.Page("views/home.py", title="Bắt đầu & Hướng dẫn", icon="🏠", default=True),
        st.Page("views/overview.py", title="Tổng quan lợi nhuận", icon="📊"),
        st.Page("views/skus.py", title="Danh mục & Xếp hạng SKU", icon="📦"),
        st.Page("views/detail.py", title="Chẩn đoán chi tiết SKU", icon="🔍"),
        st.Page("views/compare.py", title="So sánh Shopee & TikTok", icon="⚖️"),
    ],
    "Chuẩn bị & Kiểm soát dữ liệu": [
        st.Page("views/data.py", title="Nạp & Ánh xạ báo cáo", icon="📥"),
        st.Page("views/cost.py", title="Danh mục & Giá vốn", icon="🏷️"),
        st.Page("views/settings.py", title="Ngưỡng & Phạm vi tính", icon="⚙️"),
    ],
}

pg = st.navigation(pages, position="sidebar")
pg.run()
'''

# 2. views/home.py — Landing Page + Quy trình 3 bước + Trải nghiệm 90 SKU + Điều hướng thẳng tới lỗi
HOME_PY = '''import streamlit as st
from marginiq.demo import load_demo
from ui.state import analysis, workspace

ws = workspace()
a = analysis()

st.markdown(
    """
    <div style="background:#ffffff; border:1px solid #eaedf1; border-radius:14px; padding:2rem 2.2rem; margin-bottom:1.5rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">PROFITABILITY DECISION INTELLIGENCE · MVP</div>
        <h1 style="font-size:30px; font-weight:700; color:#0f172a; margin:0.4rem 0 0.6rem 0; line-height:1.25;">
            Bạn có biết sản phẩm nào đang thực sự mang lại lợi nhuận cho cửa hàng?
        </h1>
        <p style="font-size:14.5px; color:#475569; max-width:860px; line-height:1.6; margin-bottom:1.2rem;">
            MarginIQ tự động hợp nhất báo cáo bán hàng, đối soát phí sàn và danh mục giá vốn từ <b>Shopee</b> và <b>TikTok Shop</b>,
            chuẩn hóa về cùng một phạm vi tính toán để chỉ ra chính xác <b>SKU nào đang sinh lời thật</b>,
            <b>SKU nào đang âm vốn ẩn</b> và <b>hành động ưu tiên cần kiểm tra</b>.
        </p>
        <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:14px; margin-top:1rem;">
            <div style="background:#f8fafc; border:1px solid #eaedf1; border-radius:10px; padding:14px 16px;">
                <div style="font-weight:700; font-size:13px; color:#0f172a;">Bước 1 · Tải báo cáo lên</div>
                <div style="font-size:12.5px; color:#64748b; margin-top:4px;">Chọn nền tảng và kéo thả nhiều tệp Excel/CSV của Shopee & TikTok Shop cùng lúc.</div>
            </div>
            <div style="background:#f8fafc; border:1px solid #eaedf1; border-radius:10px; padding:14px 16px;">
                <div style="font-weight:700; font-size:13px; color:#0f172a;">Bước 2 · Xác nhận dữ liệu</div>
                <div style="font-size:12.5px; color:#64748b; margin-top:4px;">Hệ thống tự nhận diện cấu trúc; bạn chỉ xác nhận các trường còn chưa chắc chắn.</div>
            </div>
            <div style="background:#f8fafc; border:1px solid #eaedf1; border-radius:10px; padding:14px 16px;">
                <div style="font-weight:700; font-size:13px; color:#0f172a;">Bước 3 · Phân tích & Ra quyết định</div>
                <div style="font-size:12.5px; color:#64748b; margin-top:4px;">Tự động đối soát, xếp hạng Top SKU và giải thích nguyên nhân bằng số liệu cụ thể.</div>
            </div>
        </div>
        <div style="font-size:12px; color:#64748b; margin-top:12px;">
            <i>Phạm vi MVP: Hệ thống chưa tích hợp video hướng dẫn riêng; người dùng chỉ cần tải tệp lên, kiểm tra khớp mục đích và các cột dữ liệu cần thiết, toàn bộ khâu đối soát và tính toán được xử lý tự động.</i>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2, c3 = st.columns([1.45, 1.45, 1])
with c1:
    if st.button("🚀 Khám phá ngay (Cửa hàng mẫu 90 SKU)", type="primary", use_container_width=True):
        with st.spinner("Đang khởi tạo dữ liệu mẫu 90 SKU đa kênh (06/2026 – 11/2026)..."):
            ws.reset()
            load_demo(ws)
        st.switch_page("views/overview.py")

with c2:
    if st.button("📥 Bắt đầu tải dữ liệu của bạn", use_container_width=True):
        st.switch_page("views/data.py")

with c3:
    has_data = bool(ws.list_batches())
    if st.button("🗑️ Xóa dữ liệu phiên hiện tại", disabled=not has_data, use_container_width=True):
        ws.reset()
        st.session_state.pop("staged_files", None)
        st.session_state["wz"] = {"step": 0}
        st.rerun()

st.divider()
st.subheader("Kiểm tra mức độ sẵn sàng của dữ liệu")

if not a.readiness:
    st.info("Chưa có dữ liệu trong không gian làm việc. Bạn có thể bấm **Khám phá ngay** để trải nghiệm cửa hàng mẫu 90 SKU hoặc tải báo cáo thực tế của cửa hàng.")
else:
    if a.label:
        st.caption(f"Nguồn dữ liệu đang hiển thị: **{a.label}**")

    unmapped = a.health.get("unmapped_skus") or []
    missing_cost = a.health.get("missing_cost_skus") or []

    for item in a.readiness:
        col_status, col_text, col_btn = st.columns([0.4, 4.6, 1.2])
        with col_status:
            st.markdown("✅" if item["ok"] else "⚠️")
        with col_text:
            st.markdown(f"**{item['scope']}** — {item['label']}")
            if not item["ok"] and item.get("detail"):
                st.caption(item["detail"])
        with col_btn:
            if not item["ok"]:
                if st.button("Sửa ngay →", key=f"fix_{item['scope']}_{item['label']}", use_container_width=True):
                    if "giá vốn" in item["label"].lower() or "mã nội bộ" in item["label"].lower():
                        st.session_state["cost_focus_filter"] = "MISSING"
                    st.switch_page(item["page"])

    if unmapped or missing_cost:
        with st.expander(f"Chi tiết {len(unmapped) + len(missing_cost)} SKU đang thiếu thông tin cần bổ sung", expanded=True):
            if missing_cost:
                st.markdown("**SKU thiếu đơn giá vốn (Unit Cost):**")
                for pl, sh, sku in missing_cost:
                    st.markdown(f"- `{sku}` · {a.name((pl, sh, sku))} (*{pl}*)")
            if unmapped:
                st.markdown("**SKU chưa liên kết mã sản phẩm nội bộ:**")
                for pl, sh, sku in unmapped:
                    st.markdown(f"- `{sku}` · {a.name((pl, sh, sku))} (*{pl}*)")
            if st.button("Mở danh sách này ở trang Giá vốn để điền ngay", type="primary"):
                st.session_state["cost_focus_filter"] = "MISSING"
                st.switch_page("views/cost.py")
'''

# 3. views/overview.py — Trang Tổng quan Editorial (4 KPI + Phổ trạng thái + Ăn mòn chi phí + Biểu đồ Top/Bottom + 3 Thẻ chẩn đoán)
OVERVIEW_PY = '''import pandas as pd
import streamlit as st
from decimal import Decimal as D
from marginiq.overview import overview
from marginiq.models import ResultStatus
from ui import components as c
from ui.state import require_analysis, key_str

Z = D(0)
a = require_analysis()

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">PROFITABILITY OVERVIEW · {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y}</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Tổng Quan Khả Năng Sinh Lời</h1>
        <div style="font-size:13px; color:#64748b;">Chẩn đoán sức khỏe tài chính và phân bổ biên lợi nhuận thực tế theo từng SKU · {a.label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

rs = c.shared_filters(a, show_search=False)
ov = overview(rs, a.attr)

below_target_keys = {f.sku_key for f in a.diag.findings if f.rule_id == "R02"}
n_prof_ok = n_below_target = n_loss = n_inc = n_ndef = n_nosales = n_rev_blk = 0
prof_ok_sum = below_target_sum = loss_sum = Z

for r in rs:
    if r.eligible:
        if r.scoped_profit < 0:
            n_loss += 1
            loss_sum += r.scoped_profit
        elif r.key in below_target_keys:
            n_below_target += 1
            below_target_sum += r.scoped_profit
        else:
            n_prof_ok += 1
            prof_ok_sum += r.scoped_profit
    elif r.status == ResultStatus.INCOMPLETE:
        n_inc += 1
    elif r.status == ResultStatus.NOT_DEFINED:
        n_ndef += 1
    elif r.status == ResultStatus.NO_SALES:
        n_nosales += 1
    else:
        n_rev_blk += 1

# 4 KPI Cards (Editorial Strip)
for cur, v in ov["by_currency"].items():
    p = v["scoped_profit"]
    wm = v["weighted_margin"]
    rev_tot = sum((r.revenue for r in rs if r.eligible and r.currency == cur and r.revenue), Z)
    target_m = a.th.target_margin

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Tổng Lợi Nhuận Ròng</div>
                <div class="miq-kpi-val" style="color:{'#1f6b43' if p >= 0 else '#b83a48'};">{c.vnd(p)} <span style="font-size:14px;font-weight:500;">{cur}</span></div>
                <div class="miq-sub">Tính trên {v['eligible_skus']} SKU đủ căn cứ</div>
                <div class="miq-foot">Độ phủ doanh thu: <b>{c.pct(v['revenue_coverage'], 0)}</b></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        badge = ""
        foot_txt = "Chưa cấu hình biên mục tiêu"
        if wm is not None and target_m is not None:
            diff_pp = (wm - target_m) * 100
            if wm >= target_m:
                badge = '<span class="miq-badge-ok">Đạt mục tiêu</span>'
                foot_txt = f"Mục tiêu: {c.pct(target_m)} (+{float(diff_pp):.1f} điểm %)"
            else:
                badge = '<span class="miq-badge-warn">Dưới mục tiêu</span>'
                foot_txt = f"Mục tiêu: {c.pct(target_m)} ({float(diff_pp):.1f} điểm %)"
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Biên Lợi Nhuận Gia Quyền</div>
                <div class="miq-kpi-val">{c.pct(wm)} {badge}</div>
                <div class="miq-sub">Tổng lợi nhuận ÷ Tổng doanh thu hợp lệ</div>
                <div class="miq-foot">{foot_txt}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Doanh Thu Hợp Lệ</div>
                <div class="miq-kpi-val">{c.vnd(rev_tot)} <span style="font-size:14px;font-weight:500;">{cur}</span></div>
                <div class="miq-sub">Doanh thu đã chuẩn hóa phạm vi</div>
                <div class="miq-foot">{v['excluded_skus']} SKU thiếu dữ liệu được tách riêng</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="miq-card">
                <div class="miq-eyebrow">Phổ Trạng Thái Danh Mục</div>
                <div class="miq-kpi-val">{len(rs)} <span style="font-size:14px;font-weight:500;color:#64748b;">SKU</span></div>
                <div class="miq-sub">
                    <span style="color:#1f6b43;font-weight:600;">● {n_prof_ok} đạt chuẩn</span> ·
                    <span style="color:#c97a18;font-weight:600;">● {n_below_target} biên mỏng</span><br/>
                    <span style="color:#b83a48;font-weight:600;">● {n_loss} đang lỗ</span> ·
                    <span style="color:#64748b;">● {n_inc + n_ndef + n_rev_blk} chờ bổ sung</span>
                </div>
                <div class="miq-foot">Phân loại loại trừ lẫn nhau</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

if not ov["by_currency"]:
    st.warning("Chưa có SKU nào đủ điều kiện tổng hợp theo bộ lọc hiện tại.")

# 2 Cột phân tích Editorial: Phổ phân bổ SKU & Đối soát ăn mòn doanh thu
col_left, col_right = st.columns(2, gap="large")

with col_left:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Phân Bố Biên Lợi Nhuận Theo Nhóm SKU")
    st.caption("Biểu đồ cho biết danh mục đang có bao nhiêu SKU đạt chuẩn, biên mỏng, thua lỗ hoặc chưa đủ dữ liệu (các trạng thái loại trừ lẫn nhau).")
    c.distribution([
        ("Có lãi đạt mục tiêu", n_prof_ok, "#1f6b43"),
        ("Lãi mỏng (dưới mục tiêu)", n_below_target, "#eab308"),
        ("Đang thua lỗ (<0%)", n_loss, "#b83a48"),
        ("Thiếu giá vốn / chưa đủ dữ liệu", n_inc + n_ndef + n_rev_blk, "#cbd5e1"),
        ("Không phát sinh đơn trong kỳ", n_nosales, "#e2e8f0"),
    ])
    m1, m2, m3 = st.columns(3)
    m1.metric("Nhóm đạt chuẩn", f"{n_prof_ok} SKU", c.vnd(prof_ok_sum))
    m2.metric("Nhóm biên mỏng", f"{n_below_target} SKU", c.vnd(below_target_sum))
    m3.metric("Nhóm đang lỗ", f"{n_loss} SKU", c.vnd(loss_sum), delta_color="inverse")
    st.markdown("</div>", unsafe_allow_html=True)

with col_right:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Đối Soát Chi Phí & Ăn Mòn Doanh Thu")
    st.caption("Theo dõi lần lượt doanh thu hợp lệ bị trừ qua giá vốn và các thành phần phí để đi đến lợi nhuận ròng cuối cùng.")

    el_rs = [r for r in rs if r.eligible and r.revenue and r.revenue > 0]
    tot_rev = sum((r.revenue for r in el_rs), Z)
    tot_cogs = sum(((r.cogs or Z) - (r.cogs_reversal or Z) for r in el_rs), Z)
    tot_comm = sum((r.event_costs.get("commission", Z) + r.event_costs.get("service_fee", Z) for r in el_rs), Z)
    tot_ship = sum((r.event_costs.get("shipping_seller", Z) + r.event_costs.get("carrier_shipping", Z) for r in el_rs), Z)
    tot_other = sum((sum((v for k, v in r.event_costs.items() if k not in ("commission", "service_fee", "shipping_seller", "carrier_shipping")), Z) for r in el_rs), Z)
    tot_prof = sum((r.scoped_profit for r in el_rs), Z)

    if tot_rev > 0:
        leak_rows = [
            ("Giá vốn hàng bán (COGS)", tot_cogs, "#334155"),
            ("Phí sàn & Dịch vụ (Hoa hồng, Freeship/Voucher)", tot_comm, "#64748b"),
            ("Phí vận chuyển người bán chịu", tot_ship, "#f59e0b"),
            ("Chi phí tiếp thị & Điều chỉnh khác", tot_other, "#fb7185"),
            ("Lợi nhuận ròng còn lại", tot_prof, "#1f6b43" if tot_prof >= 0 else "#b83a48"),
        ]
        for label_row, val_row, color_hex in leak_rows:
            pct_val = max(0.0, min(100.0, float(val_row / tot_rev) * 100))
            st.markdown(
                f"""
                <div style="margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; font-size:12.5px; margin-bottom:3px;">
                        <span style="color:#334155; font-weight:500;">{label_row}</span>
                        <span style="color:#0f172a; font-weight:600;">{float(val_row / tot_rev)*100:.1f}% <span style="color:#64748b; font-weight:400;">· {c.vnd(val_row)}</span></span>
                    </div>
                    <div style="width:100%; height:6px; background:#f1f5f9; border-radius:999px; overflow:hidden;">
                        <div style="width:{pct_val:.1f}%; height:100%; background:{color_hex}; border-radius:999px;"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("Chưa có doanh thu hợp lệ để phân rã cơ cấu chi phí.")
    st.markdown("</div>", unsafe_allow_html=True)

# Biểu đồ Top 5 & Bottom 5 đóng góp lợi nhuận
el_sorted = sorted([r for r in rs if r.eligible], key=lambda r: r.scoped_profit)
if el_sorted:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Top Sản Phẩm Đóng Góp & Làm Hao Hụt Lợi Nhuận Nhiều Nhất")
    st.caption("Biểu đồ hiển thị 5 sản phẩm tạo ra nhiều lợi nhuận nhất và 5 sản phẩm làm giảm lợi nhuận nhiều nhất. Các thanh màu đỏ bên trái thể hiện SKU đang thua lỗ.")
    pick = el_sorted if len(el_sorted) <= 10 else el_sorted[:5] + el_sorted[-5:]
    bars_data = [(f"{a.name(r.key)} ({r.key[0].title()} · {r.key[2]})", r.scoped_profit) for r in reversed(pick)]
    c.diverging_bars(bars_data)
    st.markdown("</div>", unsafe_allow_html=True)

if ov["shared_unallocated_costs"]:
    tot_unalloc = sum(D(x[2]) for x in ov["shared_unallocated_costs"])
    st.info(
        f"Có **{len(ov['shared_unallocated_costs'])} khoản chi phí cấp Shop / Chiến dịch** chưa có cơ sở phân bổ xuống từng SKU (tổng **{c.vnd(tot_unalloc)}**). "
        "Hệ thống hiển thị riêng để tránh làm sai lệch biên lợi nhuận từng sản phẩm."
    )

# 3 Thẻ Phát hiện Chẩn đoán Ưu tiên
st.subheader("Phát Hiện Chẩn Đoán Ưu Tiên")
st.caption("Các vấn đề được sắp xếp theo mức độ tác động trực tiếp đến hiệu quả tài chính của cửa hàng.")

visible_keys = {r.key for r in rs}
priority_order = {"R01": 1, "R05": 2, "R03": 3, "R04": 4, "R06": 5, "R09": 6, "R02": 7, "R07": 8, "R08": 9}
grouped = {}
for f in a.diag.findings:
    if f.sku_key in visible_keys:
        title_clean = f.issue.split("(")[0].strip()
        grouped.setdefault((priority_order.get(f.rule_id, 99), f.rule_id, title_clean), []).append(f)

if not grouped:
    st.success("Không phát hiện cảnh báo bất thường nào trên tập SKU đang hiển thị.")
else:
    top_groups = sorted(grouped.items())[:3]
    cols_p = st.columns(len(top_groups), gap="medium")
    for idx, ((_, rid, title_clean), fs) in enumerate(top_groups):
        sample_f = fs[0]
        is_loss = rid == "R01"
        badge_cls = "miq-badge-err" if is_loss else "miq-badge-warn"
        with cols_p[idx]:
            st.markdown(
                f"""
                <div class="miq-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                        <span class="{badge_cls}">{len(fs)} SKU bị ảnh hưởng</span>
                        <span style="font-size:12px; font-weight:600; color:#0f172a;">{a.name(sample_f.sku_key)}</span>
                    </div>
                    <div style="font-weight:700; font-size:14.5px; color:#0f172a; margin-bottom:6px;">{title_clean}</div>
                    <div style="font-size:12.5px; color:#475569; line-height:1.5; margin-bottom:10px;">{sample_f.interpretation[:180]}{'...' if len(sample_f.interpretation) > 180 else ''}</div>
                    <div style="font-size:12px; color:#1f6b43; font-weight:500; border-top:1px solid #f1f5f9; padding-top:8px;">
                        💡 {sample_f.suggested_action or 'Cần theo dõi thêm dữ liệu.'}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button(f"Xem chi tiết {a.name(sample_f.sku_key)} →", key=f"ov_go_{rid}_{idx}", use_container_width=True):
                st.session_state.sku = key_str(sample_f.sku_key)
                st.switch_page("views/detail.py")
'''

# 4. views/skus.py — Danh mục & Xếp hạng SKU (Top 5 / Top 10 / Top 20 / Tất cả + Góc nhìn nhanh + Cột Chẩn đoán chính)
SKUS_PY = '''import pandas as pd
import streamlit as st
from decimal import Decimal as D
from marginiq.models import ResultStatus
from ui import components as c
from ui.state import require_analysis, key_str

Z = D(0)
a = require_analysis()

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">SKU PORTFOLIO & RANKING</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Danh Mục & Xếp Hạng Hiệu Quả SKU</h1>
        <div style="font-size:13px; color:#64748b;">Xác định nhanh Top sản phẩm tạo ra nhiều lợi nhuận nhất và nhóm sản phẩm cần ưu tiên xử lý.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Bộ lọc cơ bản
rs = c.shared_filters(a, show_search=True)

# Khu vực Xếp hạng sản phẩm (Top 5 / Top 10 / Top 20 / Tất cả)
st.markdown("#### Xếp hạng & Lọc nhóm ưu tiên")
f1, f2, f3, f4, f5 = st.columns([1.4, 1.1, 1.1, 1.2, 1.2])

with f1:
    quick_view = st.selectbox(
        "Góc nhìn nhanh",
        [
            "Tùy chỉnh theo bộ lọc",
            "🏆 Top đóng góp lợi nhuận thực tế",
            "🚨 Nhóm cần ưu tiên xử lý (Lỗ / Biên mỏng)",
            "⚠️ Nhóm thiếu dữ liệu (Chưa thể kết luận)",
        ],
    )
with f2:
    rank_by = st.selectbox("Tiêu chí xếp hạng", ["Lợi nhuận", "Biên lợi nhuận", "Doanh thu"])
with f3:
    top_n_label = st.selectbox("Số lượng hiển thị", ["Top 5", "Top 10", "Top 20", "Tất cả"], index=1)
with f4:
    order_dir = st.selectbox("Chiều xếp hạng", ["Cao nhất", "Thấp nhất"])
with f5:
    min_orders = st.number_input("Số đơn tối thiểu", min_value=0, max_value=500, value=3 if rank_by == "Biên lợi nhuận" else 0, step=1)

# Map chẩn đoán chính cho từng SKU
findings_by_sku = {}
for f in a.diag.findings:
    findings_by_sku.setdefault(f.sku_key, []).append(f)


def primary_diagnosis(r) -> str:
    if not r.eligible:
        if r.status == ResultStatus.INCOMPLETE:
            return "Thiếu giá vốn hoặc phạm vi phí chưa xác nhận"
        if r.status == ResultStatus.NOT_DEFINED:
            return "Chưa liên kết mã sản phẩm nội bộ"
        if r.status == ResultStatus.NO_SALES:
            return "Không có đơn phát sinh trong kỳ"
        return "Dữ liệu cần đối chiếu lại"
    fs = findings_by_sku.get(r.key, [])
    if not fs:
        return "Hoạt động ổn định · Đạt mục tiêu"
    prio = {"R01": 1, "R05": 2, "R03": 3, "R04": 4, "R09": 5, "R06": 6, "R02": 7, "R07": 8, "R08": 9}
    best = sorted(fs, key=lambda x: prio.get(x.rule_id, 99))[0]
    return best.issue


eligible_rs = [r for r in rs if r.eligible and (r.order_count >= min_orders)]
ineligible_rs = [r for r in rs if not r.eligible]

if quick_view == "🏆 Top đóng góp lợi nhuận thực tế":
    working = sorted([r for r in eligible_rs if r.scoped_profit > 0], key=lambda r: r.scoped_profit, reverse=True)
elif quick_view == "🚨 Nhóm cần ưu tiên xử lý (Lỗ / Biên mỏng)":
    working = sorted(
        [r for r in eligible_rs if r.scoped_profit < 0 or r.key in findings_by_sku],
        key=lambda r: r.scoped_profit,
        reverse=False,
    )
elif quick_view == "⚠️ Nhóm thiếu dữ liệu (Chưa thể kết luận)":
    working = ineligible_rs
else:
    reverse_flag = order_dir == "Cao nhất"
    if rank_by == "Lợi nhuận":
        working = sorted(eligible_rs, key=lambda r: r.scoped_profit, reverse=reverse_flag)
    elif rank_by == "Biên lợi nhuận":
        working = sorted([r for r in eligible_rs if r.margin is not None], key=lambda r: r.margin, reverse=reverse_flag)
    else:
        working = sorted(eligible_rs, key=lambda r: r.revenue or Z, reverse=reverse_flag)

limit_map = {"Top 5": 5, "Top 10": 10, "Top 20": 20, "Tất cả": None}
lim = limit_map[top_n_label]
if lim is not None:
    working = working[:lim]

st.caption(
    f"Đang hiển thị **{len(working)} SKU** (trên tổng số {len(eligible_rs)} SKU đủ điều kiện tính toán). "
    "Các SKU thiếu giá vốn hoặc chưa liên kết được tách riêng để không làm sai lệch bảng xếp hạng."
)

if working:
    table_rows = []
    for r in working:
        net_cogs = (r.cogs or Z) - (r.cogs_reversal or Z) if r.cogs is not None else None
        fee_tot = sum(r.event_costs.values(), Z) if r.eligible else None
        table_rows.append(
            {
                "Nền tảng": r.key[0].title(),
                "SKU": r.key[2],
                "Tên sản phẩm": a.name(r.key),
                "Đơn hàng": r.order_count,
                "Doanh thu": float(r.revenue) if r.revenue is not None else None,
                "Giá vốn": float(net_cogs) if net_cogs is not None else None,
                "Phí & Vận hành": float(fee_tot) if fee_tot is not None else None,
                "Lợi nhuận": float(r.scoped_profit) if r.eligible else None,
                "Biên lợi nhuận": float(r.margin) if r.margin is not None else None,
            }
        )
    df_show = pd.DataFrame(table_rows)
    st.dataframe(
        df_show,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Doanh thu": st.column_config.NumberColumn(format="%.0f đ"),
            "Giá vốn": st.column_config.NumberColumn(format="%.0f đ"),
            "Phí & Vận hành": st.column_config.NumberColumn(format="%.0f đ"),
            "Lợi nhuận": st.column_config.NumberColumn(format="%.0f đ"),
            "Biên lợi nhuận": st.column_config.NumberColumn(format="percent"),
        },
    )

    # Chọn SKU để mở trang Chẩn đoán 5 phần
    c_sel, c_btn = st.columns([3.5, 1.2])
    with c_sel:
        picked_idx = st.selectbox(
            "Chọn một SKU để xem phân rã chi phí chi tiết và khuyến nghị hành động:",
            range(len(working)),
            format_func=lambda idx: f"{working[idx].key[2]} · {a.name(working[idx].key)} ({working[idx].key[0].title()}) — {primary_diagnosis(working[idx])}",
        )
    with c_btn:
        if st.button("Xem chẩn đoán chi tiết →", type="primary", use_container_width=True):
            st.session_state.sku = key_str(working[picked_idx].key)
            st.switch_page("views/detail.py")
else:
    st.info("Không có SKU nào khớp với điều kiện lọc hiện tại.")

if quick_view != "⚠️ Nhóm thiếu dữ liệu (Chưa thể kết luận)" and ineligible_rs:
    with st.expander(f"Có {len(ineligible_rs)} SKU chưa đủ dữ liệu để xếp hạng (được tách riêng)"):
        st.caption("Những sản phẩm này chưa được tính vào bảng xếp hạng để tránh xem nhầm lợi nhuận bằng 0.")
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Nền tảng": r.key[0].title(),
                        "SKU": r.key[2],
                        "Tên sản phẩm": a.name(r.key),
                        "Doanh thu ghi nhận": float(r.revenue) if r.revenue is not None else 0,
                        "Lý do chưa đánh giá": primary_diagnosis(r),
                    }
                    for r in ineligible_rs
                ]
            ),
            hide_index=True,
            use_container_width=True,
            column_config={"Doanh thu ghi nhận": st.column_config.NumberColumn(format="%.0f đ")},
        )
'''

# 5. views/detail.py — Chi tiết chẩn đoán 5 phần (Xóa sạch code JSON thô & mã rule)
DETAIL_PY = '''import pandas as pd
import streamlit as st
from decimal import Decimal as D
from ui import components as c
from ui.state import require_analysis, key_str

Z = D(0)
a = require_analysis()

if not a.results:
    st.info("Chưa có dữ liệu SKU để hiển thị.")
    st.stop()

all_keys = [r.key for r in a.results]
cur_str = st.session_state.get("sku")
cur_key = next((k for k in all_keys if key_str(k) == cur_str), all_keys[0])

picked = st.selectbox(
    "Chọn sản phẩm (SKU) cần phân tích chi tiết:",
    all_keys,
    index=all_keys.index(cur_key),
    format_func=lambda k: f"{k[2]} · {a.name(k)} ({k[0].title()} · {k[1]})",
)
st.session_state.sku = key_str(picked)
r = a.get(picked)

st.markdown(
    f"""
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin:0.75rem 0 1.25rem 0;">
        <div class="miq-eyebrow" style="color:#1f6b43;">{r.key[0]} · {r.key[1]} · MÃ SKU: {r.key[2]}</div>
        <h1 style="font-size:26px; font-weight:700; color:#0f172a; margin:0.25rem 0;">{a.name(r.key)}</h1>
        <div style="font-size:13px; color:#64748b;">Kỳ phân tích: {a.period.start:%d/%m/%Y} – {a.period.end:%d/%m/%Y} · {r.order_count} đơn hàng · {int(r.quantity)} sản phẩm bán ra</div>
    </div>
    """,
    unsafe_allow_html=True,
)

rev = r.revenue or Z
net_cogs = ((r.cogs or Z) - (r.cogs_reversal or Z)) if r.cogs is not None else None
gross_after_cogs = (rev - net_cogs) if net_cogs is not None else None
fee_tot = sum(r.event_costs.values(), Z)

# 4 Thẻ chỉ số tài chính của SKU
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Doanh Thu Hợp Lệ</div>
            <div class="miq-kpi-val">{c.vnd(rev)}</div>
            <div class="miq-sub">Đơn giá bình quân: {c.vnd(rev / max(r.quantity, D(1)))}/sp</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k2:
    cogs_share = f"{float(net_cogs / rev)*100:.1f}% doanh thu" if (net_cogs is not None and rev > 0) else "Chưa có giá vốn"
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Giá Vốn Hàng Bán</div>
            <div class="miq-kpi-val">{c.vnd(net_cogs) if net_cogs is not None else 'Chưa nhập'}</div>
            <div class="miq-sub">{cogs_share}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k3:
    fee_share = f"{float(fee_tot / rev)*100:.1f}% doanh thu" if rev > 0 else "—"
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Tổng Phí & Vận Hành</div>
            <div class="miq-kpi-val">{c.vnd(fee_tot)}</div>
            <div class="miq-sub">{fee_share}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with k4:
    prof_txt = c.vnd(r.scoped_profit) if r.eligible else "Chưa đủ dữ liệu"
    prof_col = ("#1f6b43" if r.scoped_profit >= 0 else "#b83a48") if r.eligible else "#64748b"
    marg_txt = f"Biên lợi nhuận: {c.pct(r.margin)}" if r.margin is not None else "Cần bổ sung giá vốn / phí"
    st.markdown(
        f"""
        <div class="miq-card">
            <div class="miq-eyebrow">Lợi Nhuận Ròng Trong Phạm Vi</div>
            <div class="miq-kpi-val" style="color:{prof_col};">{prof_txt}</div>
            <div class="miq-sub">{marg_txt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

col_breakdown, col_diag = st.columns([1.05, 1.35], gap="large")

with col_breakdown:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Cấu Trúc Lợi Nhuận Từng Thành Phần")
    st.caption("Phân rã chi tiết từ Doanh thu hợp lệ qua từng khoản chi phí để thấy khoản nào đang tiêu hao lợi nhuận.")

    comp_labels = {
        "commission": "Phí hoa hồng sàn",
        "service_fee": "Phí dịch vụ / Freeship & Voucher",
        "shipping_seller": "Phí vận chuyển người bán chịu",
        "carrier_shipping": "Phí vận chuyển đơn vị giao hàng",
        "ads": "Chi phí quảng cáo / tiếp thị",
        "affiliate": "Phí tiếp thị liên kết (Affiliate)",
        "adjustment": "Điều chỉnh / Hoàn phí",
    }

    rows_bd = [{"Thành phần": "Doanh thu hợp lệ", "Giá trị": f"+{c.vnd(rev)}", "Tỷ trọng": "100,0%"}]
    if net_cogs is not None:
        rows_bd.append({"Thành phần": "Giá vốn hàng bán", "Giá trị": f"-{c.vnd(net_cogs)}", "Tỷ trọng": f"{float(net_cogs/rev)*100:.1f}%" if rev > 0 else "—"})
        rows_bd.append({"Thành phần": "Còn lại sau giá vốn", "Giá trị": c.vnd(gross_after_cogs), "Tỷ trọng": f"{float(gross_after_cogs/rev)*100:.1f}%" if rev > 0 else "—"})
    for k_comp, v_comp in sorted(r.event_costs.items(), key=lambda x: x[1], reverse=True):
        if v_comp != 0:
            sign = "-" if v_comp > 0 else "+"
            rows_bd.append(
                {
                    "Thành phần": comp_labels.get(k_comp, k_comp.replace("_", " ").capitalize()),
                    "Giá trị": f"{sign}{c.vnd(abs(v_comp))}",
                    "Tỷ trọng": f"{float(abs(v_comp)/rev)*100:.1f}%" if rev > 0 else "—",
                }
            )
    if r.eligible:
        rows_bd.append({"Thành phần": "Lợi nhuận ròng trong phạm vi", "Giá trị": c.vnd(r.scoped_profit), "Tỷ trọng": c.pct(r.margin)})

    st.dataframe(pd.DataFrame(rows_bd), hide_index=True, use_container_width=True)

    if r.limitations:
        st.warning("**Giới hạn dữ liệu cần lưu ý:** " + "; ".join(r.limitations))
    else:
        st.caption("Dữ liệu doanh thu, giá vốn và phí của sản phẩm này đã được đối chiếu đầy đủ trong phạm vi kỳ báo cáo.")
    st.markdown("</div>", unsafe_allow_html=True)

with col_diag:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Chẩn Đoán & Khuyến Nghị Hành Động")
    st.caption("Mỗi kết luận gồm 5 phần: Vấn đề → Bằng chứng → Phân tích nguyên nhân → Hành động đề xuất → Giới hạn kết luận.")

    fs = a.findings(r.key)
    if not r.eligible:
        st.warning(
            "**Chưa đủ dữ liệu để đánh giá hiệu quả lợi nhuận.**\\n\\n"
            "Sản phẩm này đang thiếu đơn giá vốn hoặc phạm vi phí chưa được xác nhận. "
            "Hệ thống không tự mặc định chi phí bằng 0 để tránh tạo ra kết luận lãi/lỗ sai lệch."
        )
        if st.button("Bổ sung giá vốn cho SKU này ngay →", type="primary"):
            st.session_state["cost_focus_filter"] = "MISSING"
            st.switch_page("views/cost.py")
    elif not fs:
        st.success(
            "**Sản phẩm đang hoạt động hiệu quả và đạt mục tiêu biên lợi nhuận.**\\n\\n"
            "Không ghi nhận dấu hiệu bào mòn chi phí bất thường. Tiếp tục duy trì tồn kho ổn định và theo dõi biến động phí sàn trong kỳ tới."
        )
    else:
        for f in fs:
            lvl = getattr(f, "action_level", "ACTIONABLE")
            if lvl == "INSUFFICIENT_DATA":
                badge = '<span class="miq-badge-muted">Chưa đủ dữ liệu để hành động</span>'
            elif lvl == "MONITOR":
                badge = '<span class="miq-badge-warn">Tín hiệu cần theo dõi</span>'
            else:
                badge = '<span class="miq-badge-err">Có cơ sở đề xuất hành động</span>'

            ev_summary = f.evidence.get("Tóm tắt tài chính") or " · ".join(f"{k}: {v}" for k, v in f.evidence.items())
            lim_txt = "; ".join(f.limitations) if f.limitations else "Không có giới hạn dữ liệu đáng kể trong phạm vi đã chọn."

            st.markdown(
                f"""
                <div style="border:1px solid #eaedf1; border-radius:10px; padding:14px 16px; margin-bottom:12px; background:#fcfdfe;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <span style="font-weight:700; font-size:15px; color:#0f172a;">{f.issue}</span>
                        {badge}
                    </div>
                    <div style="font-size:12.5px; color:#334155; margin-bottom:6px;"><b>Bằng chứng:</b> {ev_summary}</div>
                    <div style="font-size:12.5px; color:#334155; margin-bottom:6px;"><b>Phân tích nguyên nhân:</b> {f.interpretation}</div>
                    <div style="font-size:12.5px; color:#1f6b43; font-weight:500; margin-bottom:6px;"><b>Hành động đề xuất:</b> {f.suggested_action or 'Tiếp tục quan sát thêm dữ liệu.'}</div>
                    <div style="font-size:11.5px; color:#64748b;"><b>Giới hạn kết luận:</b> {lim_txt}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown("</div>", unsafe_allow_html=True)
'''

# 6. views/compare.py — So sánh kênh sạch mã nội bộ
COMPARE_PY = '''import pandas as pd
import streamlit as st
from marginiq.comparison import CompareStatus
from ui import components as c
from ui.state import analysis

a = analysis()
st.markdown(
    """
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">CROSS-CHANNEL COMPARISON</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">So Sánh Hiệu Quả Giữa Shopee & TikTok Shop</h1>
        <div style="font-size:13px; color:#64748b;">Chỉ so sánh các sản phẩm đã liên kết cùng mã nội bộ và chuẩn hóa cùng kỳ, cùng cơ sở doanh thu.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not a.comparisons:
    st.info("Cần dữ liệu bán hàng của ít nhất hai nền tảng để thực hiện đối chiếu.")
    if st.button("Mở trang Nạp & Ánh xạ báo cáo"):
        st.switch_page("views/data.py")
    st.stop()

TONE = {
    CompareStatus.COMPARABLE: ("Đủ điều kiện so sánh chuẩn", "g"),
    CompareStatus.PARTIAL: ("So sánh một phần", "y"),
    CompareStatus.NOT_COMPARABLE: ("Chưa đủ điều kiện so sánh", "r"),
}

for A, B, cmp in a.comparisons:
    lb, tn = TONE[cmp.status]
    c.html(f'<div class="sku-head"><div class="mq-h2" style="margin:0">{A.title()} so với {B.title()}</div>{c.tag(lb, tn)}</div>')
    for r in cmp.reasons:
        c.note(r, "r" if cmp.status == CompareStatus.NOT_COMPARABLE else "")
    if cmp.pairs:
        rows = []
        for pid, (x, y) in sorted(cmp.pairs.items()):
            gap = x.margin - y.margin
            better = A.title() if x.margin > y.margin else (B.title() if y.margin > x.margin else "Tương đương")
            rows.append(
                {
                    "Mã nội bộ": pid,
                    "Tên sản phẩm": a.name(x.key),
                    f"Biên {A.title()}": float(x.margin),
                    f"Biên {B.title()}": float(y.margin),
                    "Chênh lệch biên": float(gap),
                    f"Lợi nhuận {A.title()}": float(x.scoped_profit),
                    f"Lợi nhuận {B.title()}": float(y.scoped_profit),
                    "Kênh hiệu quả hơn": better if abs(gap) >= 0.03 else "Cân bằng",
                }
            )
        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True,
            column_config={k: st.column_config.NumberColumn(format="percent") for k in rows[0] if k.startswith("Biên") or k == "Chênh lệch biên"}
            | {k: st.column_config.NumberColumn(format="%.0f đ") for k in rows[0] if k.startswith("Lợi nhuận")},
        )
        st.caption("Độ chênh lệch phản ánh khác biệt về giá bán thực thu, phí sàn và trợ giá vận chuyển của từng nền tảng.")
    elif cmp.status != CompareStatus.NOT_COMPARABLE:
        st.info("Chưa có sản phẩm nào được liên kết mã nội bộ ở cả hai kênh.")
'''

# 7. views/cost.py — Hỗ trợ điều hướng trực tiếp tới SKU thiếu giá vốn / chưa liên kết
COST_PY = '''from datetime import date
import pandas as pd
import streamlit as st

from marginiq.ingest import slug
from marginiq.store import MANUAL_ID
from ui import components as c
from ui.state import analysis, workspace

ws = workspace()
a = analysis()

st.markdown(
    """
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">PRODUCT & COST CATALOG</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Danh Mục Sản Phẩm & Giá Vốn</h1>
        <div style="font-size:13px; color:#64748b;">Liên kết SKU trên từng sàn với mã sản phẩm nội bộ và cập nhật đơn giá vốn để tính lợi nhuận chính xác.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not a.results:
    st.info("Chưa có danh sách SKU từ dữ liệu bán hàng. Vui lòng nạp báo cáo bán hàng trước.")
    if st.button("Mở trang Nạp & Ánh xạ báo cáo"):
        st.switch_page("views/data.py")
    st.stop()

cat, end = a.catalog, a.period.end
rows = []
for r in sorted(a.results, key=lambda r: r.key):
    iid, rec = cat.resolve(*r.key, end)
    rows.append(
        {
            "Nền tảng": r.key[0],
            "Shop": r.key[1],
            "SKU": r.key[2],
            "Tên": a.name(r.key),
            "Mã nội bộ": iid or "",
            "Giá vốn/đơn vị": float(rec.unit_cost) if rec and rec.unit_cost is not None else None,
            "Tiền tệ": (rec.currency if rec else (r.currency or "VND")),
            "Hiệu lực từ": rec.effective_from if rec else date(end.year, 1, 1),
        }
    )
orig = pd.DataFrame(rows)
if "cost_edit_base" not in st.session_state or st.session_state.get("cost_rev") != ws.rev():
    st.session_state.cost_edit_base, st.session_state.cost_rev = orig, ws.rev()
base = st.session_state.cost_edit_base

n_unmapped = int((base["Mã nội bộ"] == "").sum())
n_nocost = int(base["Giá vốn/đơn vị"].isna().sum())
c.kpis(
    [
        ("Tổng số SKU", str(len(base)), ""),
        ("Chưa có mã nội bộ", str(n_unmapped), "Cần liên kết để so sánh đa kênh"),
        ("Thiếu đơn giá vốn", str(n_nocost), "Không tự mặc định bằng 0"),
    ]
)

default_filter = st.session_state.pop("cost_focus_filter", "ALL")
filter_mode = st.radio(
    "Chế độ hiển thị danh mục:",
    ["ALL", "MISSING"],
    index=1 if default_filter == "MISSING" else 0,
    horizontal=True,
    format_func=lambda x: "Tất cả sản phẩm" if x == "ALL" else f"⚠️ Chỉ hiển thị SKU thiếu giá vốn hoặc mã nội bộ ({n_unmapped + n_nocost} dòng)",
)

if n_unmapped > 0 and st.button("Tự động điền Mã nội bộ = Mã SKU cho các dòng đang trống"):
    base = base.copy()
    base.loc[base["Mã nội bộ"] == "", "Mã nội bộ"] = base["SKU"]
    st.session_state.cost_edit_base = base
    st.session_state.cost_ed_n = st.session_state.get("cost_ed_n", 0) + 1
    st.rerun()

view_df = base[(base["Mã nội bộ"] == "") | (base["Giá vốn/đơn vị"].isna())] if filter_mode == "MISSING" else base

ed = st.data_editor(
    view_df,
    hide_index=True,
    use_container_width=True,
    disabled=["Nền tảng", "Shop", "SKU"],
    key=f"cost_ed_{filter_mode}_{st.session_state.get('cost_ed_n', 0)}",
    column_config={
        "Giá vốn/đơn vị": st.column_config.NumberColumn(min_value=0, format="%.0f"),
        "Hiệu lực từ": st.column_config.DateColumn(),
    },
)

if st.button("Lưu thay đổi danh mục", type="primary"):
    manual = {k: b for bid, k, b in ws.facts("cost", active_only=False) if bid == MANUAL_ID}
    n = 0
    orig_idx = orig.set_index(["Nền tảng", "Shop", "SKU"])
    for _, new in ed.iterrows():
        iid = str(new["Mã nội bộ"] or "").strip()
        if not iid:
            continue
        old = orig_idx.loc[(new["Nền tảng"], new["Shop"], new["SKU"])]
        same = all((new[k] == old[k]) or (pd.isna(new[k]) and pd.isna(old[k])) for k in ("Mã nội bộ", "Giá vốn/đơn vị", "Tiền tệ", "Hiệu lực từ", "Tên"))
        if same:
            continue
        ef = pd.to_datetime(new["Hiệu lực từ"]).date().isoformat()
        uc = None if pd.isna(new["Giá vốn/đơn vị"]) else str(new["Giá vốn/đơn vị"])
        manual[f"{new['Nền tảng']}|{new['Shop']}|{new['SKU']}|{ef}"] = dict(
            internal_id=iid,
            platform=new["Nền tảng"],
            shop=new["Shop"],
            sku=new["SKU"],
            name=new["Tên"],
            unit_cost=uc,
            currency=new["Tiền tệ"],
            effective_from=ef,
            weight=None,
            source="manual",
        )
        n += 1
    ws.upsert_batch(
        dict(id=MANUAL_ID, shop="*", platform="*", family="CO-01", role="COST_CATALOG", file_name="Nhập tay", file_hash="manual", n_rows=len(manual)),
        [("cost", k, v) for k, v in manual.items()],
    )
    st.toast(f"Đã lưu {n} cập nhật giá vốn")
    st.rerun()
'''

# 8. views/data.py — Chia 2 khu vực Shopee / TikTok Shop rõ ràng + Bôi đỏ trực tiếp dòng thiếu cột + Xóa mã kỹ thuật/hash
DATA_PY = '''from datetime import date
import json
import pandas as pd
import streamlit as st

from marginiq.importer import inspect_file, read_table, top_rows
from marginiq.ingest import distinct_values, is_summary_fee_label, process, satisfied, slug
from marginiq.mapping import Mapping, from_json, reuse, suggest, validate_mapping
from marginiq.roles import (
    EVENT_TYPES,
    FAMILIES,
    FAMILY_DEFAULT_ROLE,
    PARTIES,
    QUANTITY_MODES,
    RESTOCKS,
    ROLES,
    STATUS_MEANINGS,
    labels,
    spec,
)
from marginiq.service import import_batch
from ui import components as c
from ui.state import workspace

ws = workspace()

st.markdown(
    """
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#1f6b43;">DATA INTAKE & MAPPING</div>
        <h1 style="font-size:28px; font-weight:700; color:#0f172a; margin:0.25rem 0;">Nạp & Ánh Xạ Báo Cáo Đa Kênh</h1>
        <div style="font-size:13px; color:#64748b;">Chọn nền tảng, tải nhiều tệp cùng lúc và xác nhận các cột dữ liệu cần thiết.</div>
    </div>
    """,
    unsafe_allow_html=True,
)

STEPS = ["1. Chọn kênh & Tải tệp", "2. Kiểm tra bảng", "3. Xác nhận cột", "4. Lưu nguồn"]
bs = ws.list_batches()

if bs:
    with st.expander(f"Danh sách {len(bs)} nguồn dữ liệu đã nạp trong phiên", expanded=False):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Trạng thái": "Đang dùng" if b["active"] else "Tạm tắt",
                        "Nền tảng": b["platform"],
                        "Shop": b["shop"],
                        "Loại báo cáo": FAMILIES.get(b["family"], b["family"]),
                        "Tệp nguồn": b["file_name"],
                        "Sheet": b["sheet"],
                        "Kỳ báo cáo": f"{b['period_start']} → {b['period_end']}" if b["period_start"] else "—",
                        "Số dòng hợp lệ": b["n_facts"],
                    }
                    for b in bs
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )
        sel = st.selectbox(
            "Chọn nguồn muốn quản lý:",
            [b["id"] for b in bs],
            format_func=lambda i: next(f"{b['platform']} · {b['file_name']} [{b['sheet']}]" for b in bs if b["id"] == i),
        )
        b = next(x for x in bs if x["id"] == sel)
        x1, x2, _ = st.columns([1, 1, 4])
        if x1.button("Tạm tắt" if b["active"] else "Bật lại"):
            ws.set_active(sel, not b["active"])
            st.rerun()
        if x2.button("Xóa nguồn này"):
            ws.delete_batch(sel)
            st.rerun()

staged_files = st.session_state.setdefault("staged_files", {})
wz = st.session_state.setdefault("wz", {"step": 0})
c.stepper(STEPS, wz["step"], wz["step"])


def go(n):
    wz["step"] = n
    st.rerun()


s = wz["step"]
if s == 0:
    plat_choice = st.radio(
        "Chọn khu vực nền tảng làm việc:",
        ["SHOPEE", "TIKTOK"],
        index=0 if wz.get("platform", "SHOPEE") == "SHOPEE" else 1,
        horizontal=True,
        format_func=lambda x: "🛍️ Shopee Vietnam" if x == "SHOPEE" else "🎵 TikTok Shop",
    )

    col_up, col_cfg = st.columns([1.4, 1], gap="large")
    with col_up:
        st.markdown(f"#### Tải báo cáo cho {'Shopee' if plat_choice == 'SHOPEE' else 'TikTok Shop'}")
        ups = st.file_uploader(
            "Kéo thả một hoặc nhiều tệp Excel/CSV vào đây",
            type=["xlsx", "csv"],
            accept_multiple_files=True,
            key=f"up_{plat_choice}",
        )
        if ups:
            for u in ups:
                fh, fp = ws.save_file(u.getvalue(), u.name)
                staged_files[fh] = {"hash": fh, "name": u.name, "path": str(fp), "platform": plat_choice}
        for b_item in bs:
            if b_item["file_hash"] != "manual":
                staged_files.setdefault(
                    b_item["file_hash"],
                    {
                        "hash": b_item["file_hash"],
                        "name": b_item["file_name"],
                        "path": str(ws.file_path(b_item["file_hash"], b_item["file_name"])),
                        "platform": b_item["platform"],
                    },
                )

        chosen_h = ""
        if staged_files:
            chosen_h = st.selectbox(
                f"Chọn tệp cần cấu hình ({len(staged_files)} tệp sẵn sàng):",
                list(staged_files),
                format_func=lambda h: staged_files[h]["name"],
            )
        else:
            st.info("Chưa có tệp nào được tải lên. Hãy kéo thả tệp báo cáo bán hàng, phí sàn hoặc danh mục giá vốn ở khung trên.")

    with col_cfg:
        st.markdown("#### Mục đích & Phạm vi tệp")
        fam_opts = ["SALES-01", "FIN-02", "COST-03", "RET-04", "PROMO-05", "SHIP-06"]
        fam = st.selectbox(
            "Nhóm dữ liệu của tệp này:",
            fam_opts,
            format_func=lambda k: FAMILIES[k],
            index=fam_opts.index(wz.get("family", "SALES-01")) if wz.get("family") in fam_opts else 0,
        )
        role = FAMILY_DEFAULT_ROLE[fam]
        shop = st.text_input(
            "Mã gian hàng (Shop ID):",
            wz.get("shop", "*" if role == "COST_CATALOG" else ("demo-sp" if plat_choice == "SHOPEE" else "demo-tt")),
        )
        if role == "SALES_LINES":
            d1, d2 = st.columns(2)
            ps = d1.date_input("Từ ngày:", wz.get("p_start") or date(2026, 11, 1))
            pe = d2.date_input("Đến ngày:", wz.get("p_end") or date(2026, 11, 30))
            cm = st.checkbox("Xác nhận tệp này phủ đầy đủ khoảng ngày trên", wz.get("complete", True))
        else:
            ps = pe = None
            cm = False

    if chosen_h and shop.strip():
        item = staged_files[chosen_h]
        if st.button("Tiếp tục kiểm tra cấu trúc tệp →", type="primary"):
            wz.update(
                step=1,
                fee_bulk=False,
                path=item["path"],
                hash=item["hash"],
                name=item["name"],
                platform=plat_choice,
                family=fam,
                role=role,
                shop=shop.strip(),
                date_basis="ORDER_DATE",
                p_start=ps,
                p_end=pe,
                complete=cm,
                sheet=None,
                header=None,
                prefill=None,
                encoding=None,
                delimiter=None,
            )
            st.rerun()

elif s == 1:
    info = inspect_file(wz["path"])
    if info.status == "BLOCKED":
        st.error("Không thể đọc tệp này. Vui lòng kiểm tra lại định dạng tệp Excel/CSV.")
        if st.button("Quay lại"):
            go(0)
    else:
        names = [x.name for x in info.sheets]
        sh = st.selectbox("Chọn Sheet chứa dữ liệu:", names, index=names.index(wz["sheet"]) if wz.get("sheet") in names else 0)
        si = next(x for x in info.sheets if x.name == sh)
        hr = st.number_input("Dòng chứa tên cột (tiêu đề):", 1, 50, wz.get("header") or (si.header_candidates[0] if si.header_candidates else 1))
        t = read_table(wz["path"], sh, int(hr))
        preview_rows = top_rows(wz["path"], sh, limit=int(hr) + 5)
        if len(preview_rows) > int(hr):
            st.dataframe(pd.DataFrame(preview_rows[int(hr):], columns=t.headers), hide_index=True, use_container_width=True)
        st.caption(f"Nhận diện được {len(t.rows)} dòng dữ liệu (thông tin cá nhân khách hàng đã được tự động che ẩn).")
        wz.update(sheet=sh, header=int(hr))
        b1, b2, _ = st.columns([1, 1.3, 4])
        if b1.button("← Quay lại"):
            go(0)
        if b2.button("Tiếp tục xác nhận cột →", type="primary"):
            go(2)

elif s == 2:
    role, plat, shop, fam = wz["role"], wz["platform"], wz["shop"], wz["family"]
    t = read_table(wz["path"], wz["sheet"], wz["header"])
    saved = wz.get("prefill") or ws.get_settings(f"map|{plat}|{shop}|{fam}|{role}", {})
    m0 = reuse(from_json(saved), t.headers)[0] if saved else None
    lab = labels(role)
    P = dict(m0.params) if m0 else {}
    aliases = {k: [k, lab[k]] for k in lab}
    base = m0.assignments if m0 else suggest(t.headers, aliases).assignments

    wide = False
    if role == "FEE_EVENTS":
        wide_choice = st.radio(
            "Cách bố trí cột phí trong tệp:",
            ["long", "wide"],
            index=["long", "wide"].index(P.get("fee_layout", "long")),
            horizontal=True,
            format_func=lambda x: "Mỗi dòng là một loại phí" if x == "long" else "Mỗi loại phí nằm ở một cột riêng",
        )
        P["fee_layout"] = wide_choice
        wide = wide_choice == "wide"

    fields = {k: v for k, v in spec(role).items() if not (wide and k in ("fee_type", "fee_amount"))}
    opts = ["— chưa chọn —"] + t.headers
    chosen = {}
    missing_req = []

    cols = st.columns(2, gap="large")
    for i, k in enumerate(fields):
        is_req = bool(fields[k][0])
        with cols[i % 2]:
            v = st.selectbox(
                lab[k] + (" *" if is_req else ""),
                opts,
                index=opts.index(base[k]) if base.get(k) in opts else 0,
                key=f"mp|{wz['hash'][:6]}|{role}|{k}",
            )
            if v != opts[0]:
                chosen[k] = v
            elif is_req:
                missing_req.append(lab[k])
                st.markdown(
                    f'<div class="miq-field-error">Chưa xác định cột chứa <b>{lab[k]}</b>. Hãy chọn cột tương ứng ở danh sách trên.</div>',
                    unsafe_allow_html=True,
                )

    q1, q2, q3 = st.columns(3)
    P["locale"] = q1.selectbox("Định dạng số:", ["en", "vi"], index=["en", "vi"].index(P.get("locale", "en")), format_func=lambda x: "1,234.5" if x == "en" else "1.234,5")
    dfm = {"": "Tự nhận (yyyy-mm-dd)", "%d/%m/%Y": "dd/mm/yyyy", "%m/%d/%Y": "mm/dd/yyyy"}
    P["date_format"] = q2.selectbox("Định dạng ngày:", list(dfm), index=list(dfm).index(P.get("date_format", "")), format_func=lambda k: dfm[k])
    if "currency" not in chosen:
        P["fixed_currency"] = q3.text_input("Tiền tệ mặc định:", P.get("fixed_currency", "VND"))

    if role in ("FEE_EVENTS", "SHIPPING_EVENTS"):
        P["sign"] = st.radio(
            "Quy ước dấu số tiền phí:",
            ["cost_positive", "cost_negative"],
            index=["cost_positive", "cost_negative"].index(P.get("sign", "cost_positive")),
            horizontal=True,
            format_func=lambda x: "Số dương là chi phí người bán chịu" if x == "cost_positive" else "Số âm là khoản trừ chi phí",
        )

    if role == "FEE_EVENTS":
        if wide:
            P["fee_columns"] = st.multiselect("Chọn các cột chứa khoản phí:", t.headers, default=[x for x in P.get("fee_columns", []) if x in t.headers])
            vals = P["fee_columns"]
        else:
            vals = distinct_values(t, chosen["fee_type"]) if "fee_type" in chosen else []
        if vals:
            prior = P.get("fee_type_map", {})
            if not wz.get("fee_bulk") and st.button("Gán nhanh 'SELLER' (Người bán chịu) cho tất cả phí chi tiết"):
                wz["fee_bulk"] = True
                st.rerun()
            rows_fee = []
            for v in vals:
                is_sum = is_summary_fee_label(v)
                def_et = "IGNORE" if is_sum else "FEE"
                def_party = "UNKNOWN" if is_sum else ("SELLER" if wz.get("fee_bulk") else "UNKNOWN")
                rows_fee.append(
                    {
                        "Khoản mục trong tệp": v,
                        "Phân loại": prior.get(v, {}).get("event_type", def_et),
                        "Bên chịu": prior.get(v, {}).get("party", def_party),
                        "Nhóm chuẩn hóa": prior.get(v, {}).get("component", slug(v)),
                    }
                )
            ed = st.data_editor(
                pd.DataFrame(rows_fee),
                hide_index=True,
                use_container_width=True,
                disabled=["Khoản mục trong tệp"],
                key=f"fm|{wz['hash'][:6]}|{len(vals)}|{bool(wz.get('fee_bulk'))}",
                column_config={"Phân loại": st.column_config.SelectboxColumn(options=EVENT_TYPES), "Bên chịu": st.column_config.SelectboxColumn(options=PARTIES)},
            )
            P["fee_type_map"] = {r["Khoản mục trong tệp"]: dict(event_type=r["Phân loại"], party=r["Bên chịu"], component=r["Nhóm chuẩn hóa"]) for _, r in ed.iterrows()}

    confirm = st.checkbox("Tôi xác nhận các cột ánh xạ trên đã chính xác", wz.get("confirm", False))
    wz["confirm"] = confirm
    m = Mapping(plat, shop, fam, "v1", 1, chosen, frozenset(chosen) if confirm else frozenset(), {}, tuple(t.headers), P)
    iss = [i for i in validate_mapping(m, fields, satisfied(m)) if not (i[0] == "MAP-CON-02" and not confirm)]

    if missing_req:
        st.markdown(f"<div style='color:#dc2626; font-size:13px; font-weight:500;'>Còn {len(missing_req)} trường bắt buộc cần xác nhận ở phía trên.</div>", unsafe_allow_html=True)

    can_next = bool(confirm and not iss and not missing_req)
    wz["mapping"] = m if can_next else None
    b1, b2, _ = st.columns([1, 1.3, 4])
    if b1.button("← Quay lại"):
        go(1)
    if b2.button("Tiếp tục kiểm tra dữ liệu →", type="primary", disabled=not can_next):
        go(3)

else:
    t = read_table(wz["path"], wz["sheet"], wz["header"])
    res = process(t, wz["role"], wz["mapping"], wz["platform"], wz["shop"])
    n_review = sum(1 for i in res.issues if i.status == "NEEDS_REVIEW")
    n_blocked = sum(1 for i in res.issues if i.status == "BLOCKED")

    c.kpis(
        [
            ("Số dòng đọc được", str(res.n_rows), ""),
            ("Dữ kiện hợp lệ", str(len(res.facts)), "Sẵn sàng lưu vào hệ thống"),
            ("Dòng cần lưu ý", str(n_review), "Tự động đánh dấu để đối chiếu"),
            ("Dòng bị loại bỏ", str(n_blocked), "Trùng lặp hoặc không hợp lệ"),
        ]
    )

    if res.issues:
        with st.expander(f"Xem {len(res.issues)} ghi nhận kiểm tra chất lượng dữ liệu", expanded=False):
            for i in res.issues[:15]:
                st.markdown(f"- {i.detail}")

    b1, b2, _ = st.columns([1, 1.4, 4])
    if b1.button("← Quay lại"):
        go(2)
    if b2.button("Lưu nguồn dữ liệu này", type="primary", disabled=bool(res.blocked)):
        import_batch(
            ws,
            file_hash=wz["hash"],
            file_path=wz["path"],
            file_name=wz["name"],
            platform=wz["platform"],
            shop=wz["shop"],
            family=wz["family"],
            role=wz["role"],
            sheet=wz["sheet"],
            header_row=wz["header"],
            mapping=wz["mapping"],
            period=(wz["p_start"], wz["p_end"]) if wz["role"] == "SALES_LINES" else None,
            complete=wz.get("complete", False),
        )
        st.session_state.wz = {"step": 0}
        st.toast("Đã lưu nguồn dữ liệu thành công")
        st.rerun()
'''


def main():
    write_file("app.py", APP_PY)
    write_file("views/home.py", HOME_PY)
    write_file("views/overview.py", OVERVIEW_PY)
    write_file("views/skus.py", SKUS_PY)
    write_file("views/detail.py", DETAIL_PY)
    write_file("views/compare.py", COMPARE_PY)
    write_file("views/cost.py", COST_PY)
    write_file("views/data.py", DATA_PY)
    print("\nHoàn tất! Bạn hãy quay lại trình duyệt và bấm F5 để trải nghiệm phiên bản mới.")


if __name__ == "__main__":
    main()