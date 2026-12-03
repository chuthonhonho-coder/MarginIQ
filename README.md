# MarginIQ — ứng dụng phân tích lợi nhuận SKU (Streamlit)

Python 3.11+. Dữ liệu lưu cục bộ (SQLite) tại `marginiq_data/` (đổi bằng biến môi trường `MARGINIQ_HOME`).
Các tệp gốc người dùng tải lên cũng được giữ cục bộ trong `marginiq_data/<workspace>/uploads/` để có thể đổi ánh xạ mà không tải lại. Hãy coi thư mục này là dữ liệu nhạy cảm.

## Chạy
    pip install -r requirements.txt
    streamlit run app.py
    python -m pytest -q        # 69 tests

## Cách dùng
1. **Bắt đầu**: chọn "Demo" rồi "Nạp dữ liệu demo" để xem ngay (6 tệp, 2 sàn). Hoặc dùng "Dữ liệu của tôi".
2. **Dữ liệu**: thêm từng tệp thành một nguồn riêng. Mỗi tệp chọn nền tảng, shop, loại báo cáo và *vai trò*:
   dòng bán hàng / phí / trả hàng / danh mục giá vốn. Một tệp có thể nhập nhiều lần với vai trò khác nhau (ví dụ Income Report vừa là bán hàng vừa là phí, bố cục "mỗi loại phí một cột" được hỗ trợ).
   Ánh xạ được lưu theo shop + báo cáo + vai trò và gợi ý lại lần sau. Có thể bật/tắt, đổi ánh xạ, nhập lại hoặc xóa từng nguồn. Nhập cùng một tệp lần nữa chỉ cập nhật, không nhân đôi.
3. **Giá vốn**: liên kết SKU với mã sản phẩm nội bộ và nhập giá vốn hiện tại (hoặc nhập tệp danh mục ở trang Dữ liệu). Lưu lại, dùng cho mọi kỳ.
4. **Cài đặt**: kỳ phân tích; với mỗi nền tảng/shop: nghĩa của cột doanh thu và xác nhận Approved Revenue, net-of-refund, phí đã đủ, driver phân bổ cho chi phí cấp đơn/kiện.
5. **Kết quả**: Tổng quan, Danh mục SKU, Chẩn đoán SKU, So sánh kênh, Quyết định (ngưỡng + ghi quyết định + xuất CSV).
   Trang **Bắt đầu** luôn liệt kê điều kiện nào còn thiếu để công bố kết quả và mở đúng trang xử lý.

## Nguyên tắc nghiệp vụ được giữ
- Thiếu dữ liệu ≠ 0 (giá vốn, phí, số lượng, doanh thu). SKU chưa đủ chỉ hiện "đóng góp một phần".
- Không đoán định dạng số/ngày mơ hồ; ID luôn là text; công thức/macro không bao giờ được thực thi.
- Độ phủ kỳ là điều người dùng khai báo và xác nhận khi nhập tệp, không suy ra từ ngày nhỏ nhất/lớn nhất.
- Doanh thu chỉ được công bố khi đã xác nhận Approved Revenue; phí do sàn/người mua chịu bị loại; chi phí cấp đơn/kiện không có driver được duyệt giữ ở "chưa quy thuộc"; chi phí cấp shop (ví dụ quảng cáo) không bị chia đều xuống SKU.
- Hàng trả chỉ đảo giá vốn khi đã xác nhận nhập kho bán lại được.
- Cùng một đơn xuất hiện ở nhiều tệp: giống nhau thì giữ một, khác nhau thì đánh dấu xung đột và SKU chuyển "Cần xem lại".
- So sánh kênh chỉ chạy khi cùng kỳ, cùng định nghĩa doanh thu, cùng tiền tệ, SKU nối bằng mã nội bộ do người dùng xác nhận.
- Nhập lỗi không làm hỏng dữ liệu đang dùng (một transaction); mọi thay đổi ngưỡng chỉ chạy lại chẩn đoán, số lợi nhuận không đổi.

## Giới hạn hiện tại (nói thẳng)
- Chưa kiểm chứng với tệp Seller Center thật: cấu trúc cột TikTok/Shopee trong spec còn "provisional", nên ứng dụng cho bạn tự ánh xạ thay vì hard-code. Demo là SYNTHETIC-TEST.
- Các xác nhận (Approved Revenue, phí đủ, driver) là do người dùng ghi nhận trong ứng dụng; chưa có đăng nhập/phân quyền hay nhật ký người duyệt.
- Giá vốn là Current Cost. Chưa có FX (khác tiền tệ giữa doanh thu và giá vốn bị chặn), chưa có Scenario.
- Cùng một SKU có hai dòng giống hệt trong một đơn (không có Line ID) sẽ bị coi là trùng; hãy ánh xạ Line ID nếu có.
- Giao diện đang ở mức chức năng; phần thiết kế thị giác chưa được kiểm tra trong trình duyệt.
