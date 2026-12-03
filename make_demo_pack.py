from pathlib import Path
import pandas as pd

OUT = Path("demo_pack_v1_4")
OUT.mkdir(exist_ok=True)

# 1. SHOPEE SALES-01 (Tự map 100% | Bẫy duy nhất: che PII phone + 1 đơn ngoài kỳ + 1 đơn hủy)
sp_sales = [
    ("SP-SKU-01", "SP-ORD-101", "Áo thun Cotton Basic Trắng", 25, 4250000, "VND", "2026-11-03", "COMPLETED", "0905111222"),
    ("SP-SKU-01", "SP-ORD-102", "Áo thun Cotton Basic Trắng", 15, 2550000, "VND", "2026-11-12", "COMPLETED", "0905111333"),
    ("SP-SKU-02", "SP-ORD-103", "Quần Jeans Ống Suông Xanh", 30, 6900000, "VND", "2026-11-05", "COMPLETED", "0905222111"),
    ("SP-SKU-03", "SP-ORD-104", "Túi Tote Canvas In Hình", 20, 1100000, "VND", "2026-11-08", "COMPLETED", "0905333111"),
    ("SP-SKU-04", "SP-ORD-105", "Bình Giữ Nhiệt Inox 500ml", 18, 2700000, "VND", "2026-11-10", "COMPLETED", "0905444111"),
    ("SP-SKU-05", "SP-ORD-106", "Sổ Tay Bìa Da A5 Cao Cấp", 22, 1100000, "VND", "2026-11-14", "COMPLETED", "0905555111"),
    ("SP-SKU-06", "SP-ORD-107", "Đèn Bàn Học Chống Cận LED", 4, 1280000, "VND", "2026-11-16", "COMPLETED", "0905666111"),
    ("SP-SKU-01", "SP-ORD-107", "Áo thun Cotton Basic Trắng", 2, 340000, "VND", "2026-11-16", "COMPLETED", "0905666111"),
    ("SP-SKU-07", "SP-ORD-108", "Mũ Lưỡi Trai Kaki Minimal", 2, 180000, "VND", "2026-11-18", "COMPLETED", "0905777111"),
    ("SP-SKU-08", "SP-ORD-109", "Tất Cổ Cao Cotton Set 3 Đôi", 10, 450000, "VND", "2026-11-19", "COMPLETED", "0905888111"),
    ("SP-SKU-08", "SP-ORD-110", "Tất Cổ Cao Cotton Set 3 Đôi", 5, 225000, "VND", "2026-11-20", "CANCELED", "0905888222"),
    ("SP-SKU-09", "SP-ORD-111", "Ốp Lưng Chống Sốc Trong Suốt", 12, 720000, "VND", "2026-11-21", "COMPLETED", "0905999111"),
    ("SP-SKU-10", "SP-ORD-112", "Dây Đeo Thẻ Sinh Viên", 10, 350000, "VND", "2026-11-22", "COMPLETED", "0905000111"),
    ("SP-SKU-01", "SP-ORD-099", "Áo thun Cotton Basic Trắng", 5, 850000, "VND", "2026-10-25", "COMPLETED", "0905111999"),
]
pd.DataFrame(
    sp_sales,
    columns=["platform_sku_id", "order_id", "product_name", "quantity", "approved_revenue", "currency", "order_created_at", "order_status", "phone"],
).to_excel(OUT / "01_Shopee_Order_SKU_Export_SYNTHETIC.xlsx", index=False)

