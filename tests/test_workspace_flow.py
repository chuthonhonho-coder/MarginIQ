"""Multi-source application flow on the REAL import path (SYNTHETIC-TEST files)."""
import io, sqlite3
from datetime import date
from decimal import Decimal as D
import pytest
from openpyxl import Workbook

from marginiq import demo
from marginiq.comparison import CompareStatus
from marginiq.engine import Engine, _CACHE, scope_key
from marginiq.ingest import process
from marginiq.importer import read_table
from marginiq.mapping import Mapping
from marginiq.models import ResultStatus
from marginiq.service import import_batch
from marginiq.store import Workspace


@pytest.fixture()
def ws(tmp_path):
    w = Workspace(tmp_path / "ws"); demo.load_demo(w); _CACHE.clear(); return w


def res(ws):
    a = Engine(ws).build()
    return a, {r.key[2]: r for r in a.results}


def test_demo_end_to_end_statuses(ws):
    a, r = res(ws)
    assert not a.blockers
    assert r["TT-001"].status == ResultStatus.CALCULABLE and r["TT-001"].scoped_profit == D("3199000")
    assert r["TT-001"].cogs_reversal == D(62000) * 3                                  # only 3 confirmed-resalable returns reverse COGS
    assert r["TT-003"].scoped_profit < 0 and r["TT-003"].event_costs["shipping_seller"] == D(14000) * 22   # platform subsidy excluded
    assert r["TT-004"].status == ResultStatus.INCOMPLETE and r["TT-004"].cogs is None                       # no cost: never 0
    assert r["TT-006"].status == ResultStatus.INCOMPLETE and r["TT-006"].unallocated_event_ids == ["F-MULTI"]
    assert any(u.reason == "shared_cost_no_attribution" for u in a.attr.shared_unallocated)                # shop-level ads stay shared


def test_two_platform_comparison_and_r06(ws):
    a, _ = res(ws)
    (A, B, cmp), = a.comparisons
    assert {A, B} == {"SHOPEE", "TIKTOK"} and cmp.status == CompareStatus.PARTIAL and set(cmp.pairs) == {"P1", "P2", "P5"}
    assert {f.metric["internal_product_id"] for f in a.diag.findings if f.rule_id == "R06"} == {"P5"}


def test_single_platform_has_no_comparison(ws):
    for b in ws.list_batches():
        if b["platform"] == "SHOPEE":
            ws.delete_batch(b["id"])
    a, _ = res(ws)
    assert a.comparisons == [] and a.results


def test_approved_allocation_policy_allocates_shared_package(ws):
    ws.set_settings(scope_key("TIKTOK", "demo-tt"), {**ws.get_settings(scope_key("TIKTOK", "demo-tt")),
                    "policies": [dict(component="carrier_shipping", driver="chargeable_weight", approved=True)]})
    a, r = res(ws)
    assert r["TT-006"].event_costs["carrier_shipping"] + r["TT-007"].event_costs["carrier_shipping"] == D(32000)     # reconciles to source
    assert r["TT-006"].status == ResultStatus.ALLOCATED and r["TT-007"].status == ResultStatus.ALLOCATED
    ws.set_settings(scope_key("TIKTOK", "demo-tt"), {**ws.get_settings(scope_key("TIKTOK", "demo-tt")), "policies": [dict(component="carrier_shipping", driver="chargeable_weight", approved=False)]})
    _, r = res(ws)
    assert r["TT-006"].status == ResultStatus.INCOMPLETE                                                              # unapproved driver is ignored


def test_scope_gates(ws):
    sk = scope_key("TIKTOK", "demo-tt"); base = ws.get_settings(sk)
    ws.set_settings(sk, {**base, "revenue_basis_approved": False}); _, r = res(ws)
    assert r["TT-001"].status == ResultStatus.BLOCKED and r["SP-101"].status == ResultStatus.CALCULABLE            # blocks only the affected scope
    ws.set_settings(sk, {**base, "fee_coverage_confirmed": False}); _, r = res(ws)
    assert r["TT-001"].status == ResultStatus.INCOMPLETE


def test_coverage_is_declared_not_inferred(ws):
    with sqlite3.connect(ws.db) as c:
        c.execute("UPDATE batches SET complete=0 WHERE platform='TIKTOK' AND role='SALES_LINES'")
    ws.set_settings("global", ws.get_settings("global"))                                                                # bump revision
    a, r = res(ws)
    assert not any(g["covered"] for g in a.groups if g["platform"] == "TIKTOK")
    (_, _, cmp), = a.comparisons
    assert cmp.status == CompareStatus.NOT_COMPARABLE and not [f for f in a.diag.findings if f.rule_id == "R06"]
    assert not [f for f in a.diag.findings if f.rule_id == "R07"]


