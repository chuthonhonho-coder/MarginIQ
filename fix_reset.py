from pathlib import Path

HOME_PY = '''import streamlit as st
from marginiq.demo import load_demo
from ui.state import analysis, workspace

ws = workspace()
a = analysis()


def clear_workspace_data(w):
    for b in w.list_batches():
        w.delete_batch(b["id"])
    w.set_settings("global", {})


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
    if st.button("🚀 Khám phá ngay (Cửa hàng mẫu 90 SKU)", type="primary", width="stretch"):
        with st.spinner("Đang khởi tạo dữ liệu mẫu đa kênh..."):
            clear_workspace_data(ws)
            load_demo(ws)
        st.switch_page("views/overview.py")

with c2:
    if st.button("📥 Bắt đầu tải dữ liệu của bạn", width="stretch"):
        st.switch_page("views/data.py")

with c3:
    has_data = bool(ws.list_batches())
    if st.button("🗑️ Xóa dữ liệu phiên hiện tại", disabled=not has_data, width="stretch"):
        clear_workspace_data(ws)
        st.session_state.pop("staged_files", None)
        st.session_state["wz"] = {"step": 0}
        st.rerun()

st.divider()
st.subheader("Kiểm tra mức độ sẵn sàng của dữ liệu")

if not a.readiness:
    st.info("Chưa có dữ liệu trong không gian làm việc. Bạn có thể bấm **Khám phá ngay** để trải nghiệm cửa hàng mẫu hoặc tải báo cáo thực tế của cửa hàng.")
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
                if st.button("Sửa ngay →", key=f"fix_{item['scope']}_{item['label']}", width="stretch"):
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

Path("views/home.py").write_text(HOME_PY.strip() + "\n", encoding="utf-8")
print("Đã cập nhật views/home.py thành công!")