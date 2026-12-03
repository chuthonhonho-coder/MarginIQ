from pathlib import Path

p = Path("views/detail.py")
txt = p.read_text(encoding="utf-8")

# 1. Đồng bộ tên tiếng Việt đầy đủ cho Biểu đồ thác nước ở Mục 2
old_fee_names = '''    _fee_names = {
        "commission_fee": "Phí hoa hồng sàn",
        "seller_shipping": "Phí vận chuyển",
        "service_fee": "Phí dịch vụ",
        "payment_fee": "Phí thanh toán",
        "affiliate_fee": "Phí tiếp thị liên kết",
    }'''

new_fee_names = '''    _fee_names = {
        "commission": "Phí hoa hồng sàn",
        "commission_fee": "Phí hoa hồng sàn",
        "service_fee": "Phí dịch vụ sàn",
        "shipping_seller": "Phí vận chuyển",
        "seller_shipping": "Phí vận chuyển",
        "carrier_shipping": "Phí giao hàng",
        "seller_voucher": "Voucher tài trợ",
        "discount": "Chiết khấu",
        "ads": "Quảng cáo",
        "affiliate": "Tiếp thị liên kết",
        "affiliate_fee": "Tiếp thị liên kết",
        "payment_fee": "Phí thanh toán",
        "adjustment": "Điều chỉnh",
    }'''
txt = txt.replace(old_fee_names, new_fee_names)

# 2. Gọn phần SKU bình thường (bỏ st.success lặp lại nội dung banner xanh)
old_ok_block = '''elif not fs:
    st.markdown('<span class="miq-badge-ok">Hoạt động đạt mục tiêu</span>', unsafe_allow_html=True)
    st.success(
        "Sản phẩm đang tạo ra lợi nhuận dương và đạt ngưỡng biên lợi nhuận mục tiêu của cửa hàng. "
        "Không ghi nhận khoản chi phí nào vượt ngưỡng cảnh báo trong kỳ này."
    )'''
new_ok_block = '''elif not fs:
    pass'''
txt = txt.replace(old_ok_block, new_ok_block)

# 3. Chia đôi mỗi thẻ vấn đề trong Mục 3: Biểu đồ trực quan (trái) — Ghi chú phân tích & đề xuất (phải)
old_card_loop = '''        st.markdown(
            f"""
            <div style="border:1px solid #eaedf1; border-radius:10px; padding:15px 17px; margin-bottom:14px; background:#fcfdfe;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:8px;">
                    <div style="font-weight:700; font-size:15.5px; color:#0f172a;">{f.issue}</div>
                    {badge}
                </div>
                <div style="background:#f8fafc; border-radius:8px; padding:9px 12px; margin-bottom:9px; border:1px solid #f1f5f9;">
                    <div style="font-size:11px; font-weight:700; text-transform:uppercase; color:#64748b; margin-bottom:4px;">Bằng chứng số liệu</div>
                    {ev_html}
                </div>
                <div style="font-size:13px; color:#1e293b; line-height:1.58; margin-bottom:10px;">
                    <b>Phân tích tác động số học:</b> {f.interpretation}
                </div>
                <div style="font-size:12.5px; color:#1f6b43; background:#f0fdf4; border-left:3px solid #1f6b43; padding:8px 12px; border-radius:6px; line-height:1.55;">
                    <b>Bước kiểm tra đề xuất:</b><br/>{act_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )'''

new_card_loop = '''        chart_html = _render_finding_chart_html(f, r)
        st.markdown(
            f"""
            <div style="border:1px solid #eaedf1; border-radius:12px; padding:16px 18px; margin-bottom:16px; background:#fcfdfe;">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:12px; padding-bottom:10px; border-bottom:1px solid #f1f5f9;">
                    <div style="font-weight:700; font-size:15.5px; color:#0f172a;">{f.issue}</div>
                    {badge}
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:18px; align-items:stretch;">
                    <div style="flex:1 1 260px; max-width:340px; display:flex; flex-direction:column; justify-content:space-between;">
                        {chart_html}
                        <div style="background:#f8fafc; border-radius:8px; padding:9px 12px; margin-top:10px; border:1px solid #f1f5f9;">
                            <div style="font-size:10.5px; font-weight:700; text-transform:uppercase; color:#64748b; margin-bottom:4px;">Bằng chứng số liệu</div>
                            {ev_html}
                        </div>
                    </div>
                    <div style="flex:2 1 360px; display:flex; flex-direction:column; justify-content:space-between;">
                        <div style="font-size:13px; color:#1e293b; line-height:1.6; margin-bottom:12px;">
                            <b>Phân tích tác động số học:</b> {f.interpretation}
                        </div>
                        <div style="font-size:12.5px; color:#1f6b43; background:#f0fdf4; border-left:3px solid #1f6b43; padding:10px 13px; border-radius:6px; line-height:1.58;">
                            <b>Bước kiểm tra đề xuất:</b><br/>{act_html}
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )'''

assert old_card_loop in txt, "Không khớp khối render card"
txt = txt.replace(old_card_loop, new_card_loop)

p.write_text(txt, encoding="utf-8")
print("DONE_DETAIL_SPLIT_CHARTS")
