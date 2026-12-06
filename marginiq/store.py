"""Local persistence (SQLite, stdlib). Batches are idempotent (shop+platform+role+file hash); every commit is one transaction,
so a failed import never damages the last good state. Original files are kept by hash to allow re-mapping without re-upload."""
from __future__ import annotations
import hashlib, json, shutil, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY, shop TEXT, platform TEXT, family TEXT, role TEXT, file_name TEXT, file_hash TEXT,
  sheet TEXT, header_row INT, period_start TEXT, period_end TEXT, date_basis TEXT DEFAULT 'ORDER_DATE', complete INT DEFAULT 0, active INT DEFAULT 1,
  mapping_json TEXT, mapping_version INT DEFAULT 1, n_rows INT, n_facts INT, issues_json TEXT, created_at TEXT, updated_at TEXT,
  UNIQUE(shop, platform, role, file_hash));
CREATE TABLE IF NOT EXISTS facts(batch_id TEXT, kind TEXT, key TEXT, body TEXT);
CREATE INDEX IF NOT EXISTS ix_facts ON facts(batch_id, kind);
CREATE TABLE IF NOT EXISTS settings(scope TEXT PRIMARY KEY, body TEXT);
CREATE TABLE IF NOT EXISTS snapshots(id TEXT PRIMARY KEY, label TEXT, created_at TEXT, period_start TEXT, period_end TEXT, date_basis TEXT,
  thresholds_version TEXT, calculation_version TEXT, batches_json TEXT, summary_json TEXT, results_json TEXT, findings_json TEXT);
