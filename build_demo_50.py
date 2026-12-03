import csv
from pathlib import Path
import random

random.seed(42)
out = Path("sample_data/demo_50_skus")
out.mkdir(parents=True, exist_ok=True)

# Danh sách 50 SKU (38 Shopee + 12 TikTok)
# (platform, shop, sku, name, price, cost, orders, qty_per_ord, comm_rate, ship_per_ord, voucher_per_ord, aff_rate, return_ords, days_span)
catalog = [
    # --- 7 SKU ĐẠI DIỆN TÌNH HUỐNG ---
    ("shopee", "Shopee Official", "SP-001", "Áo thun basic cotton 250gsm", 185000, 72000, 62, 1.6, 0.085, 6500, 5000, 0.0, 2, 28),
    ("tiktok", "TikTok Mall", "TT-001", "Áo thun basic cotton 250gsm", 185000, 72000, 34, 1.4, 0.095, 14500, 12000, 0.08, 3, 26),
    ("tiktok", "TikTok Mall", "TT-003", "Túi tote canvas in họa tiết", 110000, 96000, 22, 1.0, 0.170, 14000, 0, 0.0, 1, 25),
    ("shopee", "Shopee Official", "SP-103", "Vớ cotton cổ cao (set 3 đôi)", 69000, 31000, 48, 1.2, 0.180, 10200, 2000, 0.0, 1, 28),
    ("shopee", "Shopee Official", "SP-014", "Quần jeans ống suông wash", 340000, 145000, 38, 1.0, 0.090, 9000, 10000, 0.0, 8, 27),
    ("tiktok", "TikTok Mall", "TT-011", "Kính râm gọng vuông retro", 159000, 55000, 3, 1.0, 0.100, 11000, 0, 0.05, 0, 3),
    ("shopee", "Shopee Official", "SP-045", "Mũ lưỡi trai kaki thêu chữ", 125000, None, 19, 1.1, 0.090, 7500, 3000, 0.0, 1, 24),
]

