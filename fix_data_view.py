from pathlib import Path

p = Path("views/data.py")
txt = p.read_text(encoding="utf-8")

# 1. Bổ sung 'RET-04' vào từ điển FAMILIES nếu chưa có
if '"RET-04"' not in txt and "'RET-04'" not in txt:
    txt = txt.replace(
        "FAMILIES = {",
        'FAMILIES = {\n    "RET-04": "Hoàn trả & Trả hàng hoàn tiền (RET-04)",',
        1,
    )

# 2. Thay FAMILIES[k] bằng FAMILIES.get(k, k) để an toàn tuyệt đối
txt = txt.replace("FAMILIES[k]", "FAMILIES.get(k, k)")

p.write_text(txt, encoding="utf-8")
print("FIXED_DATA_VIEW_RET04")
