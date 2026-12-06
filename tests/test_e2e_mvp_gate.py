"""MVP gate (F.12): import -> mapping -> validation -> cost/event attribution -> eligibility -> profit -> diagnostics -> overview.
Fixture is SYNTHETIC-TEST / REFERENCE-BASED, not a real Seller Center export."""
from datetime import date
from decimal import Decimal as D
from openpyxl import Workbook
from marginiq.attribution import AllocationPolicy
from marginiq.diagnostics import Thresholds, diagnose
from marginiq.importer import inspect_file, read_table
from marginiq.mapping import Mapping, suggest, validate_mapping
from marginiq.models import *
from marginiq.overview import overview
from marginiq.pipeline import build_sale_lines
from marginiq.profit import compute_profit
from marginiq.reliability import BatchRegistry
from tests.helpers import P, S, PERIOD, CFG, catalog, ev

HDR = ["Order ID", "SKU ID", "Package ID", "Qty", "Net Sales", "Ccy", "Order Date"]
ROWS = [["O1", "A", "PK1", 2, "200.000", "VND", "2026-11-02"],      # profitable
        ["O2", "B", "PK2", 1, "50.000", "VND", "2026-11-03"],       # loss
        ["O3", "C", "PK3", 1, "100.000", "VND", "2026-11-04"],      # missing unit cost -> incomplete
        ["O4", "A", "PK4", 1, "100.000", "VND", "2026-11-05"],      # shares package PK4 with D (unallocated shipping)
        ["O4", "D", "PK4", 1, "80.000", "VND", "2026-11-05"]]


def test_end_to_end(tmp_path):
    f = tmp_path / "synthetic_income.xlsx"
    wb = Workbook(); ws = wb.active; ws.title = "Detail"; ws.append(HDR); [ws.append(r) for r in ROWS]; wb.save(f)

    info = inspect_file(f)
    assert info.status == "PASS"
    batch, is_new = BatchRegistry().register(S, info.file_hash, "SYN-01")
    assert is_new

    table = read_table(f, "Detail", info.sheets[0].header_candidates[0])
    aliases = {"platform_sku_id": ["SKU ID"], "order_id": ["Order ID"], "quantity": ["Qty"], "approved_revenue": ["Net Sales"],
               "currency": ["Ccy"], "order_created_at": ["Order Date"], "package_id": ["Package ID"]}
    sug = suggest(table.headers, aliases)
    m = Mapping(P, S, "SYN-01", "v1", assignments=sug.assignments, confirmed=frozenset(sug.assignments), source_headers=tuple(table.headers))
    assert validate_mapping(m) == []

    lines, issues = build_sale_lines(table, m, locale="vi")
    assert not issues and len(lines) == 5 and lines[0].approved_revenue == D("200000")

    cat = catalog([("A", "PA", "40000"), ("B", "PB", "60000"), ("C", "PC", None), ("D", "PD", "30000")])
    events = [ev("F1", EventType.FEE, Grain.ORDER_LINE, "10000", order_id="O1", platform_sku_id="A"),
              ev("S1", EventType.SHIPPING, Grain.PACKAGE, "20000", component="carrier_shipping", order_id="O4", package_id="PK4")]
    res, attr = compute_profit(lines, events, cat, [], PERIOD, CFG)
    r = {x.key[2]: x for x in res}

    assert r["B"].status == ResultStatus.CALCULABLE and r["B"].scoped_profit < 0                     # loss
    assert r["C"].status == ResultStatus.INCOMPLETE                                                    # insufficient data
    assert r["D"].status == ResultStatus.INCOMPLETE and r["D"].unallocated_event_ids == ["S1"]         # unallocated shared cost
    assert r["A"].status == ResultStatus.INCOMPLETE                                                    # A spans O1 (ok) + O4 (unallocated)
    assert all(x.scoped_profit is None for x in (r["C"], r["D"], r["A"]))                              # no "complete" profit claimed

    out = diagnose(res, Thresholds(target_margin=D("0.2")), PERIOD)
    assert {f.sku_key[2] for f in out.findings if f.rule_id == "R01"} == {"B"}
    assert all(f.evidence for f in out.findings)

    ov = overview(res, attr)
    assert ov["status_counts"] == {"loss": 1, "incomplete": 3}
    assert ov["by_currency"]["VND"]["eligible_skus"] == 1 and ov["by_currency"]["VND"]["excluded_skus"] == 3

    # Same data once the shipping policy + chargeable weights are approved: everything becomes publishable.
    cat.chargeable_weight.update({"PA": D(100), "PD": D(100)})
    res2, _ = compute_profit(lines, events, cat, [AllocationPolicy("carrier_shipping", "chargeable_weight", True, "pol-1")], PERIOD, CFG)
    r2 = {x.key[2]: x for x in res2}
    assert r2["A"].status == ResultStatus.ALLOCATED and r2["D"].status == ResultStatus.ALLOCATED
    assert r2["D"].event_costs["carrier_shipping"] == D("10000")
