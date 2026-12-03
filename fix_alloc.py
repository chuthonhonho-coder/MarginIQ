from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
for key in ("tiktok:demo-tt", "scope:tiktok:demo-tt", "tiktok|demo-tt"):
    cur = ws.get_settings(key)
    if cur:
        rules = cur.get("allocation_rules") or {}
        rules["carrier_shipping"] = {"driver": "revenue", "approved": True}
        cur["allocation_rules"] = rules
        ws.set_settings(key, cur)
        print("UPDATED:", key)

a = Engine(ws).build()
print("REMAINING_UNALLOC:", [r for r in a.readiness if not r["ok"]])
