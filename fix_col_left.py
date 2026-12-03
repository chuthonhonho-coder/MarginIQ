from pathlib import Path

p = Path("views/detail.py")
lines = p.read_text(encoding="utf-8").splitlines()

out = []
skip_indent = None
for line in lines:
    stripped = line.strip()
    if stripped in ("with col_left:", "with col_right:"):
        skip_indent = line[:len(line) - len(line.lstrip())]
        continue
    if skip_indent is not None:
        if stripped == "":
            out.append("")
            continue
        cur_ind = line[:len(line) - len(line.lstrip())]
        if len(cur_ind) > len(skip_indent):
            out.append(line[4:] if line.startswith("    ") else line.lstrip())
            continue
        else:
            skip_indent = None
    out.append(line)

p.write_text("\n".join(out), encoding="utf-8")
print("FIXED_COL_LEFT")

# In ra 45 dòng từ dòng 180 để xem phần Mục 3
for idx in range(175, min(len(out), 240)):
    print(f"{idx+1}: {out[idx]}")
