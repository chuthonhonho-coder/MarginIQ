from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
a = Engine(ws).build()
print("UNALLOC:", a.health.get("unallocated_by_scope") or [r for r in a.readiness if not r["ok"]])
print("SETTINGS_TT:", ws.get_settings("scope:tiktok:demo-tt"))
