"""Calculation settings: analysis period, per platform/shop revenue basis approval, fee coverage, allocation drivers & user estimates (LOCK-14)."""
from datetime import date
import pandas as pd
import streamlit as st

from marginiq.engine import DEFAULT_SCOPE, scope_key, suggest_period
from marginiq.roles import DRIVERS, REVENUE_DEFS
from ui import components as c
from ui.state import workspace

ws = workspace()
c.header("Cài đặt", "Thiết lập tính toán", "Các quyết định này quyết định kết quả nào được công bố. Chúng được lưu theo từng nền tảng và shop, nên không phải khai báo lại mỗi lần tải tệp.")
g = ws.get_settings("global", {})
c.h2("Kỳ phân tích", 1)
sug = suggest_period(ws)
d1, d2, d3 = st.columns(3)
ps = d1.date_input("Từ ngày", date.fromisoformat(g["period_start"]) if g.get("period_start") else (sug[0] if sug else date(2026, 11, 1)))
pe = d2.date_input("Đến ngày", date.fromisoformat(g["period_end"]) if g.get("period_end") else (sug[1] if sug else date(2026, 11, 30)))
basis = d3.selectbox("Cơ sở ngày", ["ORDER_DATE", "SETTLEMENT_DATE", "PAYMENT_COMPLETED_DATE"], index=["ORDER_DATE", "SETTLEMENT_DATE", "PAYMENT_COMPLETED_DATE"].index(g.get("date_basis", "ORDER_DATE")))
if sug and not g.get("period_start"):
    st.caption(f"Gợi ý từ dữ liệu: {sug[0]} → {sug[1]} (chỉ là gợi ý, độ phủ kỳ vẫn do bạn xác nhận khi nhập tệp).")
if st.button("Lưu kỳ phân tích", type="primary"):
    if ps > pe:
        st.error("Ngày bắt đầu phải trước ngày kết thúc.")
    else:
        ws.set_settings("global", {**g, "period_start": ps.isoformat(), "period_end": pe.isoformat(), "date_basis": basis})
        st.rerun()

scopes = sorted({(b["platform"], b["shop"]) for b in ws.list_batches() if b["role"] in ("SALES_LINES", "FEE_EVENTS", "RETURN_EVENTS", "SHIPPING_EVENTS") and b["active"]})
c.h2("Quy tắc theo nền tảng và shop", 2)
if not scopes:
    c.note("Chưa có nguồn dữ liệu nào. Thêm tệp ở trang Dữ liệu trước.")
