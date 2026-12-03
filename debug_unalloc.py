import sqlite3
from ui.state import workspace
from marginiq.engine import Engine

ws = workspace()
# Tìm tất cả key settings trong SQLite của workspace
db_path = getattr(ws, "db_path", None) or getattr(ws, "path", None)
if db_path and str(db_path).endswith(".db"):
    con = sqlite3.connect(db_path)
    print("DB_KEYS:", [r[0] for r in con.execute("SELECT key FROM settings").fetchall()])

a = Engine(ws).build()
# Tìm đúng khoản phí chưa quy thuộc của tiktok · demo-tt
for k, v in a.health.items():
    if "alloc" in k or "unalloc" in k or "fee" in k:
        print(k, "->", v)