def test_period_required_and_filters(ws):
    g = ws.get_settings("global")
    ws.set_settings("global", {**g, "period_start": "2026-11-10", "period_end": "2026-11-12"})
    a, r = res(ws)
    assert a.health["lines_outside_period"] > 0 and all(x.order_count < 50 for x in a.results)
    ws.set_settings("global", {k: v for k, v in g.items() if not k.startswith("period")})
    assert Engine(ws).build().blockers


def test_persistence_and_idempotent_reimport(ws):
    a1, _ = res(ws); n = len(ws.facts("sale"))
    b = next(x for x in ws.list_batches() if x["role"] == "SALES_LINES" and x["platform"] == "TIKTOK")
    from marginiq.mapping import from_json
    import json
    bid, _r = import_batch(ws, file_hash=b["file_hash"], file_path=ws.file_path(b["file_hash"], b["file_name"]), file_name=b["file_name"], platform=b["platform"], shop=b["shop"],
                           family=b["family"], role=b["role"], sheet=b["sheet"], header_row=b["header_row"], mapping=from_json(json.loads(b["mapping_json"])),
                           period=(date(2026, 11, 1), date(2026, 11, 30)), complete=True)
    assert bid == b["id"] and len(ws.facts("sale")) == n and len(ws.list_batches()) == 6
    _CACHE.clear()
    a2 = Engine(Workspace(ws.home)).build()                                                                             # fresh process-like reload
    assert [(r.key, r.status, r.scoped_profit) for r in a1.results] == [(r.key, r.status, r.scoped_profit) for r in a2.results]


def _sales_file(ws, rows, name="x.xlsx"):
    wb = Workbook(); s = wb.active; s.title = "Data"
    s.append(["Order ID", "SKU ID", "Qty", "Rev", "Ccy", "Date"])
    for r in rows:
        s.append(r)
    b = io.BytesIO(); wb.save(b)
    h, p = ws.save_file(b.getvalue(), name)
    m = Mapping("TIKTOK", "demo-tt", "TT-01", "v1", 1, dict(order_id="Order ID", platform_sku_id="SKU ID", quantity="Qty", approved_revenue="Rev", currency="Ccy", order_created_at="Date"),
                frozenset(["order_id", "platform_sku_id", "quantity", "approved_revenue", "currency", "order_created_at"]), {}, ("Order ID", "SKU ID", "Qty", "Rev", "Ccy", "Date"), {"locale": "en"})
    return h, p, name, m


def test_overlapping_files_dedupe_same_and_flag_conflicts(ws):
    n0 = len(res(ws)[0].results)
    h, p, nm, m = _sales_file(ws, [["TT-001-000", "TT-001", 1, 150000, "VND", "2026-11-01"]], "overlap_same.xlsx")      # same order as the Order Export
    import_batch(ws, file_hash=h, file_path=p, file_name=nm, platform="TIKTOK", shop="demo-tt", family="TT-01", role="SALES_LINES", sheet="Data", header_row=1, mapping=m, period=(date(2026, 11, 1), date(2026, 11, 1)))
    a, r = res(ws)
    assert a.health.get("duplicate_sale_rows_removed", 0) >= 1 and r["TT-001"].scoped_profit == D("3199000") and r["TT-001"].quantity == D(46)   # not double counted
    h, p, nm, m = _sales_file(ws, [["TT-001-001", "TT-001", 1, 99999, "VND", "2026-11-02"]], "overlap_conflict.xlsx")                           # same sale, different revenue
    import_batch(ws, file_hash=h, file_path=p, file_name=nm, platform="TIKTOK", shop="demo-tt", family="TT-01", role="SALES_LINES", sheet="Data", header_row=1, mapping=m, period=(date(2026, 11, 1), date(2026, 11, 1)))
    a, r = res(ws)
    assert a.health["conflicting_sale_keys"] >= 1 and r["TT-001"].status == ResultStatus.NEEDS_REVIEW and r["TT-001"].scoped_profit is None


def test_failed_import_keeps_last_good_state(ws):
    rev, n = ws.rev(), len(ws.list_batches())
    h, p, nm, m = _sales_file(ws, [["O1", "A", 1, 1, "VND", "2026-11-01"]], "bad.xlsx")
    bad = Mapping("TIKTOK", "demo-tt", "TT-01", "v1", 1, {"order_id": "Order ID"}, frozenset(["order_id"]), {}, m.source_headers, {})
    bid, r = import_batch(ws, file_hash=h, file_path=p, file_name=nm, platform="TIKTOK", shop="demo-tt", family="TT-01", role="SALES_LINES", sheet="Data", header_row=1, mapping=bad)
    assert bid is None and r.blocked and ws.rev() == rev and len(ws.list_batches()) == n