# Bổ sung 43 SKU thực tế khác để tròn 50 SKU
extra_products = [
    ("SP-002", "Áo polo nam pique phối cổ", 245000, 98000, 44, 1.2, 0.085, 7000, 8000, 0.0, 2, 28),
    ("SP-003", "Áo sơ mi Oxford tay dài", 279000, 115000, 36, 1.1, 0.090, 7500, 10000, 0.0, 2, 27),
    ("SP-004", "Quần short kaki lưng thun", 169000, 68000, 51, 1.3, 0.085, 6500, 5000, 0.0, 1, 29),
    ("SP-005", "Áo hoodie nỉ bông form rộng", 359000, 152000, 29, 1.0, 0.095, 11000, 15000, 0.0, 2, 26),
    ("SP-006", "Áo khoác gió 2 lớp chống nước", 329000, 138000, 31, 1.0, 0.095, 10500, 12000, 0.0, 1, 28),
    ("SP-007", "Quần tây ống đứng công sở", 310000, 128000, 27, 1.1, 0.090, 8000, 10000, 0.0, 3, 25),
    ("SP-008", "Áo thun tay lỡ unisex", 159000, 62000, 58, 1.5, 0.085, 6000, 5000, 0.0, 2, 29),
    ("SP-009", "Chân váy chữ A lưng cao", 219000, 88000, 33, 1.1, 0.090, 7000, 8000, 0.0, 2, 27),
    ("SP-010", "Đầm babydoll cổ vuông", 265000, 108000, 28, 1.0, 0.090, 8000, 10000, 0.0, 2, 26),
    ("SP-011", "Áo len dệt kim cổ lọ", 239000, 96000, 24, 1.1, 0.090, 7500, 8000, 0.0, 1, 24),
    ("SP-012", "Quần jogger nỉ bo gấu", 229000, 92000, 35, 1.1, 0.090, 8500, 7000, 0.0, 2, 28),
    ("SP-013", "Áo cardigan len mỏng", 249000, 102000, 26, 1.0, 0.090, 7500, 9000, 0.0, 1, 25),
    ("SP-015", "Thắt lưng da khóa kim loại", 149000, 52000, 41, 1.1, 0.085, 5500, 4000, 0.0, 0, 28),
    ("SP-016", "Balo laptop chống sốc 15.6 inch", 389000, 168000, 23, 1.0, 0.095, 13500, 15000, 0.0, 1, 27),
    ("SP-017", "Túi đeo chéo vải dù mini", 135000, 49000, 46, 1.2, 0.085, 6000, 5000, 0.0, 1, 29),
    ("SP-018", "Ví da cầm tay nam dáng ngang", 179000, 66000, 32, 1.0, 0.085, 5500, 6000, 0.0, 0, 26),
    ("SP-019", "Khăn choàng lụa họa tiết", 129000, 45000, 29, 1.2, 0.085, 5000, 4000, 0.0, 0, 25),
    ("SP-020", "Set 5 đôi tất cổ ngắn thể thao", 79000, 29000, 54, 1.3, 0.090, 6000, 2000, 0.0, 0, 29),
    ("SP-021", "Áo croptop gân tăm ôm dáng", 119000, 44000, 49, 1.4, 0.085, 5500, 4000, 0.0, 1, 28),
    ("SP-022", "Quần culottes ống rộng vải đũi", 209000, 84000, 31, 1.1, 0.090, 7000, 7000, 0.0, 2, 27),
    ("SP-023", "Áo blazer nữ 2 lớp form chuẩn", 420000, 185000, 18, 1.0, 0.095, 12000, 18000, 0.0, 2, 25),
    ("SP-024", "Áo ba lỗ cotton mặc lót (set 2)", 139000, 54000, 42, 1.2, 0.085, 5500, 4000, 0.0, 0, 28),
    ("SP-025", "Mũ bucket vải canvas 2 mặt", 99000, 36000, 39, 1.2, 0.085, 5500, 3000, 0.0, 1, 27),
    ("SP-026", "Áo sơ mi đũi cổ tàu", 235000, 95000, 27, 1.1, 0.090, 7000, 8000, 0.0, 1, 26),
    ("SP-027", "Quần legging tập gym co giãn", 175000, 69000, 34, 1.2, 0.085, 6500, 6000, 0.0, 1, 28),
    ("SP-028", "Áo khoác denim wash cổ điển", 395000, 172000, 20, 1.0, 0.095, 12500, 15000, 0.0, 1, 26),
    ("SP-029", "Set đồ bộ mặc nhà cotton lụa", 215000, 86000, 37, 1.1, 0.090, 7000, 7000, 0.0, 1, 28),
    ("SP-030", "Áo giữ nhiệt cổ tròn co giãn", 145000, 56000, 45, 1.3, 0.085, 6000, 5000, 0.0, 1, 27),
    ("SP-031", "Găng tay chống nắng xỏ ngón", 59000, 34000, 30, 1.1, 0.165, 9500, 2000, 0.0, 0, 25),
    ("SP-032", "Dây buộc tóc scrunchie lụa (set 4)", 49000, 16000, 43, 1.4, 0.090, 5000, 0, 0.0, 0, 28),
    ("SP-033", "Áo gile len họa tiết quả trám", 195000, 78000, 25, 1.0, 0.090, 7000, 7000, 0.0, 1, 25),
    ("SP-034", "Quần baggy kaki nữ lưng cao", 249000, 102000, 29, 1.0, 0.090, 7500, 8000, 0.0, 2, 26),
    ("SP-035", "Túi đựng mỹ phẩm du lịch", 89000, 32000, 36, 1.2, 0.085, 5500, 3000, 0.0, 0, 27),
]

tiktok_extra = [
    ("TT-002", "Áo polo nam pique phối cổ", 245000, 98000, 26, 1.1, 0.095, 13000, 10000, 0.05, 1, 27),
    ("TT-004", "Áo hoodie nỉ bông form rộng", 359000, 152000, 24, 1.0, 0.100, 15000, 15000, 0.06, 2, 26),
    ("TT-005", "Áo thun tay lỡ unisex", 159000, 62000, 41, 1.4, 0.095, 11500, 8000, 0.05, 2, 28),
    ("TT-006", "Chân váy chữ A lưng cao", 219000, 88000, 21, 1.1, 0.095, 12000, 10000, 0.06, 2, 25),
    ("TT-007", "Túi đeo chéo vải dù mini", 135000, 49000, 33, 1.2, 0.095, 11000, 6000, 0.04, 1, 27),
    ("TT-008", "Set đồ bộ mặc nhà cotton lụa", 215000, 86000, 25, 1.1, 0.095, 12000, 9000, 0.05, 1, 26),
    ("TT-009", "Áo croptop gân tăm ôm dáng", 119000, 44000, 35, 1.3, 0.095, 10500, 5000, 0.05, 1, 27),
    ("TT-010", "Balo laptop chống sốc 15.6 inch", 389000, 168000, 17, 1.0, 0.100, 16500, 18000, 0.06, 1, 25),
    ("TT-012", "Áo khoác gió 2 lớp chống nước", 329000, 138000, 19, 1.0, 0.100, 14500, 12000, 0.05, 1, 26),
]

