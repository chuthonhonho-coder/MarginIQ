from pathlib import Path

txt = Path("marginiq/engine.py").read_text(encoding="utf-8")
lines = txt.splitlines()
for i, line in enumerate(lines):
    if "Khoản chi phí cấp đơn/kiện" in line or "unalloc" in line.lower():
        start = max(0, i - 6)
        end = min(len(lines), i + 10)
        print(f"--- Line {i+1} ---")
        for j in range(start, end):
            print(f"{j+1}: {lines[j]}")
