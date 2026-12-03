from pathlib import Path

p = Path("views/overview.py")
txt = p.read_text(encoding="utf-8")

target = 'f"Có **{len(ov[\'shared_unallocated_costs\'])}'
if target in txt and "tot_unalloc =" not in txt:
    # Tìm thụt lề của dòng chứa target
    lines = txt.splitlines()
    for i, line in enumerate(lines):
        if "shared_unallocated_costs" in line and "tot_unalloc" in line:
            indent = line[:len(line) - len(line.lstrip())]
            # Chèn dòng tính tot_unalloc trước khối st.info/st.markdown
            insert_idx = max(0, i - 1)
            ind_prev = lines[insert_idx][:len(lines[insert_idx]) - len(lines[insert_idx].lstrip())]
            lines.insert(insert_idx, f"{ind_prev}tot_unalloc = sum(float(getattr(x, 'amount', 0) if not isinstance(x, dict) else x.get('amount', 0)) for x in ov.get('shared_unallocated_costs', []))")
            break
    p.write_text("\n".join(lines), encoding="utf-8")

print("FIXED_TOT_UNALLOC")