# 2. SHOPEE FIN-02 (Tự map 100% | Bẫy duy nhất: dòng Total Fee chống đếm trùng + 1 phí ship cấp đơn)
sp_fees = [
    ("SP-ORD-101", "SP-SKU-01", "Phí cố định Shopee", 340000, "VND", "2026-11-05"),
    ("SP-ORD-101", "SP-SKU-01", "Phí thanh toán", 127500, "VND", "2026-11-05"),
    ("SP-ORD-101", "SP-SKU-01", "Tổng phí quyết toán (Total Fee)", 467500, "VND", "2026-11-05"),
    ("SP-ORD-102", "SP-SKU-01", "Phí cố định Shopee", 204000, "VND", "2026-11-14"),
    ("SP-ORD-103", "SP-SKU-02", "Phí cố định Shopee", 690000, "VND", "2026-11-07"),
    ("SP-ORD-103", "SP-SKU-02", "Phí dịch vụ Freeship Xtra", 414000, "VND", "2026-11-07"),
    ("SP-ORD-104", "SP-SKU-03", "Phí cố định Shopee", 165000, "VND", "2026-11-10"),
    ("SP-ORD-104", "SP-SKU-03", "Phí tiếp thị liên kết (Affiliate)", 220000, "VND", "2026-11-10"),
    ("SP-ORD-105", "SP-SKU-04", "Phí cố định Shopee", 486000, "VND", "2026-11-12"),
    ("SP-ORD-105", "SP-SKU-04", "Phí dịch vụ Voucher Xtra", 405000, "VND", "2026-11-12"),
    ("SP-ORD-106", "SP-SKU-05", "Phí cố định Shopee", 110000, "VND", "2026-11-16"),
    ("SP-ORD-107", None, "Phí vận chuyển thực tế seller chịu", 65000, "VND", "2026-11-18"),
    ("SP-ORD-107", "SP-SKU-06", "Phí cố định Shopee", 102400, "VND", "2026-11-18"),
    ("SP-ORD-107", "SP-SKU-01", "Phí cố định Shopee", 27200, "VND", "2026-11-18"),
    ("SP-ORD-108", "SP-SKU-07", "Phí cố định Shopee", 18000, "VND", "2026-11-20"),
    ("SP-ORD-109", "SP-SKU-08", "Phí cố định Shopee", 45000, "VND", "2026-11-21"),
    ("SP-ORD-111", "SP-SKU-09", "Phí cố định Shopee", 72000, "VND", "2026-11-23"),
    ("SP-ORD-112", "SP-SKU-10", "Phí cố định Shopee", 28000, "VND", "2026-11-24"),
]
pd.DataFrame(
    sp_fees,
    columns=["order_id", "platform_sku_id", "fee_type", "fee_amount", "currency", "event_at"],
).to_excel(OUT / "02_Shopee_Income_Fees_SYNTHETIC.xlsx", index=False)

# 3. TIKTOK SALES-01 (Đổi sang tên cột chuẩn để tự map 100% | Bẫy duy nhất: TT-SKU-08 không có đơn trong kỳ)
tt_sales = [
    ("TT-SKU-01", "TT-9001", "Áo thun Cotton Basic Trắng (TikTok)", 30, 5100000, "VND", "2026-11-04", "COMPLETED"),
    ("TT-SKU-02", "TT-9002", "Quần Jeans Ống Suông Xanh (TikTok)", 25, 6250000, "VND", "2026-11-06", "COMPLETED"),
    ("TT-SKU-03", "TT-9003", "Túi Tote Canvas In Hình (TikTok)", 15, 1275000, "VND", "2026-11-09", "COMPLETED"),
    ("TT-SKU-04", "TT-9004", "Bình Giữ Nhiệt Inox 500ml (TikTok)", 20, 3200000, "VND", "2026-11-11", "COMPLETED"),
    ("TT-SKU-05", "TT-9005", "Sổ Tay Bìa Da A5 Cao Cấp (TikTok)", 10, 550000, "VND", "2026-11-15", "COMPLETED"),
    ("TT-SKU-06", "TT-9006", "Đèn Bàn Học Chống Cận LED (TikTok)", 8, 2640000, "VND", "2026-11-17", "COMPLETED"),
    ("TT-SKU-07", "TT-9007", "Mũ Lưỡi Trai Kaki Minimal (TikTok)", 12, 1080000, "VND", "2026-11-19", "COMPLETED"),
    ("TT-SKU-09", "TT-9008", "Ốp Lưng Chống Sốc Trong Suốt (TikTok)", 10, 600000, "VND", "2026-11-22", "COMPLETED"),
]
pd.DataFrame(
    tt_sales,
    columns=["platform_sku_id", "order_id", "product_name", "quantity", "approved_revenue", "currency", "order_created_at", "order_status"],
).to_excel(OUT / "03_TikTok_Order_Export_SYNTHETIC.xlsx", index=False)

# 4. TIKTOK FIN-02 (Tự map 100% | Bẫy duy nhất: bố cục ngang + số âm + VAT_Withheld_Ref)
tt_fees = [
    ("TT-9001", "TT-SKU-01", "2026-11-06", "VND", -408000, -153000, -255000, -76500),
    ("TT-9002", "TT-SKU-02", "2026-11-08", "VND", -500000, -187500, 0, -93750),
    ("TT-9003", "TT-SKU-03", "2026-11-11", "VND", -102000, -38250, -63750, -19125),
    ("TT-9004", "TT-SKU-04", "2026-11-13", "VND", -256000, -96000, -320000, -48000),
    ("TT-9005", "TT-SKU-05", "2026-11-17", "VND", -44000, -16500, 0, -8250),
    ("TT-9006", "TT-SKU-06", "2026-11-19", "VND", -211200, -79200, -132000, -39600),
    ("TT-9007", "TT-SKU-07", "2026-11-21", "VND", -86400, -32400, 0, -16200),
    ("TT-9008", "TT-SKU-09", "2026-11-24", "VND", -48000, -18000, 0, -9000),
]
pd.DataFrame(
    tt_fees,
    columns=["order_id", "platform_sku_id", "event_at", "currency", "Commission_Fee", "Transaction_Fee", "Affiliate_Cost", "VAT_Withheld_Ref"],
).to_excel(OUT / "04_TikTok_Finance_Report_SYNTHETIC.xlsx", index=False)

