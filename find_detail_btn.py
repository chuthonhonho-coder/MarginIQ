from pathlib import Path

for vf in Path("views").glob("*.py"):
    lines = vf.read_text(encoding="utf-8").splitlines()
    for i, ln in enumerate(lines):
        if "Xem chi tiết" in ln or "skus.py" in ln or "detail.py" in ln:
            start = max(0, i - 3)
            end = min(len(lines), i + 6)
            print(f"=== {vf}:{i+1} ===")
            for k in range(start, end):
                print(f"{k+1}: {lines[k]}")
