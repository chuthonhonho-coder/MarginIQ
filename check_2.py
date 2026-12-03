from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
a = Engine(ws).build()

for attr in dir(a):
    if "alloc" in attr or "fee" in attr or "unalloc" in attr:
        val = getattr(a, attr)
        if not callable(val):
            print(attr, "->", val)
