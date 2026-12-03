from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")

# 1. Sửa lại biến sample_f bị replace nhầm
txt = txt.replace("sample_(f.interpretation", "(sample_f.interpretation")
txt = txt.replace("sample_(f.suggested_action", "(sample_f.suggested_action")

# 2. Sửa lại hàm _short hoặc cắt gọn chuỗi hiển thị trong 3 thẻ (tối đa 105 ký tự cho diễn giải, 115 ký tự cho hành động)
txt = txt.replace("[:180]", "[:105]").replace("> 180", "> 105")
txt = txt.replace("[:130]", "[:115]").replace("> 130", "> 115")

# 3. Đảm bảo nhóm thẻ không bị trùng tên SKU (mỗi thẻ chỉ đại diện 1 SKU khác nhau)
old_grp = "groups = []"
if "by_rule = {}" in txt and "seen_sku_names = set()" not in txt:
    txt = txt.replace(
        "by_rule = {}",
        "by_rule = {}\n    seen_sku_names = set()",
        1,
    )
    txt = txt.replace(
        "for f in a.diag.findings:",
        """for f in sorted(a.diag.findings, key=lambda x: (0 if getattr(x, 'rule_id', '') == 'R01' else 1)):
        _sk_obj = res_map.get(getattr(f, 'sku_key', None))
        _sk_nm = getattr(_sk_obj, 'sku_name', None) or str(getattr(f, 'sku_key', ''))
        if _sk_nm in seen_sku_names:
            continue
        seen_sku_names.add(_sk_nm)""",
        1,
    )

p.write_text(txt, encoding="utf-8")
print("FIXED_OVERVIEW_CARDS_OK")
