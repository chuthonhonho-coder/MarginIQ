import streamlit as st
from marginiq.demo import load_demo
from ui import components as c
from ui.state import analysis, workspace

ws = workspace()
a = analysis()


def clear_workspace_data(w):
    for b in w.list_batches():
        w.delete_batch(b["id"])
    w.set_settings("global", {})


total_checks = len(a.readiness) if a.readiness else 0
passed_checks = sum(1 for x in a.readiness if x["ok"]) if a.readiness else 0
failed_checks = total_checks - passed_checks
has_data = bool(ws.list_batches())

# ==============================================================================
# 1. ASYMMETRIC HERO: CỘT TRÁI MỞ THOÁNG + CỘT PHẢI TIMELINE DỌC 3 BƯỚC
# ==============================================================================
hero_l, hero_r = st.columns([1.65, 1.0], gap="large")

with hero_l:
    badge_html = (
        f'<span style="display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:700; color:#1f6b43; background:#ecfdf5; padding:4px 11px; border-radius:999px;">'
        f'<span style="width:7px; height:7px; border-radius:50%; background:#2E8B57;"></span>Phiên hiện tại: {passed_checks}/{total_checks} tiêu chí đạt</span>'
        if has_data and total_checks > 0
        else '<span style="display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:600; color:#64748b; background:#f1f5f9; padding:4px 11px; border-radius:999px;">Chưa nạp dữ liệu</span>'
    )

    st.markdown(
        c.h(
            f"""
            <div style="padding:0.4rem 0 0.9rem 0;">
                <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:0.75rem;">
                    <span class="miq-eyebrow" style="color:#2E8B57; margin:0; letter-spacing:0.08em;">MARGINIQ · PROFITABILITY DSS</span>
                    {badge_html}
                </div>
                <h1 style="font-size:34px; font-weight:800; color:#263238; margin:0 0 0.85rem 0; line-height:1.18; letter-spacing:-0.025em;">
                    Bóc tách lợi nhuận thực tế từng SKU trên Shopee &amp; TikTok Shop.
                </h1>
                <p style="font-size:15px; color:#475569; line-height:1.65; margin:0 0 1.2rem 0; max-width:640px;">
                    Hợp nhất báo cáo bán hàng, phí sàn và danh mục giá vốn về cùng một chuẩn đối soát —
                    tách bạch <b style="color:#2E8B57;">SKU sinh lời thật</b>, <b style="color:#C43D4B;">SKU lỗ ẩn</b> và các khoản chi phí chưa đủ căn cứ phân bổ.
                </p>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    b1, b2, b3 = st.columns([1.45, 1.35, 1.0])
    with b1:
        if st.button("Khám phá dữ liệu mẫu (50 SKU)", type="primary", use_container_width=True):
            with st.spinner("Đang khởi tạo dữ liệu mẫu đa kênh..."):
                clear_workspace_data(ws)
                load_demo(ws)
            st.switch_page("views/overview.py")
    with b2:
        if st.button("Tải báo cáo của bạn", use_container_width=True):
            st.switch_page("views/data.py")
    with b3:
        if st.button("Xóa phiên", disabled=not has_data, use_container_width=True):
            clear_workspace_data(ws)
            st.session_state.pop("staged_files", None)
            st.session_state["wz"] = {"step": 0}
            st.rerun()

with hero_r:
    st.markdown(
        c.h(
            """
            <div style="background:#f8fafc; border-radius:14px; padding:1.25rem 1.4rem; border:1px solid #e2e8f0;">
                <div style="font-size:11.5px; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:14px;">
                    Quy trình vận hành 3 bước
                </div>
                <div style="position:relative; padding-left:28px;">
                    <div style="position:absolute; left:9px; top:8px; bottom:18px; width:2px; background:#cbd5e1;"></div>

                    <div style="position:relative; margin-bottom:14px;">
                        <span style="position:absolute; left:-28px; top:1px; width:20px; height:20px; border-radius:50%; background:#2E8B57; color:#fff; font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center;">1</span>
                        <div style="font-size:13.5px; font-weight:700; color:#263238;">Nạp tệp Excel / CSV</div>
                        <div style="font-size:12px; color:#64748b; line-height:1.45;">Kéo thả báo cáo đơn hàng, tài chính và giá vốn vào từng không gian sàn.</div>
                    </div>

                    <div style="position:relative; margin-bottom:14px;">
                        <span style="position:absolute; left:-28px; top:1px; width:20px; height:20px; border-radius:50%; background:#263238; color:#fff; font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center;">2</span>
                        <div style="font-size:13.5px; font-weight:700; color:#263238;">Khớp cột &amp; Kiểm tra phạm vi</div>
                        <div style="font-size:12px; color:#64748b; line-height:1.45;">Xác nhận các cột trọng yếu; hệ thống tự cô lập SKU thiếu giá vốn.</div>
                    </div>

                    <div style="position:relative;">
                        <span style="position:absolute; left:-28px; top:1px; width:20px; height:20px; border-radius:50%; background:#D69E2E; color:#fff; font-size:11px; font-weight:700; display:flex; align-items:center; justify-content:center;">3</span>
                        <div style="font-size:13.5px; font-weight:700; color:#263238;">Chẩn đoán &amp; Hành động</div>
                        <div style="font-size:12px; color:#64748b; line-height:1.45;">Xem xếp hạng lãi/lỗ, nguyên nhân theo 9 rule và phương án xử lý.</div>
                    </div>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

st.markdown("<hr style='border:none; border-top:1px solid #e2e8f0; margin:1.6rem 0 1.4rem 0;'>", unsafe_allow_html=True)

# ==============================================================================
# 2. KIỂM TRA MỨC ĐỘ SẴN SÀNG: 3 CỘT ĐỀU ĐẶN, KHÍT NHỊP & TINH GỌN
pct_ready = int(round(passed_checks / total_checks * 100)) if total_checks > 0 else 0
summary_color = "#2E8B57" if failed_checks == 0 else "#C43D4B"

head_l, head_r = st.columns([3.0, 1.5], vertical_alignment="bottom")
with head_l:
    st.markdown(
        '<div style="font-size:20px; font-weight:800; color:#263238; letter-spacing:-0.015em;">Kiểm tra mức độ sẵn sàng của dữ liệu</div>',
        unsafe_allow_html=True,
    )
    if a.label:
        st.caption(f"Nguồn đang hiển thị: {a.label}")

with head_r:
    if a.readiness:
        st.markdown(
            c.h(
                f"""
                <div style="text-align:right; padding-bottom:4px;">
                    <span style="font-size:12.5px; font-weight:700; color:{summary_color};">Đạt {passed_checks}/{total_checks} tiêu chí ({pct_ready}%)</span>
                    <div style="width:160px; height:5px; background:#e2e8f0; border-radius:999px; overflow:hidden; margin-left:auto; margin-top:5px;">
                        <div style="width:{pct_ready}%; height:100%; background:{summary_color}; border-radius:999px;"></div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

if not a.readiness:
    st.info("Chưa có dữ liệu trong không gian làm việc. Bấm **Khám phá dữ liệu mẫu** hoặc **Tải báo cáo của bạn** ở phía trên để bắt đầu.")
else:
    grouped = {}
    for idx_i, item in enumerate(a.readiness):
        raw_scope = str(item.get("scope", "Chung"))
        parts = [s.strip() for s in raw_scope.split("·")]
        g_key = "Dữ liệu chung" if parts[0].upper() == "CHUNG" else parts[0].upper()
        shop_tag = parts[1] if len(parts) > 1 else ""
        grouped.setdefault(g_key, {"shop": shop_tag, "items": []})["items"].append((idx_i, item))

    group_keys = list(grouped.keys())
    cols = st.columns(min(len(group_keys), 3), gap="medium")

    for g_idx, g_name in enumerate(group_keys):
        g_info = grouped[g_name]
        items_in_group = g_info["items"]
        shop_tag = g_info["shop"]
        g_ok = sum(1 for _, it in items_in_group if it["ok"])
        g_tot = len(items_in_group)
        all_pass = (g_ok == g_tot)
        accent = "#2E8B57" if all_pass else "#C43D4B"
        shop_badge = (
            f'<span style="font-size:11px; font-weight:600; color:#64748b; background:#f1f5f9; padding:1px 7px; border-radius:5px; margin-left:6px;">{shop_tag}</span>'
            if shop_tag
            else ""
        )

        # Gom toàn bộ danh sách của cột vào MỘT khối HTML duy nhất để không bị Streamlit chèn khoảng trống 1rem giữa các dòng
        rows_html = []
        failed_items = []
        for idx_i, item in items_in_group:
            is_ok = bool(item.get("ok"))
            if is_ok:
                rows_html.append(
                    f'<div style="display:flex; align-items:center; justify-content:space-between; gap:10px; padding:9px 2px; border-bottom:1px solid #f1f5f9;">'
                    f'<span style="font-size:13px; color:#334155; line-height:1.4;">{item["label"]}</span>'
                    f'<span style="font-size:11px; font-weight:700; color:#1f6b43; background:#ecfdf5; padding:2px 8px; border-radius:999px; white-space:nowrap;">✓ Đạt</span>'
                    f'</div>'
                )
            else:
                failed_items.append((idx_i, item))
                detail_txt = (
                    f'<div style="font-size:12px; color:#991b1b; margin-top:3px; line-height:1.4;">{item["detail"]}</div>'
                    if item.get("detail")
                    else ""
                )
                rows_html.append(
                    f'<div style="background:#fef2f2; border-left:3px solid #C43D4B; border-radius:7px; padding:9px 11px; margin:7px 0;">'
                    f'<div style="display:flex; align-items:flex-start; justify-content:space-between; gap:8px;">'
                    f'<span style="font-size:13px; font-weight:700; color:#7f1d1d; line-height:1.4;">{item["label"]}</span>'
                    f'<span style="font-size:11px; font-weight:700; color:#ffffff; background:#C43D4B; padding:2px 8px; border-radius:999px; white-space:nowrap;">✕ Chưa đạt</span>'
                    f'</div>'
                    f'{detail_txt}'
                    f'</div>'
                )

        with cols[g_idx % len(cols)]:
            st.markdown(
                c.h(
                    f"""
                    <div style="background:#ffffff; border:1px solid #e2e8f0; border-top:3px solid {accent}; border-radius:12px; padding:14px 16px;">
                        <div style="display:flex; align-items:center; justify-content:space-between; padding-bottom:10px; margin-bottom:4px; border-bottom:1px solid #e2e8f0;">
                            <div>
                                <span style="font-size:13.5px; font-weight:800; color:#263238;">{g_name}</span>{shop_badge}
                            </div>
                            <span style="font-size:12px; font-weight:700; color:{accent};">{g_ok}/{g_tot} đạt</span>
                        </div>
                        {"".join(rows_html)}
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

            # Các nút hành động gọn nhỏ đặt ngay dưới thẻ nếu cột này có mục chưa đạt
            if failed_items:
                for idx_i, f_item in failed_items:
                    short_lbl = f_item["label"] if len(f_item["label"]) <= 34 else f_item["label"][:32] + "…"
                    if st.button(f"Xử lý: {short_lbl} →", key=f"fix_{idx_i}_{f_item['scope']}", use_container_width=True):
                        if "giá vốn" in f_item["label"].lower() or "mã nội bộ" in f_item["label"].lower():
                            st.session_state["cost_focus_filter"] = "MISSING"
                        st.switch_page(f_item["page"])

    unmapped = a.health.get("unmapped_skus") or []
    missing_cost = a.health.get("missing_cost_skus") or []
    if unmapped or missing_cost:
        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
        with st.expander(f"Chi tiết {len(unmapped) + len(missing_cost)} SKU đang thiếu giá vốn hoặc mã nội bộ", expanded=False):
            if missing_cost:
                st.markdown("**Thiếu đơn giá vốn (Unit Cost):**")
                for pl, sh, sku in missing_cost:
                    st.markdown(f"- `{sku}` · {a.name((pl, sh, sku))} (*{pl}*)")
            if unmapped:
                st.markdown("**Chưa gán mã sản phẩm nội bộ:**")
                for pl, sh, sku in unmapped:
                    st.markdown(f"- `{sku}` · {a.name((pl, sh, sku))} (*{pl}*)")
            if st.button("Mở trang Giá vốn để bổ sung →", type="primary"):
                st.session_state["cost_focus_filter"] = "MISSING"
                st.switch_page("views/cost.py")
