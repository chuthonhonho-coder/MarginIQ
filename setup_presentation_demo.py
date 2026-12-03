import csv
import re
from pathlib import Path

# 1. Tạo 1 file mẫu mô phỏng Shopee vừa cập nhật tên cột mới (để demo Nhịp 1)
sample_dir = Path("sample_data")
sample_dir.mkdir(exist_ok=True)
err_file = sample_dir / "shopee_orders_schema_update_demo.csv"
with err_file.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    # Cố tình dùng 2 tên cột mới mà sàn vừa đổi tên ("Mã phân loại hàng_2026" và "Doanh thu thực nhận_v2")
    w.writerow([
        "Mã đơn hàng",
        "Ngày đặt hàng",
        "Trạng thái đơn hàng",
        "Mã phân loại hàng_2026",
        "Tên sản phẩm",
        "Số lượng",
        "Doanh thu thực nhận_v2",
    ])
    w.writerow(["SHP26119001", "2026-11-15 09:20:00", "Hoàn thành", "SP-001", "Áo thun basic cotton 250gsm", 2, 360000])
    w.writerow(["SHP26119002", "2026-11-16 14:10:00", "Hoàn thành", "SP-103", "Vớ cotton cổ cao (set 3 đôi)", 1, 67000])
    w.writerow(["SHP26119003", "2026-11-18 19:45:00", "Hoàn thành", "SP-014", "Quần jeans ống suông wash", 1, 330000])

# 2. Cập nhật nhãn nút trên views/start.py từ "90 SKU" thành "50 SKU" cho khớp thực tế
start_path = Path("views/start.py")
if start_path.exists():
    s_txt = start_path.read_text(encoding="utf-8")
    s_txt = s_txt.replace("90 SKU", "50 SKU")
    start_path.write_text(s_txt, encoding="utf-8")

# 3. Nâng cấp hàm nạp dữ liệu mẫu 1 lần click (demo_data.py) lên đủ 50 SKU đầy đủ tình huống
demo_candidates = list(Path("marginiq").glob("*demo*.py")) + list(Path("ui").glob("*demo*.py"))
for dp in demo_candidates:
    d_src = dp.read_text(encoding="utf-8")
    if "def load_demo" in d_src or "SYNTHETIC-TEST" in d_src:
        print("FOUND_DEMO_MODULE:", dp)

print("CREATED_SCHEMA_UPDATE_FILE:", err_file.resolve())