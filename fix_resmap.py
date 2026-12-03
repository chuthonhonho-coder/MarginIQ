from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")
txt = txt.replace(
    "_seen_names = set()",
    "res_map = {r.sku_key: r for r in a.results}\n    _seen_names = set()",
    1,
)
p.write_text(txt, encoding="utf-8")
print("FIXED_RES_MAP")
