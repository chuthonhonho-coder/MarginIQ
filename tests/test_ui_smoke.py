"""Headless UI smoke tests (Streamlit AppTest) on a demo workspace built through the real import path."""
import json
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

from marginiq import demo
from marginiq.engine import _CACHE
from marginiq.store import Workspace

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["views/home.py", "views/data.py", "views/cost.py", "views/settings.py", "views/overview.py", "views/portfolio.py", "views/detail.py", "views/compare.py", "views/review.py"]


@pytest.fixture()
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("MARGINIQ_HOME", str(tmp_path))
    ws = Workspace(tmp_path / "demo"); demo.load_demo(ws); _CACHE.clear()
    return ws


def _at(page=None):
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["ws_name"] = "demo"
    if page:
        at.switch_page(page)
    return at.run()


def test_empty_workspace_pages_do_not_crash(tmp_path, monkeypatch):
    monkeypatch.setenv("MARGINIQ_HOME", str(tmp_path)); _CACHE.clear()
    for p in PAGES:
        at = _at(p)
        assert not at.exception, (p, at.exception)


def test_all_pages_render_with_demo(home):
    for p in PAGES:
        at = _at(p)
        assert not at.exception, (p, at.exception)


def test_detail_incomplete_sku_shows_partial_not_profit(home):
    from marginiq.engine import Engine
    from marginiq.models import ResultStatus
    a = Engine(home).build()
    inc = next(r for r in a.results if r.status == ResultStatus.INCOMPLETE)
    at = AppTest.from_file(APP, default_timeout=60); at.session_state["ws_name"] = "demo"; at.session_state["sku"] = "|".join(inc.key); at.switch_page("views/detail.py").run()
    assert not at.exception
    md = " ".join(m.value for m in at.markdown)
    assert "Đóng góp một phần" in md and "Chưa đầy đủ" in md


def test_threshold_change_persists_and_keeps_profit(home):
    from marginiq.engine import Engine
    before = [r.scoped_profit for r in Engine(home).build().results]
    at = _at("views/review.py")
    at.number_input[0].set_value(90.0)
    [b for b in at.button if b.proto.form_id][0].click(); at.run()
    assert not at.exception
    a = Engine(home).build()
    assert a.th.version == "th-2" and a.th.target_margin is not None and [r.scoped_profit for r in a.results] == before


def test_wizard_remap_resave_is_idempotent(home):
    b = next(x for x in home.list_batches() if x["role"] == "SALES_LINES" and x["platform"] == "TIKTOK")
    n_batches, n_facts = len(home.list_batches()), len(home.facts("sale"))
    wz = dict(step=2, path=str(home.file_path(b["file_hash"], b["file_name"])), hash=b["file_hash"], name=b["file_name"], platform=b["platform"], shop=b["shop"], family=b["family"],
              role=b["role"], sheet=b["sheet"], header=b["header_row"], prefill=json.loads(b["mapping_json"]), p_start=__import__("datetime").date(2026, 11, 1),
              p_end=__import__("datetime").date(2026, 11, 30), complete=True, confirm=True)
    at = AppTest.from_file(APP, default_timeout=60); at.session_state["ws_name"] = "demo"; at.session_state["wz"] = wz; at.switch_page("views/data.py").run()
    assert not at.exception and not at.error
    at.button(key="n2").click().run()                                    # step 3: validate
    assert not at.exception
    [x for x in at.button if x.label == "Lưu nguồn dữ liệu"][0].click().run()
    assert not at.exception and len(home.list_batches()) == n_batches and len(home.facts("sale")) == n_facts
