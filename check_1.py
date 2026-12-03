from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
a = Engine(ws).build()
print("UNALLOC_EVENTS:", [(e.platform, e.shop, e.component, e.amount, e.order_id, e.package_id) for e in getattr(a, "unallocated", [])])
print("HEALTH_KEYS:", list(a.health.keys()))
