"""Overview aggregation: mutually exclusive status counts; Weighted Margin = sum(profit)/sum(revenue) per currency."""
from __future__ import annotations
from collections import defaultdict
from decimal import Decimal

from .models import ResultStatus

Z = Decimal(0)


def overview(results: list, attribution=None) -> dict:
    counts = defaultdict(int)
    by_cur = defaultdict(lambda: {"profit": Z, "revenue": Z, "skus": 0})
    for r in results:
        if r.eligible and r.margin is not None:
            counts["profitable" if r.scoped_profit >= 0 else "loss"] += 1
            c = by_cur[r.currency]
            c["profit"] += r.scoped_profit
            c["revenue"] += r.revenue
            c["skus"] += 1
        elif r.status == ResultStatus.NOT_DEFINED:
            counts["not_defined"] += 1
        elif r.status == ResultStatus.INCOMPLETE:
            counts["incomplete"] += 1
        elif r.status == ResultStatus.NO_SALES:
            counts["no_sales"] += 1
        else:
            counts["needs_review_or_blocked"] += 1
    known_rev = defaultdict(lambda: Z)
    for r in results:
        if r.revenue is not None and r.currency:
            known_rev[r.currency] += r.revenue
    weighted = {}
    for cur, c in by_cur.items():                      # never mix currencies (IH-40)
        weighted[cur] = {
            "weighted_margin": (c["profit"] / c["revenue"]) if c["revenue"] > 0 else None,
            "scoped_profit": c["profit"], "revenue_in_denominator": c["revenue"],
            "eligible_skus": c["skus"], "excluded_skus": len(results) - c["skus"],
            "revenue_coverage": (c["revenue"] / known_rev[cur]) if known_rev[cur] > 0 else None,
        }
    shared = [(u.event.event_id, u.reason, str(u.event.amount)) for u in (attribution.shared_unallocated if attribution else [])]
    return {"status_counts": dict(counts), "by_currency": weighted, "shared_unallocated_costs": shared}