# 5. COST-03 (Tự map 100% | Bẫy duy nhất: PRD-09 thiếu giá vốn + PRD-10 chưa có mã nội bộ)
cost_rows = [
    ("PRD-01", "SHOPEE", "*", "SP-SKU-01", "Áo thun Cotton Basic Trắng", 75000, "VND", "2026-10-01", 250),
    ("PRD-01", "TIKTOK", "*", "TT-SKU-01", "Áo thun Cotton Basic Trắng (TikTok)", 75000, "VND", "2026-10-01", 250),
    ("PRD-02", "SHOPEE", "*", "SP-SKU-02", "Quần Jeans Ống Suông Xanh", 185000, "VND", "2026-10-01", 550),
    ("PRD-02", "TIKTOK", "*", "TT-SKU-02", "Quần Jeans Ống Suông Xanh (TikTok)", 185000, "VND", "2026-10-01", 550),
    ("PRD-03", "SHOPEE", "*", "SP-SKU-03", "Túi Tote Canvas In Hình", 42000, "VND", "2026-10-01", 200),
    ("PRD-03", "TIKTOK", "*", "TT-SKU-03", "Túi Tote Canvas In Hình (TikTok)", 42000, "VND", "2026-10-01", 200),
    ("PRD-04", "SHOPEE", "*", "SP-SKU-04", "Bình Giữ Nhiệt Inox 500ml", 95000, "VND", "2026-10-01", 400),
    ("PRD-04", "TIKTOK", "*", "TT-SKU-04", "Bình Giữ Nhiệt Inox 500ml (TikTok)", 95000, "VND", "2026-10-01", 400),
    ("PRD-05", "SHOPEE", "*", "SP-SKU-05", "Sổ Tay Bìa Da A5 Cao Cấp", 38000, "VND", "2026-10-01", 300),
    ("PRD-05", "TIKTOK", "*", "TT-SKU-05", "Sổ Tay Bìa Da A5 Cao Cấp (TikTok)", 38000, "VND", "2026-10-01", 300),
    ("PRD-06", "SHOPEE", "*", "SP-SKU-06", "Đèn Bàn Học Chống Cận LED", 210000, "VND", "2026-10-01", 900),
    ("PRD-06", "TIKTOK", "*", "TT-SKU-06", "Đèn Bàn Học Chống Cận LED (TikTok)", 210000, "VND", "2026-10-01", 900),
    ("PRD-07", "SHOPEE", "*", "SP-SKU-07", "Mũ Lưỡi Trai Kaki Minimal", 35000, "VND", "2026-10-01", 150),
    ("PRD-07", "TIKTOK", "*", "TT-SKU-07", "Mũ Lưỡi Trai Kaki Minimal (TikTok)", 35000, "VND", "2026-10-01", 150),
    ("PRD-08", "SHOPEE", "*", "SP-SKU-08", "Tất Cổ Cao Cotton Set 3 Đôi", 22000, "VND", "2026-10-01", 100),
    ("PRD-08", "TIKTOK", "*", "TT-SKU-08", "Tất Cổ Cao Cotton Set 3 Đôi (TikTok)", 22000, "VND", "2026-10-01", 100),
    ("PRD-09", "SHOPEE", "*", "SP-SKU-09", "Ốp Lưng Chống Sốc Trong Suốt", None, "VND", "2026-10-01", 80),
    ("PRD-09", "TIKTOK", "*", "TT-SKU-09", "Ốp Lưng Chống Sốc Trong Suốt (TikTok)", None, "VND", "2026-10-01", 80),
]
pd.DataFrame(
    cost_rows,
    columns=["internal_product_id", "platform", "shop", "platform_sku_id", "product_name", "unit_cost", "currency", "effective_date", "chargeable_weight"],
).to_excel(OUT / "05_MarginIQ_Product_Cost_Catalog_SYNTHETIC.xlsx", index=False)

print("Đã cập nhật xong 5 file tự map 100% trong:", OUT.resolve())