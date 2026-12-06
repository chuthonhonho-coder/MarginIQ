"""What a file can provide. Logical report groups (v1.4 FINAL); real column layouts are mapped by the user and saved per shop/family/role."""
FAMILIES = {
    "SALES-01": "SALES-01 · Dữ liệu bán hàng / Đơn hàng / SKU (Lõi)",
    "FIN-02": "FIN-02 · Dữ liệu tài chính / Doanh thu / Phí (Lõi)",
    "COST-03": "COST-03 · Danh mục sản phẩm & Giá vốn (Lõi)",
    "AFS-04": "AFS-04 · Hoàn tiền / Trả hàng / Hủy / Đổi (Có điều kiện)",
    "PROMO-05": "PROMO-05 · Khuyến mãi / Quảng cáo / Affiliate (Có điều kiện)",
    "SHIP-06": "SHIP-06 · Kiện hàng / Vận chuyển / Fulfillment (Có điều kiện)",
    "EXCLUDED-07": "EXCLUDED-07 · Rút tiền / Payout / Thanh toán người mua (Loại trừ)",
}
FAMILY_DEFAULT_ROLE = {
    "SALES-01": "SALES_LINES",
    "FIN-02": "FEE_EVENTS",
    "COST-03": "COST_CATALOG",
    "AFS-04": "RETURN_EVENTS",
    "PROMO-05": "FEE_EVENTS",
    "SHIP-06": "SHIPPING_EVENTS",
    "EXCLUDED-07": "EXCLUDED",
}
PLATFORMS = ["TIKTOK", "SHOPEE"]

ROLES = {
    "SALES_LINES": ("Dòng bán hàng (SKU theo đơn — SALES-01)", {
        "platform_sku_id": (True, True, "SKU ID"),
        "order_id": (True, True, "Order ID"),
        "quantity": (True, True, "Số lượng"),
        "approved_revenue": (True, True, "Doanh thu (Approved Revenue)"),
        "currency": (True, True, "Tiền tệ"),
        "order_created_at": (True, True, "Ngày (theo date basis)"),
        "order_line_id": (False, True, "Order line ID"),
        "package_id": (False, False, "Package ID"),
        "product_name": (False, False, "Tên sản phẩm"),
        "order_status": (False, True, "Trạng thái đơn hàng"),
        "line_status": (False, True, "Trạng thái dòng SKU"),
        "canceled_quantity": (False, True, "Số lượng hủy"),
    }),
    "FEE_EVENTS": ("Phí / Chi phí / Marketing / Hoàn tiền (FIN-02 / PROMO-05)", {
        "fee_type": (True, True, "Loại phí / chiến dịch (cột)"),
        "fee_amount": (True, True, "Số tiền"),
        "currency": (True, True, "Tiền tệ"),
        "order_id": (False, True, "Order ID"),
        "platform_sku_id": (False, True, "SKU ID"),
        "order_line_id": (False, True, "Order line ID"),
        "package_id": (False, False, "Package ID"),
        "campaign_id": (False, False, "Campaign / Affiliate ID"),
        "event_at": (False, False, "Ngày"),
        "event_id": (False, True, "Mã giao dịch/sự kiện"),
    }),
    "RETURN_EVENTS": ("Hoàn tiền / Trả hàng / Hủy / Đổi (AFS-04)", {
        "order_id": (True, True, "Order ID"),
        "quantity": (True, True, "Số lượng trả"),
        "platform_sku_id": (False, True, "SKU ID"),
        "order_line_id": (False, True, "Order line ID"),
        "restock_status": (False, True, "Tình trạng nhập kho / bán lại"),
        "event_at": (False, False, "Ngày"),
        "event_id": (False, True, "Mã sự kiện"),
    }),
    "SHIPPING_EVENTS": ("Kiện hàng & Cước vận chuyển (SHIP-06)", {
        "order_id": (True, True, "Order ID"),
        "package_id": (False, True, "Package ID"),
        "platform_sku_id": (False, True, "SKU ID"),
        "order_line_id": (False, True, "Order line ID"),
        "fee_amount": (False, True, "Cước vận chuyển seller chịu"),
        "currency": (False, True, "Tiền tệ"),
        "chargeable_weight": (False, False, "Trọng lượng tính cước"),
        "event_at": (False, False, "Ngày"),
        "event_id": (False, True, "Mã vận đơn / sự kiện"),
    }),
    "COST_CATALOG": ("Danh mục sản phẩm & Giá vốn (COST-03)", {
        "internal_product_id": (True, True, "Mã sản phẩm nội bộ"),
        "platform_sku_id": (True, True, "SKU ID trên sàn"),
        "unit_cost": (True, True, "Giá vốn/đơn vị"),
        "currency": (True, True, "Tiền tệ giá vốn"),
        "effective_date": (True, True, "Ngày hiệu lực"),
        "platform": (False, True, "Nền tảng"),
        "shop": (False, True, "Mã shop"),
        "product_name": (False, False, "Tên sản phẩm"),
        "chargeable_weight": (False, False, "Trọng lượng tính cước"),
    }),
    "EXCLUDED": ("Loại trừ (EXCLUDED-07 — Payout / Buyer Payment)", {}),
}
EVENT_TYPES = [
    "FEE",
    "SHIPPING",
    "RETURN_SHIPPING",
    "MARKETING",
    "ADJUSTMENT",
    "REFUND",
    "CANCELLATION",
    "EXCHANGE",
    "RESTOCK",
    "TAX_REFERENCE",
    "IGNORE",
]
PARTIES = ["SELLER", "PLATFORM", "BUYER", "UNKNOWN"]
RESTOCKS = ["RESTOCKED_RESALABLE", "DAMAGED_NON_RESALABLE", "RECEIVED_UNCONFIRMED", "NOT_RECEIVED", "(không rõ)"]
QUANTITY_MODES = {
    "NET_EFFECTIVE": "Số lượng thực bán (đã trừ hủy / đã quyết toán)",
    "ORDERED_GROSS": "Số lượng đặt hàng ban đầu (cần trừ số lượng hủy / dòng hủy)",
}
STATUS_MEANINGS = ["COMPLETED", "CANCELED", "UNKNOWN"]
REVENUE_DEFS = {
    "NET_OF_SELLER_DISCOUNT": "Doanh thu sản phẩm sau giảm giá seller (LOCK-01)",
    "GROSS_LIST_PRICE": "Doanh thu theo giá niêm yết (trước giảm giá)",
    "OTHER": "Khác / chưa chắc (không dùng để so sánh kênh)",
}
DRIVERS = {"chargeable_weight": "Trọng lượng tính cước", "quantity": "Số lượng", "revenue": "Doanh thu"}


def spec(role: str) -> dict:
    return {k: (v[0], v[1]) for k, v in ROLES[role][1].items()}


def labels(role: str) -> dict:
    return {k: v[2] for k, v in ROLES[role][1].items()}