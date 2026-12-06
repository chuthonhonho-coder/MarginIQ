"""Synthetic demo workspace built through the REAL import path (50 SKUs, two platforms, two fee layouts). SYNTHETIC-TEST data."""
from __future__ import annotations
import io
from datetime import date
from decimal import Decimal as D
from openpyxl import Workbook

from .engine import scope_key, th_to_dict
from .diagnostics import Thresholds
from .mapping import Mapping
from .service import import_batch
from .store import Workspace

# platform, shop, sku, name, internal, price, cost, orders, fee_rate, seller_ship, spread_days, weight
SKUS = [
    # --- 7 SKU ĐẠI DIỆN TÌNH HUỐNG THUYẾT TRÌNH ---
    ("SHOPEE", "demo-sp", "SP-001", "Áo thun basic cotton 250gsm", "P01", 185000, 72000, 62, 0.14, 0, 29, 200),
    ("TIKTOK", "demo-tt", "TT-001", "Áo thun basic cotton 250gsm", "P01", 175000, 72000, 46, 0.22, 9500, 29, 200),
    ("TIKTOK", "demo-tt", "TT-003", "Túi tote canvas in họa tiết", "P03", 110000, 96000, 22, 0.17, 14000, 25, 300),
    ("SHOPEE", "demo-sp", "SP-103", "Vớ cotton cổ cao (set 3 đôi)", "P05", 49000, 16000, 44, 0.18, 6500, 29, 90),
    ("TIKTOK", "demo-tt", "TT-005", "Vớ cotton cổ cao (set 3 đôi)", "P05", 45000, 16000, 60, 0.12, 0, 29, 90),
    ("TIKTOK", "demo-tt", "TT-004", "Mũ lưỡi trai kaki thêu chữ", "P04", 95000, None, 15, 0.15, 0, 22, 150),
    ("TIKTOK", "demo-tt", "TT-006", "Áo khoác gió 2 lớp chống nước", "P06", 420000, 260000, 3, 0.15, 0, 2, 450),
    ("TIKTOK", "demo-tt", "TT-007", "Khăn choàng len họa tiết", "P07", 180000, 95000, 4, 0.15, 0, 3, 250),

    # --- 42 SKU THỰC TẾ MỞ RỘNG (ĐỦ 50 SKU) ---
    ("SHOPEE", "demo-sp", "SP-002", "Quần jeans ống suông wash", "P02", 330000, 195000, 28, 0.18, 0, 28, 600),
    ("TIKTOK", "demo-tt", "TT-002", "Quần jeans ống suông wash", "P02", 320000, 195000, 31, 0.15, 0, 27, 600),
    ("SHOPEE", "demo-sp", "SP-004", "Áo polo nam pique phối cổ", "P08", 245000, 98000, 41, 0.15, 0, 28, 250),
    ("TIKTOK", "demo-tt", "TT-008", "Áo polo nam pique phối cổ", "P08", 239000, 98000, 29, 0.16, 0, 27, 250),
    ("SHOPEE", "demo-sp", "SP-005", "Áo sơ mi Oxford tay dài", "P09", 279000, 115000, 34, 0.15, 0, 27, 280),
    ("SHOPEE", "demo-sp", "SP-006", "Quần short kaki lưng thun", "P10", 169000, 68000, 49, 0.14, 0, 29, 260),
    ("SHOPEE", "demo-sp", "SP-007", "Áo hoodie nỉ bông form rộng", "P11", 359000, 152000, 26, 0.16, 0, 26, 550),
    ("TIKTOK", "demo-tt", "TT-009", "Áo hoodie nỉ bông form rộng", "P11", 349000, 152000, 24, 0.17, 0, 26, 550),
    ("SHOPEE", "demo-sp", "SP-008", "Quần tây ống đứng công sở", "P12", 310000, 128000, 25, 0.15, 0, 25, 420),
    ("SHOPEE", "demo-sp", "SP-009", "Áo thun tay lỡ unisex", "P13", 159000, 62000, 55, 0.14, 0, 29, 210),
    ("TIKTOK", "demo-tt", "TT-010", "Áo thun tay lỡ unisex", "P13", 155000, 62000, 42, 0.15, 0, 28, 210),
    ("SHOPEE", "demo-sp", "SP-010", "Chân váy chữ A lưng cao", "P14", 219000, 88000, 32, 0.15, 0, 27, 310),
    ("SHOPEE", "demo-sp", "SP-011", "Đầm babydoll cổ vuông", "P15", 265000, 108000, 27, 0.15, 0, 26, 340),
    ("SHOPEE", "demo-sp", "SP-012", "Áo len dệt kim cổ lọ", "P16", 239000, 96000, 23, 0.15, 0, 24, 380),
    ("SHOPEE", "demo-sp", "SP-013", "Quần jogger nỉ bo gấu", "P17", 229000, 92000, 33, 0.15, 0, 28, 460),
    ("SHOPEE", "demo-sp", "SP-014", "Áo cardigan len mỏng", "P18", 249000, 102000, 25, 0.15, 0, 25, 330),
    ("SHOPEE", "demo-sp", "SP-015", "Thắt lưng da khóa kim loại", "P19", 149000, 52000, 39, 0.14, 0, 28, 180),
    ("SHOPEE", "demo-sp", "SP-016", "Balo laptop chống sốc 15.6 inch", "P20", 389000, 168000, 21, 0.16, 0, 27, 680),
    ("SHOPEE", "demo-sp", "SP-017", "Túi đeo chéo vải dù mini", "P21", 135000, 49000, 45, 0.14, 0, 29, 220),
    ("TIKTOK", "demo-tt", "TT-011", "Túi đeo chéo vải dù mini", "P21", 132000, 49000, 33, 0.15, 0, 27, 220),
    ("SHOPEE", "demo-sp", "SP-018", "Ví da cầm tay nam dáng ngang", "P22", 179000, 66000, 30, 0.14, 0, 26, 160),
    ("SHOPEE", "demo-sp", "SP-019", "Set 5 đôi tất cổ ngắn thể thao", "P23", 79000, 29000, 52, 0.15, 0, 29, 120),
    ("SHOPEE", "demo-sp", "SP-020", "Áo croptop gân tăm ôm dáng", "P24", 119000, 44000, 47, 0.14, 0, 28, 150),
    ("TIKTOK", "demo-tt", "TT-012", "Áo croptop gân tăm ôm dáng", "P24", 115000, 44000, 36, 0.15, 0, 27, 150),
    ("SHOPEE", "demo-sp", "SP-021", "Quần culottes ống rộng vải đũi", "P25", 209000, 84000, 30, 0.15, 0, 27, 350),
    ("SHOPEE", "demo-sp", "SP-022", "Áo blazer nữ 2 lớp form chuẩn", "P26", 420000, 185000, 17, 0.16, 0, 25, 590),
    ("SHOPEE", "demo-sp", "SP-023", "Áo ba lỗ cotton mặc lót (set 2)", "P27", 139000, 54000, 40, 0.14, 0, 28, 180),
    ("SHOPEE", "demo-sp", "SP-024", "Mũ bucket vải canvas 2 mặt", "P28", 99000, 36000, 37, 0.14, 0, 27, 140),
    ("SHOPEE", "demo-sp", "SP-025", "Áo sơ mi đũi cổ tàu", "P29", 235000, 95000, 26, 0.15, 0, 26, 260),
    ("SHOPEE", "demo-sp", "SP-026", "Quần legging tập gym co giãn", "P30", 175000, 69000, 33, 0.14, 0, 28, 240),
    ("SHOPEE", "demo-sp", "SP-027", "Áo khoác denim wash cổ điển", "P31", 395000, 172000, 19, 0.16, 0, 26, 650),
    ("SHOPEE", "demo-sp", "SP-028", "Set đồ bộ mặc nhà cotton lụa", "P32", 215000, 86000, 35, 0.15, 0, 28, 320),
    ("TIKTOK", "demo-tt", "TT-013", "Set đồ bộ mặc nhà cotton lụa", "P32", 209000, 86000, 25, 0.16, 0, 26, 320),
    ("SHOPEE", "demo-sp", "SP-029", "Áo giữ nhiệt cổ tròn co giãn", "P33", 145000, 56000, 43, 0.14, 0, 27, 190),
    ("SHOPEE", "demo-sp", "SP-030", "Găng tay chống nắng xỏ ngón", "P34", 59000, 34000, 28, 0.17, 7500, 25, 80),
    ("SHOPEE", "demo-sp", "SP-031", "Dây buộc tóc scrunchie lụa (set 4)", "P35", 49000, 16000, 42, 0.15, 0, 28, 60),
    ("SHOPEE", "demo-sp", "SP-032", "Áo gile len họa tiết quả trám", "P36", 195000, 78000, 24, 0.15, 0, 25, 290),
    ("SHOPEE", "demo-sp", "SP-033", "Quần baggy kaki nữ lưng cao", "P37", 249000, 102000, 28, 0.15, 0, 26, 410),
    ("SHOPEE", "demo-sp", "SP-034", "Túi đựng mỹ phẩm du lịch", "P38", 89000, 32000, 35, 0.14, 0, 27, 150),
    ("SHOPEE", "demo-sp", "SP-035", "Kính râm gọng vuông retro", "P39", 159000, 55000, 31, 0.14, 0, 26, 110),
    ("SHOPEE", "demo-sp", "SP-036", "Tất lười chống tuột gót (set 3)", "P40", 55000, 19000, 48, 0.15, 0, 29, 75),
    ("SHOPEE", "demo-sp", "SP-037", "Áo len cardigan dáng ngắn", "P41", 225000, 91000, 22, 0.15, 0, 25, 310),
]


