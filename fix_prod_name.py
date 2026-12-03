from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")

# Lấy đúng thuộc tính .name của SkuProfit và format gọn mã SKU
txt = txt.replace(
    '_nm = getattr(_res, "sku_name", None) or str(_sk or "Sản phẩm")',
    '_nm = getattr(_res, "name", None) or getattr(_res, "sku_name", None) or (_sk[2] if isinstance(_sk, tuple) and len(_sk) >= 3 else str(_sk or "Sản phẩm"))'
)
txt = txt.replace(
    'sk_param = str(getattr(_f, "sku_key", "") or "")',
    'sk_param = _sk[2] if isinstance(_sk, tuple) and len(_sk) >= 3 else str(_sk or "")'
)

p.write_text(txt, encoding="utf-8")
print("DONE_PRODUCT_NAME")
