"""SYNTHETIC-TEST / REFERENCE-BASED fixtures. NOT real Seller Center exports."""
from datetime import date
from decimal import Decimal as D
from marginiq.catalog import CostCatalog, CostRecord
from marginiq.models import *

P, S = "TIKTOK", "shop1"
PERIOD = Period(date(2026, 11, 1), date(2026, 11, 30), "ORDER_DATE", coverage_confirmed=True)
CFG = ProfitConfig(revenue_basis_approved=True, fee_coverage_confirmed=True)


def line(sku, order="O1", qty="1", rev="100000", lid=None, pkg=None, cur="VND", net=False, day=1):
    return SaleLine(P, S, order, sku, lid, pkg, None if qty is None else D(qty), None if rev is None else D(rev),
                    cur, net, date(2026, 11, day), "synthetic")


def ev(eid, etype, grain, amount, party=Party.SELLER, component="commission", **kw):
    return EconomicEvent(eid, etype, grain, P, S, None if amount is None else D(amount), "VND", party, component, **kw)


def catalog(costs=None, weights=None):
    c = CostCatalog()
    for sku, iid, uc in (costs or [("A", "PA", "40000"), ("B", "PB", "60000")]):
        c.link(P, S, sku, iid)
        if uc is not None:
            c.add_cost(CostRecord(iid, D(uc), "VND", date(2026, 1, 1)))
    c.chargeable_weight.update({k: D(v) for k, v in (weights or {}).items()})
    return c
