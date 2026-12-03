from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")
txt = txt.replace("res_map = {r.sku_key: r for r in a.results}", "res_map = {getattr(r, 'key', getattr(r, 'sku_id', '')): r for r in a.results}")
txt = txt.replace('getattr(_f, "sku_key", None)', 'getattr(_f, "sku_key", getattr(_f, "key", None))')
p.write_text(txt, encoding="utf-8")
print("FIXED_KEY_ATTR")