for item in extra_products:
    catalog.append(("shopee", "Shopee Official", *item))
for item in tiktok_extra:
    catalog.append(("tiktok", "TikTok Mall", *item))

assert len(catalog) == 50, f"Expected 50 SKUs, got {len(catalog)}"

sp_orders, sp_settle = [], []
tt_orders, tt_settle = [], []
returns_rows, cost_rows, map_rows = [], [], []

ord_seq = 10000
for plat, shop, sku, name, price, cost, n_ord, q_avg, comm_r, ship_u, vouch_u, aff_r, ret_cnt, days_span in catalog:
    internal_id = "INT-" + name[:18].upper().replace(" ", "_") + "-" + sku.split("-")[1]
    if sku in ("SP-001", "TT-001"):
        internal_id = "INT-AO-THUN-BASIC-001"
    elif sku in ("SP-002", "TT-002"):
        internal_id = "INT-AO-POLO-PIQUE-002"
    elif sku in ("SP-005", "TT-004"):
        internal_id = "INT-AO-HOODIE-NI-005"
    elif sku in ("SP-008", "TT-005"):
        internal_id = "INT-AO-THUN-TAY-LO-008"

    map_rows.append({"platform": plat, "shop": shop, "platform_sku": sku, "internal_product_id": internal_id, "product_name": name})
    if cost is not None:
        cost_rows.append({"internal_product_id": internal_id, "product_name": name, "unit_cost": cost, "currency": "VND", "effective_from": "2026-10-01"})

    for i in range(n_ord):
        ord_seq += 1
        oid = f"{'SHP' if plat == 'shopee' else 'TIK'}2611{ord_seq}"
        day = 30 - (i % max(days_span, 1))
        dt_str = f"2026-11-{day:02d} 10:15:00"
        qty = max(1, round(q_avg + (0.3 if i % 3 == 0 else -0.2)))
        gross = price * qty
        vouch = vouch_u * qty
        net_rev = max(0, gross - vouch)
        comm = round(net_rev * comm_r)
        ship = ship_u
        aff = round(net_rev * aff_r)
        is_ret = i < ret_cnt
        status_txt = "Hoàn thành"

        if plat == "shopee":
            sp_orders.append({
                "Mã đơn hàng": oid,
                "Ngày đặt hàng": dt_str,
                "Trạng thái đơn hàng": status_txt,
                "Mã SKU phân loại": sku,
                "Tên sản phẩm": name,
                "Số lượng": qty,
                "Giá bán": price,
                "Tổng tiền hàng": gross,
                "Voucher của Shop": vouch,
                "Doanh thu đơn hàng": net_rev,
            })
            sp_settle.append({
                "Mã đơn hàng": oid,
                "Ngày thanh toán": dt_str,
                "Phí cố định & Hoa hồng": -comm,
                "Phí dịch vụ": -round(net_rev * 0.02),
                "Phí vận chuyển người bán chịu": -ship,
                "Tiền thanh toán": net_rev - comm - round(net_rev * 0.02) - ship,
            })
        else:
            tt_orders.append({
                "Order ID": oid,
                "Created Time": dt_str,
                "Order Status": "Completed",
                "Seller SKU": sku,
                "Product Name": name,
                "Quantity": qty,
                "SKU Unit Original Price": price,
                "Seller Discount": vouch,
                "Order Amount": net_rev,
            })
            tt_settle.append({
                "Order ID": oid,
                "Settlement Time": dt_str,
                "Platform Commission": -comm,
                "Shipping Fee Seller": -ship,
                "Affiliate Commission": -aff,
                "Total Settlement Amount": net_rev - comm - ship - aff,
            })

        if is_ret:
            returns_rows.append({
                "order_id": oid,
                "platform": plat,
                "shop": shop,
                "platform_sku": sku,
                "return_date": f"2026-11-{min(30, day+1):02d}",
                "return_qty": 1,
                "refund_amount": price,
                "return_fee": 12000,
                "reason": "Khách đổi ý / Không vừa size",
            })

def write_csv(filename, rows):
    with (out / filename).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

write_csv("01_shopee_orders_50sku.csv", sp_orders)
write_csv("02_shopee_settlement_50sku.csv", sp_settle)
write_csv("03_tiktok_orders_50sku.csv", tt_orders)
write_csv("04_tiktok_settlement_50sku.csv", tt_settle)
write_csv("05_returns_50sku.csv", returns_rows)
write_csv("06_cost_catalog_50sku.csv", cost_rows)
write_csv("07_sku_mapping_50sku.csv", map_rows)
print("CREATED_50_SKU_DEMO_SET_AT:", out.resolve())