events = ws.facts("event")
for plat, shop in scopes:
    sc = {**DEFAULT_SCOPE, **ws.get_settings(scope_key(plat, shop), {})}
    with st.expander(f"{plat} · {shop}", expanded=True):
        defs = list(REVENUE_DEFS)
        rd = st.selectbox("Cột doanh thu đang dùng nghĩa là gì?", defs, index=defs.index(sc["revenue_def"]), format_func=lambda k: REVENUE_DEFS[k], key=f"rd{plat}{shop}")
        ap = st.checkbox(
            "Tôi (hoặc Finance/PO) xác nhận đây là Approved Revenue",
            sc["revenue_basis_approved"],
            key=f"ap{plat}{shop}",
            help="Settlement, payout, tổng người mua trả hay GMV không tự động là doanh thu.",
        )
        note_ = st.text_input("Ghi chú căn cứ phê duyệt", sc["approval_note"], key=f"nt{plat}{shop}")
        nr = st.checkbox("Doanh thu đã trừ hoàn tiền (net-of-refund)", sc["net_of_refund"], key=f"nr{plat}{shop}", help="Nếu bật, hoàn tiền không bị trừ lần hai.")
        fc = st.checkbox("Dữ liệu phí seller chịu đã đủ cho phạm vi này", sc["fee_coverage_confirmed"], key=f"fc{plat}{shop}", help="Nếu chưa, kết quả là 'chưa đầy đủ' thay vì coi phí bằng 0.")
        rm = st.checkbox("Chu kỳ trả hàng đã đủ chín để đánh giá tỷ lệ hoàn", sc["return_cohort_mature"], key=f"rm{plat}{shop}")

        comps = sorted({e["component"] for _, _, e in events if e["platform"] == plat and e["shop_id"] == shop and e["grain"] in ("ORDER", "PACKAGE")} | {p["component"] for p in sc["policies"]})
        pol = None
        if comps:
            st.markdown("**Phân bổ chi phí cấp đơn/kiện xuống SKU** (LOCK-04: không có driver được duyệt thì khoản đó giữ ở trạng thái chưa quy thuộc)")
            cur = {p["component"]: p for p in sc["policies"]}
            df = pd.DataFrame([{"Thành phần": k, "Driver": DRIVERS.get(cur.get(k, {}).get("driver"), "— không phân bổ —"), "Đã duyệt": bool(cur.get(k, {}).get("approved", False))} for k in comps])
            pol = st.data_editor(
                df,
                hide_index=True,
                use_container_width=True,
                disabled=["Thành phần"],
                key=f"pl{plat}{shop}",
                column_config={"Driver": st.column_config.SelectboxColumn(options=["— không phân bổ —"] + list(DRIVERS.values()))},
            )

        st.markdown("**Khoản phí ước tính do người dùng nhập (LOCK-14 — USER_CONFIRMED_ESTIMATE)**")
        inc_est = st.checkbox(
            "Bao gồm khoản ước tính (Include Estimates) vào Scoped Profit",
            bool(sc.get("include_estimates", False)),
            key=f"ie{plat}{shop}",
            help="Chỉ áp dụng cho SKU/khoản mục chưa có phí thực tế; không bao giờ cộng đè lên phí thực tế đã có.",
        )
        est_rows = sc.get("estimates") or []
        est_df = pd.DataFrame(
            est_rows if est_rows else [{"platform_sku_id": "", "component": "", "amount": "", "currency": "VND", "source_basis": ""}],
            columns=["platform_sku_id", "component", "amount", "currency", "source_basis"],
        )
        ed_est = st.data_editor(
            est_df,
            num_rows="dynamic",
            hide_index=True,
            use_container_width=True,
            key=f"est{plat}{shop}",
            column_config={
                "platform_sku_id": st.column_config.TextColumn("SKU ID"),
                "component": st.column_config.TextColumn("Khoản phí"),
                "amount": st.column_config.TextColumn("Số tiền ước tính"),
                "currency": st.column_config.TextColumn("Tiền tệ"),
                "source_basis": st.column_config.TextColumn("Nguồn / Căn cứ (bắt buộc)"),
            },
        )

        if st.button("Lưu quy tắc", key=f"sv{plat}{shop}"):
            inv = {v: k for k, v in DRIVERS.items()}
            policies = [dict(component=r["Thành phần"], driver=inv[r["Driver"]], approved=bool(r["Đã duyệt"])) for _, r in pol.iterrows() if r["Driver"] in inv] if pol is not None else sc["policies"]
            clean_est = []
            for _, r in ed_est.iterrows():
                sku_v = str(r.get("platform_sku_id") or "").strip()
                comp_v = str(r.get("component") or "").strip()
                amt_v = str(r.get("amount") or "").strip()
                cur_v = str(r.get("currency") or "").strip().upper()
                bas_v = str(r.get("source_basis") or "").strip()
                if sku_v and comp_v and amt_v and cur_v and bas_v:
                    clean_est.append(dict(platform_sku_id=sku_v, component=comp_v, amount=amt_v, currency=cur_v, source_basis=bas_v))
            ws.set_settings(
                scope_key(plat, shop),
                dict(
                    revenue_def=rd,
                    revenue_basis_approved=ap,
                    approval_note=note_,
                    net_of_refund=nr,
                    fee_coverage_confirmed=fc,
                    return_cohort_mature=rm,
                    include_estimates=inc_est,
                    estimates=clean_est,
                    policies=policies,
                ),
            )
            st.toast("Đã lưu")
            st.rerun()