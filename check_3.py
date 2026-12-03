from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
a = Engine(ws).build()
for gr in a.groups:
    if gr.get("n_unallocated"):
        print("SCOPE:", gr.get("scope"), "| n_unallocated:", gr["n_unallocated"])
        for x in gr.get("unallocated", []):
            print("  ->", x)
