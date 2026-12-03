from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")
txt = txt.replace("r.profit", "_get_prof(r)")
p.write_text(txt, encoding="utf-8")
print("FIXED_MAX_LOSS_GAIN")