"""
MANUAL_ID = "MANUAL-CATALOG"


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def batch_id(shop, platform, role, file_hash) -> str:
    return "B" + hashlib.sha1(f"{shop}|{platform}|{role}|{file_hash}".encode()).hexdigest()[:10]


class Workspace:
    def __init__(self, home):
        self.home = Path(home)
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "uploads").mkdir(exist_ok=True)
        self.db = self.home / "marginiq.sqlite3"
        with self._c() as c:
            c.executescript(SCHEMA)
            cols = {r["name"] for r in c.execute("PRAGMA table_info(batches)").fetchall()}
            if "date_basis" not in cols:
                c.execute("ALTER TABLE batches ADD COLUMN date_basis TEXT DEFAULT 'ORDER_DATE'")

    def _c(self):
        c = sqlite3.connect(self.db, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    # ---- revision / settings ----
    def rev(self) -> int:
        with self._c() as c:
            r = c.execute("SELECT body FROM settings WHERE scope='_rev'").fetchone()
        return int(r["body"]) if r else 0

    def _bump(self, c):
        r = c.execute("SELECT body FROM settings WHERE scope='_rev'").fetchone()
        c.execute("INSERT OR REPLACE INTO settings(scope, body) VALUES('_rev', ?)", (str(int(r["body"]) + 1 if r else 1),))

    def get_settings(self, scope: str, default=None):
        with self._c() as c:
            r = c.execute("SELECT body FROM settings WHERE scope=?", (scope,)).fetchone()
        return json.loads(r["body"]) if r else (default if default is not None else {})

    def set_settings(self, scope: str, body: dict, bump=True):
        with self._c() as c:
            c.execute("INSERT OR REPLACE INTO settings(scope, body) VALUES(?, ?)", (scope, json.dumps(body, ensure_ascii=False)))
            if bump:
                self._bump(c)

    # ---- files ----
    def save_file(self, data: bytes, name: str) -> tuple:
        h = hashlib.sha256(data).hexdigest()
        ext = Path(name).suffix.lower()
        p = self.home / "uploads" / f"{h}{ext}"
        if not p.exists():
            p.write_bytes(data)
        return h, p

    def file_path(self, file_hash: str, name: str) -> Path:
        return self.home / "uploads" / f"{file_hash}{Path(name).suffix.lower()}"

    # ---- batches ----
    def find_batch(self, shop, platform, role, file_hash) -> Optional[dict]:
        with self._c() as c:
            r = c.execute("SELECT * FROM batches WHERE id=?", (batch_id(shop, platform, role, file_hash),)).fetchone()
        return dict(r) if r else None

    def upsert_batch(self, meta: dict, facts: list) -> str:
        """facts: [(kind, key, body_dict)]. One transaction: replace batch + facts + bump revision, or change nothing."""
        bid = meta.get("id") or batch_id(meta["shop"], meta["platform"], meta["role"], meta["file_hash"])
        with self._c() as c:
            old = c.execute("SELECT created_at, active, mapping_version FROM batches WHERE id=?", (bid,)).fetchone()
            m_ver = (old["mapping_version"] + 1) if old else 1
            row = dict(id=bid, shop=meta["shop"], platform=meta["platform"], family=meta.get("family", ""), role=meta["role"], file_name=meta["file_name"],
                       file_hash=meta["file_hash"], sheet=meta.get("sheet"), header_row=meta.get("header_row"), period_start=meta.get("period_start"),
                       period_end=meta.get("period_end"), date_basis=meta.get("date_basis", "ORDER_DATE"), complete=int(bool(meta.get("complete"))),
                       active=old["active"] if old else 1, mapping_json=json.dumps(meta.get("mapping", {}), ensure_ascii=False),
                       mapping_version=m_ver, n_rows=meta.get("n_rows", 0), n_facts=len(facts),
                       issues_json=json.dumps(meta.get("issues", []), ensure_ascii=False),
                       created_at=old["created_at"] if old else _now(), updated_at=_now())
            c.execute(f"INSERT OR REPLACE INTO batches({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values()))
            c.execute("DELETE FROM facts WHERE batch_id=?", (bid,))
            enriched = []
            for k, key, b in facts:
                nb = {**b, "_batch_id": bid, "_file_hash": meta["file_hash"], "_mapping_version": m_ver, "_date_basis": row["date_basis"]}
                enriched.append((bid, k, key, json.dumps(nb, ensure_ascii=False)))
            c.executemany("INSERT INTO facts(batch_id, kind, key, body) VALUES(?,?,?,?)", enriched)
            self._bump(c)
        return bid

    def list_batches(self) -> list:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT * FROM batches ORDER BY created_at")]

    def set_active(self, bid: str, active: bool):
        with self._c() as c:
            c.execute("UPDATE batches SET active=? WHERE id=?", (int(active), bid))
            self._bump(c)

    def delete_batch(self, bid: str):
        with self._c() as c:
            r = c.execute("SELECT file_hash, file_name FROM batches WHERE id=?", (bid,)).fetchone()
            c.execute("DELETE FROM facts WHERE batch_id=?", (bid,))
            c.execute("DELETE FROM batches WHERE id=?", (bid,))
            self._bump(c)
            left = c.execute("SELECT 1 FROM batches WHERE file_hash=?", (r["file_hash"],)).fetchone() if r else True
        if r and not left:
            p = self.file_path(r["file_hash"], r["file_name"])
            p.unlink(missing_ok=True)

    def facts(self, kind: str, active_only=True) -> list:
        q = ("SELECT f.batch_id, f.key, f.body FROM facts f JOIN batches b ON b.id=f.batch_id WHERE f.kind=?" + (" AND b.active=1" if active_only else "")
             + " ORDER BY b.created_at, f.rowid")
        with self._c() as c:
            return [(r["batch_id"], r["key"], json.loads(r["body"])) for r in c.execute(q, (kind,))]

    # ---- snapshots (spec 12.2 / 9.4) ----
    def save_snapshot(self, label: str, period_start: str, period_end: str, date_basis: str, thresholds_version: str,
                      calculation_version: str, batches: list, summary: dict, results: list, findings: list) -> str:
        ts = _now()
        sid = "SNAP-" + hashlib.sha1(f"{label}|{ts}|{len(results)}".encode()).hexdigest()[:8].upper()
        with self._c() as c:
            c.execute(
                "INSERT INTO snapshots(id, label, created_at, period_start, period_end, date_basis, thresholds_version, calculation_version, "
                "batches_json, summary_json, results_json, findings_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (sid, label, ts, period_start, period_end, date_basis, thresholds_version, calculation_version,
                 json.dumps(batches, ensure_ascii=False, default=str),
                 json.dumps(summary, ensure_ascii=False, default=str),
                 json.dumps(results, ensure_ascii=False, default=str),
                 json.dumps(findings, ensure_ascii=False, default=str)),
            )
        return sid

    def list_snapshots(self) -> list:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT * FROM snapshots ORDER BY created_at DESC")]

    def reset(self):
        import gc, time
        gc.collect()
        for _ in range(5):
            try:
                self.db.unlink(missing_ok=True)
                break
            except PermissionError:
                time.sleep(0.15)
        fdir = getattr(self, "files_dir", self.home / "files")
        if fdir.exists():
            shutil.rmtree(fdir, ignore_errors=True)
        self._init()