def _xlsx(rows, sheet="Data") -> bytes:
    wb = Workbook(); ws = wb.active; ws.title = sheet
    for r in rows:
        ws.append(r)
    b = io.BytesIO(); wb.save(b)
    return b.getvalue()


def _day(i, n, spread):
    return date(2026, 11, 1 + (i * spread) // max(n, 1) % 30).isoformat()


def build_files() -> dict:
    tt_sales = [["Order ID", "Line ID", "SKU ID", "Product Name", "Quantity", "Net Product Revenue", "Currency", "Order Date", "Package ID"]]
    tt_fees = [["Transaction ID", "Order ID", "Line ID", "Package ID", "Fee Type", "Amount", "Currency", "Date"]]
    tt_ret = [["Return ID", "Order ID", "Line ID", "Qty", "Return Status"]]
    sp = [["Order ID", "SKU ID", "Product", "Qty", "Net Revenue", "Currency", "Order Date", "Commission Fee", "Service Fee", "Seller Shipping Cost"]]
    cat = [["Internal ID", "Platform", "Shop", "SKU ID", "Product", "Unit Cost", "Currency", "Effective Date", "Weight (g)"]]
    for plat, shop, sku, nm, iid, price, cost, n, fee, ship, spread, w in SKUS:
        cat.append([iid, plat, shop, sku, nm, cost, "VND", "2026-01-01", w])
        for i in range(n):
            oid, d = f"{sku}-{i:03d}", _day(i, n, spread)
            if plat == "TIKTOK":
                tt_sales.append([oid, "1", sku, nm, 1, price, "VND", d, f"PK-{oid}"])
                tt_fees.append([f"F1-{oid}", oid, "1", None, "Commission Fee", -round(price * fee), "VND", d])
                if ship:
                    tt_fees.append([f"F2-{oid}", oid, "1", None, "Shipping Fee (Seller)", -ship, "VND", d])
                    tt_fees.append([f"F3-{oid}", oid, "1", None, "Platform Shipping Subsidy", -4000, "VND", d])
            else:
                sp.append([oid, sku, nm, 1, price, "VND", d, round(price * fee * 0.8), round(price * fee * 0.2), ship])
    for sku, price in (("TT-006", 420000), ("TT-007", 180000)):
        tt_sales.append(["O-MULTI", sku[-1], sku, "multi", 1, price, "VND", "2026-11-03", "PK-MULTI"])
    tt_fees.append(["F-MULTI", "O-MULTI", None, "PK-MULTI", "Carrier Shipping", -32000, "VND", "2026-11-03"])
    tt_fees.append(["F-ADS", None, None, None, "Ad Spend", -1500000, "VND", "2026-11-15"])
    tt_fees.append(["F-TOT", None, None, None, "Statement Total", -999999, "VND", "2026-11-30"])
    for i in range(6):
        tt_ret.append([f"R{i}", f"TT-001-{i:03d}", "1", 1, "Restocked - resalable" if i < 3 else "Received - not inspected"])
    return dict(tt_sales=_xlsx(tt_sales), tt_fees=_xlsx(tt_fees), tt_returns=_xlsx(tt_ret), sp_income=_xlsx(sp), catalog=_xlsx(cat))


def _m(plat, shop, fam, a, **params):
    return Mapping(plat, shop, fam, "v1", 1, a, frozenset(a), {}, (), params)


def load_demo(ws: Workspace):
    F = build_files()
    per, cov = (date(2026, 11, 1), date(2026, 11, 30)), True
    def put(name, data, plat, shop, fam, role, m, period=None, complete=False):
        h, p = ws.save_file(data, name)
        import io as _io
        from openpyxl import load_workbook
        hdr = [c.value for c in next(load_workbook(_io.BytesIO(data)).active.iter_rows(max_row=1))]
        m = Mapping(m.platform, m.shop_id, m.report_family, m.profile_version, 1, m.assignments, m.confirmed, {}, tuple(hdr), m.params)
        bid, res = import_batch(ws, file_hash=h, file_path=p, file_name=name, platform=plat, shop=shop, family=fam, role=role, sheet="Data", header_row=1,
                                mapping=m, period=period, complete=complete)
        assert bid, [i.detail for i in res.issues]
    tt = "demo-tt"
    put("tt_order_export.xlsx", F["tt_sales"], "TIKTOK", tt, "TT-01", "SALES_LINES", _m("TIKTOK", tt, "TT-01", dict(
        order_id="Order ID", order_line_id="Line ID", platform_sku_id="SKU ID", product_name="Product Name", quantity="Quantity", approved_revenue="Net Product Revenue",
        currency="Currency", order_created_at="Order Date", package_id="Package ID"), locale="en"), per, cov)
    put("tt_settled_transactions.xlsx", F["tt_fees"], "TIKTOK", tt, "TT-02", "FEE_EVENTS", _m("TIKTOK", tt, "TT-02", dict(
        event_id="Transaction ID", order_id="Order ID", order_line_id="Line ID", package_id="Package ID", fee_type="Fee Type", fee_amount="Amount", currency="Currency", event_at="Date"),
        locale="en", sign="cost_negative", fee_layout="long", fee_type_map={
            "Commission Fee": dict(event_type="FEE", party="SELLER", component="commission"), "Shipping Fee (Seller)": dict(event_type="SHIPPING", party="SELLER", component="shipping_seller"),
            "Platform Shipping Subsidy": dict(event_type="SHIPPING", party="PLATFORM", component="shipping_platform"),
            "Carrier Shipping": dict(event_type="SHIPPING", party="SELLER", component="carrier_shipping"), "Ad Spend": dict(event_type="MARKETING", party="SELLER", component="ads"),
            "Statement Total": dict(event_type="IGNORE", party="UNKNOWN", component="total")}))
    put("tt_returns.xlsx", F["tt_returns"], "TIKTOK", tt, "TT-01", "RETURN_EVENTS", _m("TIKTOK", tt, "TT-01", dict(
        event_id="Return ID", order_id="Order ID", order_line_id="Line ID", quantity="Qty", restock_status="Return Status"), locale="en",
        restock_map={"Restocked - resalable": "RESTOCKED_RESALABLE", "Received - not inspected": "RECEIVED_UNCONFIRMED"}))
    sp = "demo-sp"
    sa = dict(order_id="Order ID", platform_sku_id="SKU ID", product_name="Product", quantity="Qty", approved_revenue="Net Revenue", currency="Currency", order_created_at="Order Date")
    put("sp_income_report.xlsx", F["sp_income"], "SHOPEE", sp, "SP-01", "SALES_LINES", _m("SHOPEE", sp, "SP-01", sa, locale="en"), per, cov)
    put("sp_income_report.xlsx", F["sp_income"], "SHOPEE", sp, "SP-01", "FEE_EVENTS", _m("SHOPEE", sp, "SP-01", dict(
        order_id="Order ID", platform_sku_id="SKU ID", currency="Currency", event_at="Order Date"), locale="en", sign="cost_positive", fee_layout="wide",
        fee_columns=["Commission Fee", "Service Fee", "Seller Shipping Cost"], fee_type_map={
            "Commission Fee": dict(event_type="FEE", party="SELLER", component="commission"), "Service Fee": dict(event_type="FEE", party="SELLER", component="service_fee"),
            "Seller Shipping Cost": dict(event_type="SHIPPING", party="SELLER", component="shipping_seller")}))
    put("catalog.xlsx", F["catalog"], "TIKTOK", "*", "CO-01", "COST_CATALOG", _m("TIKTOK", "*", "CO-01", dict(
        internal_product_id="Internal ID", platform="Platform", shop="Shop", platform_sku_id="SKU ID", product_name="Product", unit_cost="Unit Cost", currency="Currency",
        effective_date="Effective Date", chargeable_weight="Weight (g)"), locale="en"))
    ws.set_settings("global", dict(period_start=per[0].isoformat(), period_end=per[1].isoformat(), date_basis="ORDER_DATE", label="Dữ liệu mẫu 50 SKU (SYNTHETIC-TEST), không phải xuất từ Seller Center",
                                   thresholds=th_to_dict(Thresholds(target_margin=D("0.20"), fee_share_warning=D("0.22"), cost_share_warning=D("0.65"), low_obs_min_days=5,
                                                                    low_obs_min_orders=5, return_rate_threshold=D("0.10"), channel_gap=D("0.10")))))
    for plat, shop in (("TIKTOK", tt), ("SHOPEE", sp)):
        ws.set_settings(scope_key(plat, shop), dict(revenue_def="NET_OF_SELLER_DISCOUNT", revenue_basis_approved=True, approval_note="Demo: giả định đã được Finance duyệt", net_of_refund=True,
                                                    fee_coverage_confirmed=True, return_cohort_mature=True, policies=[]))