def test_manual_catalog_overrides_and_links(ws):
    from marginiq.store import MANUAL_ID
    ws.upsert_batch(dict(id=MANUAL_ID, shop="*", platform="*", role="COST_CATALOG", file_name="Nhập tay", file_hash="manual"),
                    [("cost", "TIKTOK|demo-tt|TT-004|2026-11-01", dict(internal_id="P4", platform="TIKTOK", shop="demo-tt", sku="TT-004", name=None, unit_cost="50000",
                                                                      currency="VND", effective_from="2026-11-01", weight=None, source="manual"))])
    _, r = res(ws)
    assert r["TT-004"].status == ResultStatus.CALCULABLE and r["TT-004"].cogs == D(50000) * 12


def test_unlinked_sku_is_never_auto_matched_by_name(ws):
    for b in ws.list_batches():
        if b["role"] == "COST_CATALOG":
            ws.delete_batch(b["id"])
    a, r = res(ws)
    assert r["TT-001"].status == ResultStatus.NEEDS_REVIEW and a.comparisons[0][2].status == CompareStatus.NOT_COMPARABLE


# ---------------- ingest unit tests ----------------
def _tbl(tmp_path, rows):
    wb = Workbook(); s = wb.active; s.title = "Data"
    for r in rows:
        s.append(r)
    p = tmp_path / "t.xlsx"; wb.save(p)
    return read_table(p, "Data", 1)


def _m(t, role_fields, **params):
    return Mapping("TIKTOK", "s", "TT-02", "v1", 1, role_fields, frozenset(role_fields), {}, tuple(t.headers), params)


def test_fee_unclassified_types_are_unknown_party_and_ignore_rows_dropped(tmp_path):
    t = _tbl(tmp_path, [["Type", "Amt", "Ccy", "Order"], ["Commission", -100, "VND", "O1"], ["Mystery", -50, "VND", "O1"], ["Total", -150, "VND", None]])
    m = _m(t, dict(fee_type="Type", fee_amount="Amt", currency="Ccy", order_id="Order"), locale="en", sign="cost_negative",
           fee_type_map={"Commission": dict(event_type="FEE", party="SELLER", component="commission"), "Total": dict(event_type="IGNORE", party="UNKNOWN", component="t")})
    r = process(t, "FEE_EVENTS", m, "TIKTOK", "s")
    ev = {b["raw"]: b for _, _, b in r.facts}
    assert len(r.facts) == 2 and ev["-100"]["amount"] == "100" and ev["-100"]["party"] == "SELLER"                   # sign normalized, IGNORE dropped
    assert ev["-50"]["party"] == "UNKNOWN" and any(i.rule_id == "FEE-CLASS" for i in r.issues)


def test_fee_blank_amount_stays_missing_not_zero(tmp_path):
    t = _tbl(tmp_path, [["Type", "Amt", "Ccy", "Order"], ["Commission", None, "VND", "O1"]])
    m = _m(t, dict(fee_type="Type", fee_amount="Amt", currency="Ccy", order_id="Order"), locale="en", fee_type_map={"Commission": dict(event_type="FEE", party="SELLER", component="c")})
    (_, _, b), = process(t, "FEE_EVENTS", m, "TIKTOK", "s").facts
    assert b["amount"] is None


def test_ambiguous_number_and_date_flagged_not_guessed(tmp_path):
    t = _tbl(tmp_path, [["O", "S", "Q", "R", "C", "D"], ["O1", "S1", "1", "1,234", "VND", "03/04/2026"]])
    m = _m(t, dict(order_id="O", platform_sku_id="S", quantity="Q", approved_revenue="R", currency="C", order_created_at="D"))
    r = process(t, "SALES_LINES", m, "TIKTOK", "s")
    (_, _, b), = r.facts
    assert b["approved_revenue"] is None and b["ordered_at"] is None and {i.rule_id for i in r.issues} == {"DQ-06"}


def test_returns_require_sku_or_line_and_catalog_rejects_negative_cost(tmp_path):
    t = _tbl(tmp_path, [["O", "Q"], ["O1", 1]])
    assert process(t, "RETURN_EVENTS", _m(t, dict(order_id="O", quantity="Q")), "TIKTOK", "s").blocked
    t = _tbl(tmp_path, [["I", "S", "C", "Cc", "E"], ["P1", "S1", -5, "VND", "2026-01-01"]])
    r = process(t, "COST_CATALOG", _m(t, dict(internal_product_id="I", platform_sku_id="S", unit_cost="C", currency="Cc", effective_date="E"), locale="en"), "TIKTOK", "s")
    assert r.blocked and any(i.rule_id == "DQ-08" for i in r.issues)
