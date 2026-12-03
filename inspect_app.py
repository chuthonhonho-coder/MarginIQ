from pathlib import Path
lines = Path("app.py").read_text(encoding="utf-8").splitlines()
for idx, ln in enumerate(lines, 1):
    print(f"{idx}: {ln}")
