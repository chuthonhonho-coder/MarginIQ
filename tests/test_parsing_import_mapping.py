import pytest
from datetime import date
from decimal import Decimal as D
from openpyxl import Workbook
from marginiq.parsing import parse_decimal, parse_date, parse_id
from marginiq.importer import inspect_file, read_table
from marginiq.mapping import Mapping, suggest, validate_mapping, revise, reuse
from marginiq.messages import mask_preview
from marginiq.reliability import BatchRegistry, DatasetStore, assert_shop_access, AccessDenied


def test_decimal_missing_is_not_zero_and_ambiguity_blocked():
    assert parse_decimal("").value is None and parse_decimal(None).value is None
    assert parse_decimal("1,234").issue == "ambiguous_separator"          # DQ-06 / DATA-06
    assert parse_decimal("1.234,5").value == D("1234.5")
    assert parse_decimal("1.234", "vi").value == D("1234")
    assert parse_decimal("1,234", "en").value == D("1234")
    assert parse_decimal("-50.000", "vi").value == D("-50000")              # source sign kept
    assert parse_decimal("abc").issue == "not_a_number"


def test_ids_and_dates_never_guessed():
    assert parse_id("00123").value == "00123"
    assert parse_id(1.0).issue == "numeric_id_precision_risk"              # DQ-01
    assert parse_date("03/04/2026").issue == "ambiguous_dd_mm"
    assert parse_date("25/04/2026").value == date(2026, 4, 25)
    assert parse_date("03/04/2026", "%d/%m/%Y").value == date(2026, 4, 3)
    assert parse_date(1_700_000_000).issue == "unix_unit_undeclared"
    assert parse_date(1_700_000_000, unix_unit="seconds").value == date(2023, 11, 14)


def _xlsx(path, rows, formula=False):
    wb = Workbook(); ws = wb.active; ws.title = "Detail"
    for r in rows:
        ws.append(r)
    if formula:
        ws["A5"] = "=1+1"
    wb.save(path)


HDR = ["Order ID", "SKU ID", "Qty", "Net Sales", "Ccy"]


def test_inspect_xlsx_and_header_candidate(tmp_path):                       # IH-01
    p = tmp_path / "f.xlsx"; _xlsx(p, [HDR, ["O1", "A", 1, 100000, "VND"]])
    info = inspect_file(p)
    assert info.status == "PASS" and info.sheets[0].header_candidates == [1]
    t = read_table(p, "Detail", 1)
    assert t.headers == HDR and t.rows[0]["__row__"] == 2


def test_signature_mismatch_blocked(tmp_path):                              # FILE-01 / IH-38 (malformed)
    p = tmp_path / "fake.xlsx"; p.write_text("hello,world")
    info = inspect_file(p)
    assert info.status == "BLOCKED" and "tham chiếu" in info.message.render().lower()


def test_formula_cells_warn_not_executed(tmp_path):                         # IH-38
    p = tmp_path / "f.xlsx"; _xlsx(p, [HDR, ["O1", "A", 1, 100000, "VND"]] + [["x"]] * 2, formula=True)
    assert any("công thức" in w for w in inspect_file(p).warnings)


def test_idempotent_upload():                                               # IH-37
    reg = BatchRegistry()
    b1, new1 = reg.register("s1", "hash", "tt-02"); b2, new2 = reg.register("s1", "hash", "tt-02")
    assert (b1 == b2) and new1 and not new2


def test_last_good_state_and_access():                                      # IH-21 / IH-39
    st = DatasetStore(); st.commit(lambda: {"v": 1})
    ok, msg = st.commit(lambda: 1 / 0)
    assert not ok and st.active == {"v": 1} and "ZeroDivision" not in msg.render()
    with pytest.raises(AccessDenied):
        assert_shop_access({"shopA"}, "shopB")


def test_pii_masked_in_preview():                                           # DQ-05
    rows = [{"Order ID": "O1", "Số điện thoại": "0900000000"}]
    assert mask_preview(["Order ID", "Số điện thoại"], rows)[0]["Số điện thoại"] == "***"


ALIASES = {"platform_sku_id": ["SKU ID"], "order_id": ["Order ID"], "quantity": ["Qty"],
           "approved_revenue": ["Net Sales"], "currency": ["Ccy"]}


def test_mapping_suggest_exact_only_and_confirmation():                     # IH-02
    s = suggest(HDR + ["Net Sales (new)"], ALIASES)
    assert s.assignments["approved_revenue"] == "Net Sales" and "Net Sales (new)" in s.unmapped
    m = Mapping("TIKTOK", "s1", "TT-02", "p1", assignments=s.assignments, source_headers=tuple(HDR))
    assert any(i[1] == "NEEDS_REVIEW" and i[0] == "MAP-CON-02" for i in validate_mapping(m))   # needs user confirm
    m2 = Mapping("TIKTOK", "s1", "TT-02", "p1", assignments=s.assignments, source_headers=tuple(HDR), confirmed=frozenset(s.assignments))
    assert validate_mapping(m2) == []


def test_settlement_cannot_be_revenue_and_revision_versions():              # VAL-MAP-03 / IH-03
    hdr = ["Order ID", "SKU ID", "Qty", "Settlement Amount", "Ccy"]
    a = dict(ALIASES["platform_sku_id"] and {"platform_sku_id": "SKU ID", "order_id": "Order ID", "quantity": "Qty", "approved_revenue": "Settlement Amount", "currency": "Ccy"})
    m = Mapping("TIKTOK", "s1", "TT-02", "p1", assignments=a, source_headers=tuple(hdr), confirmed=frozenset(a))
    assert any(i[0] == "VAL-MAP-03" and i[1] == "BLOCKED" for i in validate_mapping(m))
    m2, stages = revise(m, {"approved_revenue": "Qty"})
    assert m2.version == 2 and "calculation" in stages and "diagnostics" in stages


def test_mapping_reuse_requires_compatible_headers():
    m = Mapping("TIKTOK", "s1", "TT-02", "p1", assignments={"quantity": "Qty"}, source_headers=("Qty", "A", "B"))
    assert reuse(m, ["Qty", "A", "B"])[1] == "PASS"
    assert reuse(m, ["Quantity", "A", "B"])[1] == "NEEDS_REVIEW"
