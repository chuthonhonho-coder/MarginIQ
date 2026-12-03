from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")

# 1. Lấy đúng giá trị lợi nhuận trên SkuProfit (scoped_profit / net_profit / profit)
old_prof = '_valid_res = [r for r in a.results if getattr(r, "profit", None) is not None]'
new_prof = '''def _get_prof(r):
        for attr in ("scoped_profit", "net_profit", "profit", "contribution_margin"):
            val = getattr(r, attr, None)
            if val is not None:
                return float(val)
        return None
    _valid_res = [(r, _get_prof(r)) for r in a.results if _get_prof(r) is not None]'''

txt = txt.replace(old_prof, new_prof)
txt = txt.replace('[r for r in _valid_res if r.profit < 0], key=lambda x: x.profit', '[r for r, p in _valid_res if p < 0], key=lambda x: _get_prof(x)')
txt = txt.replace('[r for r in _valid_res if r.profit > 0], key=lambda x: x.profit', '[r for r, p in _valid_res if p > 0], key=lambda x: _get_prof(x)')
txt = txt.replace('rl.profit', '_get_prof(rl)')
txt = txt.replace('rg.profit', '_get_prof(rg)')

# 2. Lấy đúng tên tiếng Việt của sản phẩm (sku_title / title / product_name / name)
txt = txt.replace(
    'nm = getattr(r, "name", None) or code',
    'nm = getattr(r, "sku_title", None) or getattr(r, "product_name", None) or getattr(r, "title", None) or getattr(r, "name", None) or code'
)
txt = txt.replace(
    '_nm = getattr(_res, "name", None) or getattr(_res, "sku_name", None)',
    '_nm = getattr(_res, "sku_title", None) or getattr(_res, "product_name", None) or getattr(_res, "title", None) or getattr(_res, "name", None) or getattr(_res, "sku_name", None)'
)

# 3. Khôi phục đúng tổng tiền chi phí cấp Shop (1.500.000)
txt = txt.replace(
    "tot_unalloc = sum(float(getattr(x, 'amount', 0) if not isinstance(x, dict) else x.get('amount', 0)) for x in ov.get('shared_unallocated_costs', []))",
    "tot_unalloc = sum(float(x.get('total', x.get('amount', x.get('value', 0))) if isinstance(x, dict) else getattr(x, 'total', getattr(x, 'amount', 0))) for x in ov.get('shared_unallocated_costs', []))"
)

p.write_text(txt, encoding="utf-8")
print("ALL_FIXED_BUTTERFLY_AND_NAMES")
