"""Application engine: persisted batches -> merged facts -> per platform/shop profit + diagnostics -> channel comparison + readiness.
All numbers come from marginiq.profit/diagnostics/comparison; this module only decides WHICH facts go in and records what was excluded."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal as D
from typing import Optional

from .attribution import AllocationPolicy, AttributionResult
from .catalog import CostCatalog, CostRecord
from .comparison import ChannelScope, CompareStatus, compare_channels
from .diagnostics import DiagnosticsOutput, Thresholds, diagnose, diagnose_comparison
from .orchestrator import UnifiedRecommendationPlan, orchestrate_all, orchestrate_sku_plan
from .models import EventType, Grain, Party, Period, ProfitConfig, Provenance, RawEvent, SkuProfit
from .profit import compute_profit
from .serialize import event_from, sale_from
from .store import MANUAL_ID, Workspace

_CACHE: dict = {}
DEFAULT_SCOPE = dict(
    revenue_def="OTHER",
    revenue_basis_approved=False,
    approval_note="",
    net_of_refund=False,
    fee_coverage_confirmed=False,
    return_cohort_mature=False,
    include_estimates=False,
    estimates=[],
    policies=[],
)
_TH = ("target_margin", "warning_margin", "fee_share_warning", "cost_share_warning", "channel_gap", "return_rate_threshold", "top_revenue_share")


def th_to_dict(t: Thresholds) -> dict:
    d = {k: (None if getattr(t, k, None) is None else str(getattr(t, k, None))) for k in _TH}
    d.update(
        version=t.version,
        low_obs_min_days=t.low_obs_min_days,
        low_obs_min_orders=t.low_obs_min_orders,
        benchmark_min_population=t.benchmark_min_population,
    )
    return d


def th_from_dict(d: Optional[dict]) -> Thresholds:
    if not d:
        return Thresholds()
    import dataclasses
    valid_fields = {f.name for f in dataclasses.fields(Thresholds)}
    kw = {k: (None if d.get(k) is None else D(d[k])) for k in _TH if k in d and k in valid_fields}
    if kw.get("top_revenue_share") is None:
        kw.pop("top_revenue_share", None)
    return Thresholds(
        version=d.get("version", "th-1"),
        low_obs_min_days=d.get("low_obs_min_days"),
        low_obs_min_orders=d.get("low_obs_min_orders"),
        benchmark_min_population=d.get("benchmark_min_population", 5),
        **kw,
    )


def scope_key(platform, shop) -> str:
    return f"scope|{platform}|{shop}"


@dataclass
class Analysis:
    results: list = field(default_factory=list)
    attr: AttributionResult = field(default_factory=AttributionResult)
    diag: DiagnosticsOutput = field(default_factory=DiagnosticsOutput)
    plans: dict = field(default_factory=dict)
    period: Optional[Period] = None
    th: Thresholds = field(default_factory=Thresholds)
    names: dict = field(default_factory=dict)
    label: str = ""
    comparisons: list = field(default_factory=list)      # (platform_a, platform_b, ComparisonResult)
    health: dict = field(default_factory=dict)
    readiness: list = field(default_factory=list)        # dicts: scope, label, ok, detail, page
    groups: list = field(default_factory=list)
    blockers: list = field(default_factory=list)
    catalog: Optional[CostCatalog] = None

    def get(self, key):
        return next((r for r in self.results if r.key == key), None)

    def name(self, key):
        return self.names.get(key) or self.names.get((key[0], "*", key[2])) or key[2]

    def findings(self, key):
        return [f for f in self.diag.findings if f.sku_key == key]

    def plan(self, key) -> Optional[UnifiedRecommendationPlan]:
        if key in self.plans:
            return self.plans[key]
        r = self.get(key)
        if r is None:
            return None
        p = orchestrate_sku_plan(r, self.findings(key), period=self.period, th=self.th)
        self.plans[key] = p
        return p


def suggest_period(ws: Workspace) -> Optional[tuple]:
    ds = [date.fromisoformat(b["ordered_at"]) for _, _, b in ws.facts("sale") if b.get("ordered_at")]
    return (min(ds), max(ds)) if ds else None


class Engine:
    def __init__(self, ws: Workspace):
        self.ws = ws

    def build(self) -> Analysis:
        key, rev = str(self.ws.home), self.ws.rev()
        hit = _CACHE.get(key)
        if hit and hit[0] == rev:
            return hit[1]
        a = self._build()
        _CACHE[key] = (rev, a)
        return a

    # ------------------------------------------------------------------
    def scope(self, platform, shop) -> dict:
        return {**DEFAULT_SCOPE, **self.ws.get_settings(scope_key(platform, shop), {})}

    def _covered(self, batches, platform, shop, per: Period) -> bool:
        iv = sorted(
            (date.fromisoformat(b["period_start"]), date.fromisoformat(b["period_end"]))
            for b in batches
            if b["role"] == "SALES_LINES" and b["platform"] == platform and b["shop"] == shop and b["active"] and b["complete"] and b["period_start"] and b["period_end"]
        )
        cur = per.start
        for s, e in iv:
            if s <= cur <= e:
                cur = max(cur, e + date.resolution)
        return cur > per.end

    def _build(self) -> Analysis:
        ws = self.ws
        g = ws.get_settings("global", {})
        th = th_from_dict(g.get("thresholds"))
        a = Analysis(th=th, label=g.get("label", ""))
        batches = [b for b in ws.list_batches() if b["active"]]
        sales_b = [b for b in batches if b["role"] == "SALES_LINES"]
        if not g.get("period_start") or not g.get("period_end"):
            a.blockers.append("Chưa chọn kỳ phân tích (Cài đặt → Kỳ phân tích).")
        if not sales_b:
            a.blockers.append("Chưa có nguồn dữ liệu bán hàng nào được nhập.")
        a.readiness = self._global_readiness(g, sales_b)
        if a.blockers:
            return a
        start, end = date.fromisoformat(g["period_start"]), date.fromisoformat(g["period_end"])
        basis = g.get("date_basis", "ORDER_DATE")
        h = defaultdict(int)

        # ---- package links from SHIP-06 (if uploaded) ----
        pkg_by_line = {}
        pkg_weight_by_sku = {}
        for _, _, b in ws.facts("pkg_link"):
            oid = b.get("order_id")
            pk = b.get("package_id")
            sku = b.get("platform_sku_id")
            lid = b.get("order_line_id")
            if oid and pk and sku:
                pkg_by_line[(b["platform"], b["shop_id"], oid, lid or sku)] = pk
                pkg_by_line.setdefault((b["platform"], b["shop_id"], oid, sku), pk)
                if b.get("weight") is not None:
                    pkg_weight_by_sku[(b["platform"], b["shop_id"], sku)] = D(b["weight"])

        # ---- sales: dedupe identical, flag conflicts ----
        sales, conflict_keys = {}, set()
        for bid, key, b in ws.facts("sale"):
            sig = (b["quantity"], b["approved_revenue"], b["currency"])
            if key in sales:
                if sales[key][1] == sig:
                    h["duplicate_sale_rows_removed"] += 1
                else:
                    conflict_keys.add(key)
                continue
            sales[key] = (b, sig, bid)
        per_pair = defaultdict(lambda: defaultdict(list))
        for key, (b, sig, bid) in sales.items():
            per_pair[(b["platform"], b["shop_id"], b["order_id"], b["platform_sku_id"])][bid].append(key)
        for pair, by_bid in per_pair.items():
            if len(by_bid) < 2:
                continue
            tot = {}
            for bid, ks in by_bid.items():
                q = [sales[k][0]["quantity"] for k in ks]
                r = [sales[k][0]["approved_revenue"] for k in ks]
                tot[bid] = (None if None in q else sum(D(x) for x in q), None if None in r else sum(D(x) for x in r))
            first = next(iter(by_bid))
            if len({v for v in tot.values()}) == 1:
                for bid, ks in by_bid.items():
                    if bid != first:
                        for k in ks:
                            sales.pop(k)
                            h["duplicate_sale_rows_removed"] += 1
            else:
                conflict_keys.update(k for ks in by_bid.values() for k in ks)
        sales = {k: (v[0], v[1]) for k, v in sales.items()}
        flags, lines, names = {}, [], {}
        all_seen_skus = set()
        for key, (b, _) in sales.items():
            sku_k = (b["platform"], b["shop_id"], b["platform_sku_id"])
            all_seen_skus.add(sku_k)
            if b.get("name"):
                names[sku_k] = b["name"]
            if key in conflict_keys:
                flags[sku_k] = "Có dòng trùng giữa các tệp/dòng nhưng giá trị khác nhau: cần đối chiếu nguồn."
                h["conflicting_sale_keys"] += 1
                continue
            if b.get("date_issue"):
                flags[sku_k] = f"Có dòng ngày không đọc được hoặc mơ hồ ({b['date_issue']}): cần xác nhận định dạng ngày."
                h["lines_with_date_issue"] += 1
                continue
            if b.get("cancel_ambiguous"):
                flags[sku_k] = b["cancel_ambiguous"]
                h["lines_with_cancel_ambiguity"] += 1
                continue
            ln = sale_from(b)
            if not ln.package_id:
                linked_pk = pkg_by_line.get((ln.platform, ln.shop_id, ln.order_id, ln.order_line_id or ln.platform_sku_id)) or pkg_by_line.get(
                    (ln.platform, ln.shop_id, ln.order_id, ln.platform_sku_id)
                )
                if linked_pk:
                    ln = replace(ln, package_id=linked_pk)
            if ln.ordered_at is not None and not (start <= ln.ordered_at <= end):
                h["lines_outside_period"] += 1
                continue
            if ln.ordered_at is None:
                h["lines_without_date"] += 1
            sc = self.scope(ln.platform, ln.shop_id)
            lines.append(replace(ln, revenue_net_of_refund=bool(sc["net_of_refund"])))
        order_set = {(l.platform, l.shop_id, l.order_id) for l in lines}

        # ---- events ----
        evs, seen = [], {}
        for _, key, b in ws.facts("event"):
            if key in seen:
                if seen[key] != (b.get("amount"), b.get("quantity")):
                    h["conflicting_event_ids"] += 1
                else:
                    h["duplicate_events_removed"] += 1
                continue
            seen[key] = (b.get("amount"), b.get("quantity"))
            if b.get("date_issue"):
                h["events_with_date_issue"] += 1
                continue
            e = event_from(b)
            if e.order_id and (e.platform, e.shop_id, e.order_id) not in order_set:
                h["events_without_sale_line_in_period"] += 1
                continue
            if not e.order_id and e.event_at is not None and not (start <= e.event_at <= end):
                h["events_outside_period"] += 1
                continue
            if not e.order_id and e.event_at is None:
                h["events_without_order_and_date"] += 1
                continue
            evs.append(e)

        # ---- DQ-03: detect revenue-generating orders missing any fee event ----
        fee_orders = {
            (e.platform, e.shop_id, e.order_id)
            for e in evs
            if e.order_id and e.event_type in ("FEE", "SHIPPING", "RETURN_SHIPPING", "ADJUSTMENT", "MARKETING")
        }
        rev_orders_by_sku = defaultdict(set)
        rev_orders_all = set()
        for l in lines:
            if l.approved_revenue is not None and l.approved_revenue > 0:
                ok = (l.platform, l.shop_id, l.order_id)
                rev_orders_all.add(ok)
                rev_orders_by_sku[l.sku_key].add(ok)
        missing_fee_orders = rev_orders_all - fee_orders
        h["orders_without_fee_events"] = len(missing_fee_orders)
        missing_fee_by_sku = {sk: len(oks - fee_orders) for sk, oks in rev_orders_by_sku.items() if (oks - fee_orders)}

        # ---- catalog ----
        cat, xw, cost_rows = CostCatalog(), defaultdict(lambda: defaultdict(set)), []
        for bid, _, b in ws.facts("cost"):
            k = (b["platform"], b["shop"], b["sku"])
            xw[k]["manual" if bid == MANUAL_ID else "import"].add(b["internal_id"])
            cost_rows.append((bid == MANUAL_ID, k, b))
            if b.get("name"):
                names.setdefault(k, b["name"])
        for k, cls in xw.items():
            for tier in ("manual", "import"):
                if len(cls.get(tier, ())) == 1:
                    cat.link(*k, next(iter(cls[tier])))
                    break
                if len(cls.get(tier, ())) > 1:
                    flags.setdefault(k, "SKU được gán cho nhiều mã nội bộ khác nhau trong danh mục: cần chọn một.")
                    h["catalog_conflicts"] += 1
                    break
        for is_manual, k, b in sorted(cost_rows, key=lambda x: not x[0]):
            if cat.crosswalk.get(k) == b["internal_id"]:
                cat.add_cost(
                    CostRecord(b["internal_id"], None if b["unit_cost"] is None else D(b["unit_cost"]), b.get("currency") or "?", date.fromisoformat(b["effective_from"]))
                )
                if b.get("weight") is not None:
                    cat.chargeable_weight[b["internal_id"]] = D(b["weight"])
        # Apply SHIP-06 chargeable weight fallback if catalog didn't specify one
        for (pl, sh, sku), w_val in pkg_weight_by_sku.items():
            iid = cat.crosswalk.get((pl, sh, sku)) or cat.crosswalk.get((pl, "*", sku))
            if iid and iid not in cat.chargeable_weight:
                cat.chargeable_weight[iid] = w_val

        # ---- per platform/shop ----
        grp = defaultdict(list)
        for l in lines:
            grp[(l.platform, l.shop_id)].append(l)
        for sk in sorted(all_seen_skus):
            if sk in flags and sk[:2] not in grp:
                grp[sk[:2]]
        by_plat = defaultdict(list)
        all_results, attr, diag = [], AttributionResult(), DiagnosticsOutput()
        covered_all = True
        for (plat, shop), ls in sorted(grp.items()):
            sc = self.scope(plat, shop)
            cov = self._covered(batches, plat, shop, Period(start, end))
            covered_all &= cov
            per = Period(start, end, basis, cov)
            cfg = ProfitConfig(bool(sc["revenue_basis_approved"]), bool(sc["fee_coverage_confirmed"]), "SCOPED_PROFIT_V1")
            pols = [
                AllocationPolicy(p["component"], p["driver"], bool(p.get("approved")), "pol-1")
                for p in sc["policies"]
                if p.get("driver") in ("chargeable_weight", "quantity", "revenue")
            ]
            ge = [e for e in evs if e.platform == plat and e.shop_id == shop]

            # LOCK-14: User-confirmed estimates (only included when Include Estimates is enabled & basis/period valid)
            if sc.get("include_estimates"):
                actual_sku_comps = {
                    (e.platform_sku_id, e.component)
                    for e in ge
                    if e.platform_sku_id and e.amount is not None and e.party == Party.SELLER
                }
                for idx, est in enumerate(sc.get("estimates") or []):
                    esku = (est.get("platform_sku_id") or "").strip()
                    ecomp = (est.get("component") or "").strip()
                    ebasis = (est.get("source_basis") or "").strip()
                    ecur = (est.get("currency") or "").strip().upper()
                    eamt_raw = str(est.get("amount") or "").strip()
                    if not (esku and ecomp and ebasis and ecur and eamt_raw):
                        continue
                    # LOCK-03 / IH-19: Never double-count estimate on top of existing actual fee for the same SKU+component
                    if (esku, ecomp) in actual_sku_comps:
                        continue
                    try:
                        eamt = D(eamt_raw)
                    except Exception:
                        continue
                    ge.append(
                        RawEvent(
                            event_id=f"est-{plat}-{shop}-{idx}",
                            event_type=EventType.FEE,
                            grain=Grain.SKU,
                            platform=plat,
                            shop_id=shop,
                            amount=eamt,
                            currency=ecur,
                            party=Party.SELLER,
                            component=ecomp,
                            platform_sku_id=esku,
                            event_at=start,
                            provenance=Provenance.ESTIMATED,
                            source_ref=f"USER_ESTIMATE:{ebasis}",
                        )
                    )

            shop_flags = {k: v for k, v in flags.items() if k[:2] == (plat, shop)}
            for (fp, fs, fsku), fmsg in flags.items():
                if fp == plat and fs == "*":
                    shop_flags.setdefault((plat, shop, fsku), fmsg)
            res, at = compute_profit(ls, ge, cat, pols, per, cfg, cat.tracked(plat, shop), shop_flags)
            adjusted_res = []
            for r in res:
                n_mf = missing_fee_by_sku.get(r.key, 0)
                if n_mf > 0:
                    note = f"{n_mf} đơn có doanh thu nhưng chưa có dòng phí nào được ghi nhận (DQ-03)."
                    adjusted_res.append(replace(r, limitations=tuple(r.limitations) + (note,)))
                else:
                    adjusted_res.append(r)
            dg = diagnose(adjusted_res, th, per, return_cohort_mature=bool(sc["return_cohort_mature"]))
            all_results += adjusted_res
            by_plat[plat] += adjusted_res
            for fld in ("items", "unallocated", "excluded", "returns", "duplicates"):
                getattr(attr, fld).extend(getattr(at, fld))
            diag.findings += dg.findings
            diag.not_evaluated += dg.not_evaluated
            shop_mf = sum(1 for (pl, sh, _) in missing_fee_orders if pl == plat and sh == shop)
            a.groups.append(
                dict(
                    platform=plat,
                    shop=shop,
                    covered=cov,
                    revenue_basis_approved=bool(sc["revenue_basis_approved"]),
                    fee_coverage_confirmed=bool(sc["fee_coverage_confirmed"]),
                    n_skus=len(adjusted_res),
                    n_unallocated=len(at.unallocated),
                    n_missing_fee_orders=shop_mf,
                )
            )

        # ---- channel comparison (CMP-01..04) ----
        plats = sorted(by_plat)
        for i in range(len(plats)):
            for j in range(i + 1, len(plats)):
                A, B = plats[i], plats[j]
                scs = []
                for p_ in (A, B):
                    p_shops = sorted(s for (pl, s) in grp if pl == p_)
                    p_scopes = [self.scope(p_, s) for s in p_shops]
                    p_cov = all(self._covered(batches, p_, s, Period(start, end)) for s in p_shops)
                    p_fee_ok = all(bool(sc["fee_coverage_confirmed"]) for sc in p_scopes)
                    rev_defs = {sc["revenue_def"] if sc["revenue_def"] != "OTHER" else f"OTHER:{p_}:{s}" for s, sc in zip(p_shops, p_scopes)}
                    net_flags = {bool(sc["net_of_refund"]) for sc in p_scopes}
                    cur = {r.currency for r in by_plat[p_] if r.currency}
                    rd_str = next(iter(rev_defs)) if len(rev_defs) == 1 else "MIXED_REV_DEF"
                    net_str = str(next(iter(net_flags))) if len(net_flags) == 1 else "MIXED_NET"
                    scs.append(
                        ChannelScope(
                            p_,
                            Period(start, end, basis, p_cov),
                            f"SCOPED_PROFIT_V1|rev={rd_str}|net_of_refund={net_str}",
                            next(iter(cur)) if len(cur) == 1 else "MIXED",
                            "CURRENT_COST",
                            p_fee_ok,
                        )
                    )
                cmp = compare_channels(scs[0], scs[1], by_plat[A], by_plat[B])
                a.comparisons.append((A, B, cmp))
                d6 = diagnose_comparison(th, Period(start, end, basis, covered_all), cmp)
                diag.findings += d6.findings
                diag.not_evaluated += d6.not_evaluated

        a.results, a.attr, a.diag = all_results, attr, diag
        a.period = Period(start, end, basis, covered_all)
        a.plans = orchestrate_all(all_results, diag.findings, period=a.period, th=th)
        a.catalog = cat
        a.period = Period(start, end, basis, covered_all)
        a.names = names
        for k, v in h.items():
            a.health[k] = v
        a.health["unmapped_skus"] = sorted(k for k in {r.key for r in all_results} if cat.resolve(k[0], k[1], k[2], end)[0] is None)
        a.health["missing_cost_skus"] = sorted(r.key for r in all_results if r.internal_product_id and "unit_cost" in " ".join(r.limitations))
        a.health["missing_fee_by_sku"] = missing_fee_by_sku
        a.readiness += self._group_readiness(a)
        return a

    # ------------------------------------------------------------------
    def _global_readiness(self, g, sales_b) -> list:
        return [
            dict(scope="Chung", label="Có nguồn dữ liệu bán hàng", ok=bool(sales_b), detail=f"{len(sales_b)} nguồn" if sales_b else "Thêm tệp ở trang Dữ liệu.", page="views/data.py"),
            dict(scope="Chung", label="Đã chọn kỳ phân tích", ok=bool(g.get("period_start") and g.get("period_end")), detail="Chọn ở Cài đặt.", page="views/settings.py"),
        ]

    def _group_readiness(self, a: Analysis) -> list:
        out = []
        for gr in a.groups:
            sc = f"{gr['platform']} · {gr['shop']}"
            unm = [k for k in a.health["unmapped_skus"] if k[:2] == (gr["platform"], gr["shop"])]
            mc = [k for k in a.health["missing_cost_skus"] if k[:2] == (gr["platform"], gr["shop"])]
            out += [
                dict(scope=sc, label="Dữ liệu phủ trọn kỳ (đã xác nhận khi nhập)", ok=gr["covered"], detail="Khai báo kỳ và tick 'tệp đầy đủ' khi nhập nguồn bán hàng.", page="views/data.py"),
                dict(scope=sc, label="Doanh thu đã được duyệt làm Approved Revenue", ok=gr["revenue_basis_approved"], detail="Quyết định của PO/Finance, ghi ở Cài đặt.", page="views/settings.py"),
                dict(scope=sc, label="Phí seller chịu đã đủ cho phạm vi này", ok=gr["fee_coverage_confirmed"], detail="Nhập báo cáo phí rồi xác nhận ở Cài đặt.", page="views/settings.py"),
                dict(scope=sc, label="Mọi SKU đã có mã nội bộ", ok=not unm, detail=f"{len(unm)} SKU chưa liên kết." if unm else "", page="views/cost.py"),
                dict(scope=sc, label="Mọi SKU liên kết đã có giá vốn", ok=not mc, detail=f"{len(mc)} SKU thiếu giá vốn." if mc else "", page="views/cost.py"),
                dict(scope=sc, label="Khoản chi phí cấp đơn/kiện đã quy thuộc được", ok=gr["n_unallocated"] == 0, detail=f"{gr['n_unallocated']} khoản chưa quy thuộc: cần dữ liệu liên kết hoặc driver phân bổ được duyệt." if gr["n_unallocated"] else "", page="views/settings.py"),
            ]
        return out