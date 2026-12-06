"""Import one file as one role into the workspace (stage -> validate -> single-transaction commit)."""
from __future__ import annotations
from dataclasses import replace
from typing import Optional

from .importer import read_table
from .ingest import IngestResult, process
from .mapping import Mapping, to_json
from .store import Workspace


def import_batch(ws: Workspace, *, file_hash: str, file_path, file_name: str, platform: str, shop: str, family: str, role: str, sheet: Optional[str],
                 header_row: int, mapping: Mapping, period: Optional[tuple] = None, complete: bool = False, encoding=None, delimiter=None,
                 date_basis: str = "ORDER_DATE") -> tuple:
    table = read_table(file_path, sheet, header_row, encoding, delimiter)
    res: IngestResult = process(table, role, mapping, platform, shop)
    if res.blocked:
        return None, res
    existing = ws.find_batch(shop, platform, role, file_hash)
    next_ver = (existing["mapping_version"] + 1) if existing else mapping.version
    m_ver = replace(mapping, version=next_ver)
    meta = dict(shop=shop, platform=platform, family=family, role=role, file_name=file_name, file_hash=file_hash, sheet=sheet, header_row=header_row,
                period_start=period[0].isoformat() if period else None, period_end=period[1].isoformat() if period else None,
                date_basis=date_basis, complete=complete, mapping=to_json(m_ver), n_rows=res.n_rows,
                issues=[dict(rule=i.rule_id, status=i.status, scope=i.scope, detail=i.detail, refs=list(i.refs)) for i in res.issues])
    bid = ws.upsert_batch(meta, res.facts)
    ws.set_settings(f"map|{platform}|{shop}|{family}|{role}", to_json(m_ver), bump=False)
    return bid, res