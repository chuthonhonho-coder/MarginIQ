import html
import re
from datetime import date
import pandas as pd
import streamlit as st

from marginiq.importer import inspect_file, read_table, top_rows
from marginiq.ingest import distinct_values, is_summary_fee_label, preflight_column_check, process, satisfied, slug
from marginiq.mapping import Mapping, from_json, reuse, suggest, validate_mapping
from marginiq.roles import (
    EVENT_TYPES,
    FAMILIES,
    FAMILY_DEFAULT_ROLE,
    PARTIES,
    labels,
    spec,
)
from marginiq.service import import_batch
from ui.state import workspace

ws = workspace()

st.markdown(
    '''
    <div style="border-bottom:1px solid #eaedf1; padding-bottom:1rem; margin-bottom:1.25rem;">
        <div class="miq-eyebrow" style="color:#2E8B57;">DATA INTAKE & MAPPING</div>
        <h1 style="font-size:28px; font-weight:700; color:#263238; margin:0.25rem 0;">Nạp & Ánh Xạ Báo Cáo Đa Kênh</h1>
        <div style="font-size:13.5px; color:#64748b;">Chọn nền tảng, tải nhiều tệp cùng lúc, đối soát kiểu dữ liệu từng dòng và xác nhận lưu nguồn.</div>
    </div>
    ''',
    unsafe_allow_html=True,
)

STEPS = ["Chọn kênh & Tải tệp", "Kiểm tra bảng", "Xác nhận cột", "Đối soát & Lưu nguồn"]
bs = ws.list_batches()

if bs:
    with st.expander(f"Danh sách {len(bs)} nguồn dữ liệu đã nạp trong phiên", expanded=False):
        st.dataframe(
            pd.DataFrame(
                [
                    {
                        "Trạng thái": "Đang dùng" if b["active"] else "Tạm tắt",
                        "Nền tảng": b["platform"],
                        "Shop": b["shop"],
                        "Loại báo cáo": FAMILIES.get(b["family"], b["family"]),
                        "Tệp nguồn": b["file_name"],
                        "Sheet": b["sheet"],
                        "Kỳ báo cáo": f"{b['period_start']} → {b['period_end']}" if b["period_start"] else "—",
                        "Số dòng hợp lệ": b["n_facts"],
                    }
                    for b in bs
                ]
            ),
            hide_index=True,
            use_container_width=True,
        )
        c_sel, c_act1, c_act2 = st.columns([3.5, 1, 1])
        with c_sel:
            sel = st.selectbox(
                "Chọn nguồn muốn quản lý:",
                [b["id"] for b in bs],
                format_func=lambda i: next(f"{b['platform']} · {b['file_name']} [{b['sheet']}]" for b in bs if b["id"] == i),
                label_visibility="collapsed",
            )
        b = next(x for x in bs if x["id"] == sel)
        with c_act1:
            if st.button("Tạm tắt" if b["active"] else "Bật lại", use_container_width=True):
                ws.set_active(sel, not b["active"])
                st.rerun()
        with c_act2:
            if st.button("Xóa nguồn này", use_container_width=True):
                ws.delete_batch(sel)
                st.rerun()

staged_files = st.session_state.setdefault("staged_files", {})
wz = st.session_state.setdefault("wz", {"step": 0})


def go(n):
    wz["step"] = n
    st.rerun()


s = wz["step"]

step_items_html = []
for idx_st, label_st in enumerate(STEPS):
    if idx_st < s:
        bg, bd, num_bg, num_fg, txt_col = "#ecf8f1", "#a7f3d0", "#2E8B57", "#ffffff", "#065f46"
        num_txt = "✓"
    elif idx_st == s:
        bg, bd, num_bg, num_fg, txt_col = "#ffffff", "#2E8B57", "#2E8B57", "#ffffff", "#263238"
        num_txt = str(idx_st + 1)
    else:
        bg, bd, num_bg, num_fg, txt_col = "#f8fafc", "#e2e8f0", "#e2e8f0", "#64748b", "#64748b"
        num_txt = str(idx_st + 1)

    step_items_html.append(
        f'<div style="flex:1; display:flex; align-items:center; gap:10px; background:{bg}; border:1.5px solid {bd}; '
        f'border-radius:12px; padding:10px 14px; transition:all 0.2s ease;">'
        f'<span style="width:24px; height:24px; border-radius:999px; background:{num_bg}; color:{num_fg}; '
        f'font-size:12px; font-weight:700; display:inline-flex; align-items:center; justify-content:center; flex-shrink:0;">{num_txt}</span>'
        f'<span style="font-size:13.5px; font-weight:600; color:{txt_col};">{label_st}</span>'
        f'</div>'
    )

st.markdown(
    f'<div style="display:flex; gap:12px; margin:0.5rem 0 1.25rem 0; flex-wrap:wrap;">{"".join(step_items_html)}</div>',
    unsafe_allow_html=True,
)

if s == 0:
    plat_choice = wz.get("platform", "SHOPEE")
    p1, p2, _ = st.columns([1.15, 1.15, 2.7])
    with p1:
        if st.button(
            "Shopee Vietnam",
            type="primary" if plat_choice == "SHOPEE" else "secondary",
            use_container_width=True,
            key="btn_plat_shopee",
        ):
            wz["platform"] = "SHOPEE"
            st.rerun()
    with p2:
        if st.button(
            "TikTok Shop",
            type="primary" if plat_choice == "TIKTOK" else "secondary",
            use_container_width=True,
            key="btn_plat_tiktok",
        ):
            wz["platform"] = "TIKTOK"
            st.rerun()

    col_up, col_cfg = st.columns([1.25, 1], gap="large")
    with col_up:
        st.markdown('<div class="miq-card">', unsafe_allow_html=True)
        st.markdown(f"#### 1. Tải báo cáo cho {'Shopee Vietnam' if plat_choice == 'SHOPEE' else 'TikTok Shop'}")
        st.caption("Hỗ trợ định dạng Excel (.xlsx) hoặc CSV. Có thể tải nhiều tệp cùng lúc.")
        ups = st.file_uploader(
            "Kéo thả một hoặc nhiều tệp Excel/CSV vào đây",
            type=["xlsx", "csv"],
            accept_multiple_files=True,
            key=f"up_{plat_choice}",
        )
        if ups:
            for u in ups:
                fh, fp = ws.save_file(u.getvalue(), u.name)
                staged_files[fh] = {"hash": fh, "name": u.name, "path": str(fp), "platform": plat_choice}
        for b_item in bs:
            if b_item["file_hash"] != "manual":
                staged_files.setdefault(
                    b_item["file_hash"],
                    {
                        "hash": b_item["file_hash"],
                        "name": b_item["file_name"],
                        "path": str(ws.file_path(b_item["file_hash"], b_item["file_name"])),
                        "platform": b_item["platform"],
                    },
                )

        chosen_h = ""
        if staged_files:
            chosen_h = st.selectbox(
                f"Chọn tệp cần cấu hình ({len(staged_files)} tệp sẵn sàng):",
                list(staged_files),
                format_func=lambda h: staged_files[h]["name"],
            )
        else:
            st.info("Chưa có tệp nào được tải lên. Hãy kéo thả tệp báo cáo bán hàng, phí sàn hoặc danh mục giá vốn ở khung trên.")
        st.markdown("</div>", unsafe_allow_html=True)

    with col_cfg:
        st.markdown('<div class="miq-card">', unsafe_allow_html=True)
        st.markdown("#### 2. Mục đích & Phạm vi tệp")
        st.caption("Xác định loại dữ liệu và khoảng thời gian áp dụng để hệ thống đối soát chính xác.")
        fam_opts = ["SALES-01", "FIN-02", "COST-03", "RET-04", "PROMO-05", "SHIP-06"]
        fam = st.selectbox(
            "Nhóm dữ liệu của tệp này:",
            fam_opts,
            format_func=lambda k: FAMILIES.get(k, k),
            index=fam_opts.index(wz.get("family", "SALES-01")) if wz.get("family") in fam_opts else 0,
        )
        role = FAMILY_DEFAULT_ROLE[fam]
        shop = st.text_input(
            "Mã gian hàng (Shop ID):",
            wz.get("shop", "*" if role == "COST_CATALOG" else ("demo-sp" if plat_choice == "SHOPEE" else "demo-tt")),
        )
        if role == "SALES_LINES":
            d1, d2 = st.columns(2)
            ps = d1.date_input("Từ ngày:", wz.get("p_start") or date(2026, 11, 1))
            pe = d2.date_input("Đến ngày:", wz.get("p_end") or date(2026, 11, 30))
            cm = st.checkbox("Xác nhận tệp này phủ đầy đủ khoảng ngày trên", wz.get("complete", True))
        else:
            ps = pe = None
            cm = False

        can_step0 = bool(chosen_h and shop.strip())
        if st.button("Tiếp tục kiểm tra cấu trúc tệp →", type="primary", use_container_width=True, disabled=not can_step0):
            item = staged_files[chosen_h]
            wz.update(
                step=1,
                fee_bulk=False,
                path=item["path"],
                hash=item["hash"],
                name=item["name"],
                platform=plat_choice,
                family=fam,
                role=role,
                shop=shop.strip(),
                date_basis="ORDER_DATE",
                p_start=ps,
                p_end=pe,
                complete=cm,
                sheet=None,
                header=None,
                prefill=None,
                encoding=None,
                delimiter=None,
            )
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

elif s == 1:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown(f"#### Kiểm tra cấu trúc tệp: `{wz.get('name', '')}`")
    info = inspect_file(wz["path"])
    if info.status == "BLOCKED":
        st.error("Không thể đọc tệp này. Vui lòng kiểm tra lại định dạng tệp Excel/CSV.")
        if st.button("← Quay lại"):
            go(0)
    else:
        c_sh, c_hr = st.columns([2, 1])
        names = [x.name for x in info.sheets]
        with c_sh:
            sh = st.selectbox("Chọn Sheet chứa dữ liệu:", names, index=names.index(wz["sheet"]) if wz.get("sheet") in names else 0)
        si = next(x for x in info.sheets if x.name == sh)
        with c_hr:
            hr = st.number_input("Dòng chứa tên cột (tiêu đề):", 1, 50, wz.get("header") or (si.header_candidates[0] if si.header_candidates else 1))
        t = read_table(wz["path"], sh, int(hr))
        preview_rows = top_rows(wz["path"], sh, limit=int(hr) + 5)
        if len(preview_rows) > int(hr):
            _pr = preview_rows[int(hr):]
            _mw = max([len(t.headers)] + [len(r) for r in _pr], default=len(t.headers))
            _cols = (list(t.headers) + [f'Col_{i+1}' for i in range(len(t.headers), _mw)])[:_mw]
            _pr_norm = [list(r) + [''] * (_mw - len(r)) for r in _pr]
            st.dataframe(pd.DataFrame(_pr_norm, columns=_cols), hide_index=True, use_container_width=True)
        st.caption(f"Nhận diện được **{len(t.rows)}** dòng dữ liệu (thông tin cá nhân khách hàng đã được tự động che ẩn).")
        wz.update(sheet=sh, header=int(hr))
        b1, b2, _ = st.columns([1, 1.5, 3.5])
        if b1.button("← Quay lại", use_container_width=True):
            go(0)
        if b2.button("Tiếp tục xác nhận cột →", type="primary", use_container_width=True):
            go(2)
    st.markdown("</div>", unsafe_allow_html=True)

elif s == 2:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown(f"#### Xác nhận cột dữ liệu · `{wz.get('name', '')}`")
    alert_slot = st.empty()

    role, plat, shop, fam = wz["role"], wz["platform"], wz["shop"], wz["family"]
    t = read_table(wz["path"], wz["sheet"], wz["header"])
    saved = wz.get("prefill") or ws.get_settings(f"map|{plat}|{shop}|{fam}|{role}", {})
    m0 = reuse(from_json(saved), t.headers)[0] if saved else None
    lab = labels(role)
    P = dict(m0.params) if m0 else {}
    aliases = {k: [k, lab[k]] for k in lab}
    base = m0.assignments if m0 else suggest(t.headers, aliases).assignments

    wide = False
    if role == "FEE_EVENTS":
        wide_choice = st.radio(
            "Cách bố trí cột phí trong tệp:",
            ["long", "wide"],
            index=["long", "wide"].index(P.get("fee_layout", "long")),
            horizontal=True,
            format_func=lambda x: "Mỗi dòng là một loại phí" if x == "long" else "Mỗi loại phí nằm ở một cột riêng",
        )
        P["fee_layout"] = wide_choice
        wide = wide_choice == "wide"

    fields = {k: v for k, v in spec(role).items() if not (wide and k in ("fee_type", "fee_amount"))}
    req_fields = [k for k, v in fields.items() if v[0]]
    opts = ["— chưa chọn —"] + t.headers
    chosen = {}
    missing_req = []

    cols = st.columns(2, gap="large")
    for i, k in enumerate(fields):
        is_req = bool(fields[k][0])
        lbl_txt = lab[k] + (" *" if is_req else "")
        with cols[i % 2]:
            v = st.selectbox(
                lbl_txt,
                opts,
                index=opts.index(base[k]) if base.get(k) in opts else 0,
                key=f"mp|{wz['hash'][:6]}|{role}|{k}",
            )
            if v != opts[0]:
                chosen[k] = v
            elif is_req:
                missing_req.append(lab[k])

    q1, q2, q3 = st.columns(3)
    P["locale"] = q1.selectbox(
        "Định dạng số:",
        ["en", "vi"],
        index=["en", "vi"].index(P.get("locale", "en")),
        format_func=lambda x: "1,234.5" if x == "en" else "1.234,5",
    )
    dfm = {"": "Tự nhận (yyyy-mm-dd)", "%d/%m/%Y": "dd/mm/yyyy", "%m/%d/%Y": "mm/dd/yyyy"}
    P["date_format"] = q2.selectbox(
        "Định dạng ngày:",
        list(dfm),
        index=list(dfm).index(P.get("date_format", "")) if P.get("date_format", "") in dfm else 0,
        format_func=lambda k: dfm[k],
    )
    if "currency" not in chosen:
        P["fixed_currency"] = q3.text_input("Tiền tệ mặc định:", P.get("fixed_currency", "VND"))

    if role in ("FEE_EVENTS", "SHIPPING_EVENTS"):
        P["sign"] = st.radio(
            "Quy ước dấu số tiền phí:",
            ["cost_positive", "cost_negative"],
            index=["cost_positive", "cost_negative"].index(P.get("sign", "cost_positive")),
            horizontal=True,
            format_func=lambda x: "Số dương là chi phí người bán chịu" if x == "cost_positive" else "Số âm là khoản trừ chi phí",
        )

    if role == "FEE_EVENTS":
        if wide:
            P["fee_columns"] = st.multiselect(
                "Chọn các cột chứa khoản phí:",
                t.headers,
                default=[x for x in P.get("fee_columns", []) if x in t.headers],
            )
            vals = P["fee_columns"]
        else:
            vals = distinct_values(t, chosen["fee_type"]) if "fee_type" in chosen else []
        if vals:
            prior = P.get("fee_type_map", {})
            if not wz.get("fee_bulk") and st.button("Gán nhanh 'SELLER' (Người bán chịu) cho tất cả các phí chi tiết"):
                wz["fee_bulk"] = True
                st.rerun()
            rows_fee = []
            for v in vals:
                is_sum = is_summary_fee_label(v)
                def_et = "IGNORE" if is_sum else "FEE"
                def_party = "UNKNOWN" if is_sum else ("SELLER" if wz.get("fee_bulk") else "UNKNOWN")
                rows_fee.append(
                    {
                        "Khoản mục trong tệp": v,
                        "Phân loại": prior.get(v, {}).get("event_type", def_et),
                        "Bên chịu": prior.get(v, {}).get("party", def_party),
                        "Nhóm chuẩn hóa": prior.get(v, {}).get("component", slug(v)),
                    }
                )
            ed = st.data_editor(
                pd.DataFrame(rows_fee),
                hide_index=True,
                use_container_width=True,
                disabled=["Khoản mục trong tệp"],
                key=f"fm|{wz['hash'][:6]}|{len(vals)}|{bool(wz.get('fee_bulk'))}",
                column_config={
                    "Phân loại": st.column_config.SelectboxColumn(options=EVENT_TYPES),
                    "Bên chịu": st.column_config.SelectboxColumn(options=PARTIES),
                },
            )
            P["fee_type_map"] = {
                r["Khoản mục trong tệp"]: dict(event_type=r["Phân loại"], party=r["Bên chịu"], component=r["Nhóm chuẩn hóa"])
                for _, r in ed.iterrows()
            }

    confirm = st.checkbox("Tôi xác nhận các cột ánh xạ trên đã chính xác", wz.get("confirm", False))
    wz["confirm"] = confirm

    m = Mapping(plat, shop, fam, "v1", 1, chosen, frozenset(chosen) if confirm else frozenset(), {}, tuple(t.headers), P)
    iss = [i for i in validate_mapping(m, fields, satisfied(m)) if not (i[0] == "MAP-CON-02" and not confirm)]

    col_usage = {}
    for k_f, col_name in chosen.items():
        col_usage.setdefault(col_name, []).append((k_f, lab.get(k_f, k_f)))
    dup_items = {col: flds for col, flds in col_usage.items() if len(flds) > 1}

    preflight_warns = preflight_column_check(t, role, m)
    critical_preflight = [w for w in preflight_warns if w["severity"] == "BLOCKED_SCOPE"]

    err_labels = set()
    for f_req in req_fields:
        if f_req not in chosen:
            err_labels.add(f"{lab[f_req]} *")
    for flds in dup_items.values():
        for k_f, _ in flds:
            suffix = " *" if k_f in req_fields else ""
            err_labels.add(f"{lab.get(k_f, k_f)}{suffix}")
    for item in iss:
        if len(item) >= 3 and item[1] in lab:
            k_f = item[1]
            suffix = " *" if k_f in req_fields else ""
            err_labels.add(f"{lab[k_f]}{suffix}")
        elif item[0] == "MAP-CON-04" and "approved_revenue" in lab:
            err_labels.add(f"{lab['approved_revenue']} *")
    for pw in critical_preflight:
        fk = pw.get("field_key")
        if fk and fk in lab:
            suffix = " *" if fk in req_fields else ""
            err_labels.add(f"{lab[fk]}{suffix}")

    if err_labels:
        err_css = "".join(
            f"""
            div[data-testid="stSelectbox"]:has([aria-label="{lbl_err}"]) > div > div {{
                border: 1.5px solid #C43D4B !important;
                background-color: #fef2f2 !important;
                box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.1) !important;
            }}
            div[data-testid="stSelectbox"]:has([aria-label="{lbl_err}"]) label p {{
                color: #C43D4B !important;
                font-weight: 600 !important;
            }}
            """
            for lbl_err in err_labels
        )
        st.markdown(f"<style>{err_css}</style>", unsafe_allow_html=True)

    can_next = bool(confirm and not iss and not missing_req and not dup_items and not critical_preflight)

    if not can_next or preflight_warns:
        alert_tags = []  # list of (label_tag, tooltip_detail, is_error)

        if missing_req:
            for f_name in missing_req:
                alert_tags.append((
                    f"Thiếu bắt buộc: {f_name}",
                    f"Trường '{f_name}' là bắt buộc để đối soát. Vui lòng mở ô viền đỏ '{f_name} *' bên dưới và chọn cột tương ứng trong tệp.",
                    True,
                ))

        if dup_items:
            for col_d, flds_d in dup_items.items():
                fld_names = " & ".join(name for _, name in flds_d)
                alert_tags.append((
                    f"Trùng cột '{col_d}': {fld_names}",
                    f"Cột '{col_d}' đang được gán cùng lúc cho {fld_names}. Mỗi trường dữ liệu cần ánh xạ tới một cột riêng biệt.",
                    True,
                ))

        for item in iss:
            code, detail = item[0], item[-1]
            if code in ("MAP-CON-01", "MAP-CON-02") or "đã map cho" in str(detail):
                continue
            clean_detail = str(detail)
            for k_f, lbl_f in lab.items():
                clean_detail = re.sub(rf"{re.escape(k_f)}", lbl_f, clean_detail)
            short_tag = "Sai ngữ nghĩa cột"
            if len(item) >= 3 and item[1] in lab:
                short_tag = f"Sai ngữ nghĩa: {lab[item[1]]}"
            elif code == "MAP-CON-04":
                short_tag = "Nhầm cột Doanh thu"
            alert_tags.append((short_tag, clean_detail, True))

        for pw in preflight_warns:
            fk = pw.get("field_key")
            col_pw = pw.get("column", "")
            lbl_pw = lab.get(fk, fk) if fk else col_pw
            is_blk = pw["severity"] == "BLOCKED_SCOPE"
            plain_msg = re.sub(r"<[^>]+>", "", pw["message"])
            tag_title = (
                f"Sai kiểu dữ liệu: {lbl_pw} ({col_pw})"
                if is_blk
                else f"Lưu ý định dạng: {lbl_pw} ({col_pw})"
            )
            alert_tags.append((tag_title, plain_msg, is_blk))

        if not alert_tags and not confirm:
            alert_tags.append((
                "Chưa tích xác nhận",
                "Tích chọn ô 'Tôi xác nhận các cột ánh xạ trên đã chính xác' ở cuối form để mở khóa bước tiếp theo.",
                False,
            ))

        is_err = bool(missing_req or dup_items or iss or critical_preflight)
        box_bg = "#fef2f2" if is_err else "#fffbeb"
        box_bd = "#fecaca" if is_err else "#fde68a"
        box_accent = "#C43D4B" if is_err else "#D69E2E"
        box_fg = "#991b1b" if is_err else "#92400e"
        box_title = (
            f"Phát hiện {len(alert_tags)} mục cần điều chỉnh ở các ô viền đỏ bên dưới"
            if is_err
            else "Lưu ý kiểm tra nhanh trước khi tiếp tục"
        )

        chips_html = []
        for tag_lbl, tip_txt, tag_err in alert_tags:
            c_bd = "#fca5a5" if tag_err else "#fcd34d"
            c_fg = "#b91c1c" if tag_err else "#92400e"
            c_bg = "#ffffff"
            safe_lbl = html.escape(tag_lbl)
            safe_tip = html.escape(tip_txt, quote=True)
            chips_html.append(
                f'<span title="{safe_tip}" '
                f'style="display:inline-flex; align-items:center; gap:5px; padding:4px 11px; '
                f'border-radius:999px; border:1px solid {c_bd}; background:{c_bg}; color:{c_fg}; '
                f'font-size:12px; font-weight:600; cursor:help; box-shadow:0 1px 2px rgba(0,0,0,0.03);">'
                f'• {safe_lbl}</span>'
            )

        alert_slot.markdown(
            f"""
            <div style="background:{box_bg}; border:1px solid {box_bd}; border-left:4px solid {box_accent};
                        border-radius:10px; padding:12px 15px; margin:8px 0 14px 0; color:{box_fg};">
                <div style="display:flex; align-items:baseline; justify-content:space-between; flex-wrap:wrap; gap:6px; margin-bottom:8px;">
                    <span style="font-size:13px; font-weight:700;">{box_title}</span>
                    <span style="font-size:11.5px; color:#64748b; font-style:italic;">Di chuột vào từng thẻ bên dưới để xem lỗi chi tiết</span>
                </div>
                <div style="display:flex; flex-wrap:wrap; gap:7px;">
                    {''.join(chips_html)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    wz["mapping"] = m if can_next else None
    b1, b2, _ = st.columns([1, 1.5, 3.5])
    if b1.button("← Quay lại", use_container_width=True):
        go(1)
    if b2.button("Tiếp tục kiểm tra dữ liệu →", type="primary", disabled=not can_next, use_container_width=True):
        go(3)
    st.markdown("</div>", unsafe_allow_html=True)

else:
    st.markdown('<div class="miq-card">', unsafe_allow_html=True)
    st.markdown("#### Tổng kết đối soát chất lượng dữ liệu trước khi lưu nguồn")
    t = read_table(wz["path"], wz["sheet"], wz["header"])
    period_arg = (wz.get("p_start"), wz.get("p_end")) if wz.get("role") == "SALES_LINES" else None
    res = process(t, wz["role"], wz["mapping"], wz["platform"], wz["shop"], period=period_arg, file_name=wz.get("name", ""))

    valid_rows = res.stats.get("valid_rows", len(res.facts))
    warn_rows = res.stats.get("warning_rows", 0)
    review_rows = res.stats.get("review_rows", 0)
    blocked_rows = res.stats.get("blocked_rows", 0)

    status_map_ui = {
        "RECONCILED": ("#ecf8f1", "#a7f3d0", "#2E8B57", "#065f46", "ĐẠT CHUẨN ĐỐI SOÁT (RECONCILED)"),
        "PARTIAL_SCOPED": ("#fffbeb", "#fde68a", "#D69E2E", "#92400e", "ĐỐI SOÁT MỘT PHẦN — CHẶN PHẠM VI LỖI (PARTIAL SCOPED)"),
        "STAGED_BLOCKED": ("#fef2f2", "#fecaca", "#C43D4B", "#991b1b", "CHẶN COMMIT — CHƯA ĐỦ ĐIỀU KIỆN TÍNH TOÁN (STAGED BLOCKED)"),
    }
    s_bg, s_bd, s_ac, s_fg, s_lbl = status_map_ui.get(res.reconciliation_status, status_map_ui["PARTIAL_SCOPED"])
    st.markdown(
        f'''
        <div style="background:{s_bg}; border:1px solid {s_bd}; border-left:4px solid {s_ac};
                    border-radius:10px; padding:12px 16px; margin-bottom:1rem; color:{s_fg};">
            <div style="font-size:11.5px; font-weight:700; letter-spacing:0.05em; margin-bottom:4px;">{s_lbl}</div>
            <div style="font-size:13.5px; line-height:1.55;">{res.summary_text}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1: st.markdown(f'<div class="miq-card"><div class="miq-eyebrow">Tổng Dòng Kiểm Tra</div><div class="miq-kpi-val">{res.n_rows}</div></div>', unsafe_allow_html=True)
    with k2: st.markdown(f'<div class="miq-card"><div class="miq-eyebrow">Dòng Hợp Lệ</div><div class="miq-kpi-val" style="color:#2E8B57;">{valid_rows}</div></div>', unsafe_allow_html=True)
    with k3: st.markdown(f'<div class="miq-card"><div class="miq-eyebrow">Cảnh Báo (Warning)</div><div class="miq-kpi-val" style="color:#D69E2E;">{warn_rows}</div></div>', unsafe_allow_html=True)
    with k4: st.markdown(f'<div class="miq-card"><div class="miq-eyebrow">Cần Rà Soát</div><div class="miq-kpi-val" style="color:#D69E2E;">{review_rows}</div></div>', unsafe_allow_html=True)
    with k5: st.markdown(f'<div class="miq-card"><div class="miq-eyebrow">Bị Chặn Phạm Vi</div><div class="miq-kpi-val" style="color:#C43D4B;">{blocked_rows}</div></div>', unsafe_allow_html=True)

    if res.row_errors:
        st.markdown("##### Chi tiết lỗi cấp dòng & Truy vết nguyên nhân")
        err_dicts = [e.to_dict() for e in res.row_errors]
        df_err = pd.DataFrame(err_dicts)

        f1, f2, f3 = st.columns(3)
        with f1: sel_cat = st.selectbox("Lọc theo nhóm lỗi:", ["Tất cả nhóm lỗi"] + sorted(df_err["error_category"].unique().tolist()))
        with f2: sel_col = st.selectbox("Lọc theo cột nguồn:", ["Tất cả cột nguồn"] + sorted(df_err["source_column"].unique().tolist()))
        with f3: sel_sev = st.selectbox("Lọc theo mức độ:", ["Tất cả mức độ"] + sorted(df_err["status"].unique().tolist()))

        filt = df_err.copy()
        if sel_cat != "Tất cả nhóm lỗi": filt = filt[filt["error_category"] == sel_cat]
        if sel_col != "Tất cả cột nguồn": filt = filt[filt["source_column"] == sel_col]
        if sel_sev != "Tất cả mức độ": filt = filt[filt["status"] == sel_sev]

        for cat_name, grp in filt.groupby("error_category"):
            with st.expander(f"{cat_name} ({len(grp)} bản ghi)", expanded=True):
                disp = grp[[
                    "source_row", "source_column", "canonical_field", "raw_value",
                    "expected_type", "actual_result", "what_to_do", "status"
                ]].rename(columns={
                    "source_row": "Dòng nguồn",
                    "source_column": "Cột gốc",
                    "canonical_field": "Trường đích",
                    "raw_value": "Giá trị gốc",
                    "expected_type": "Kiểu mong đợi",
                    "actual_result": "Lý do / Kết quả thực tế",
                    "what_to_do": "Cách xử lý",
                    "status": "Trạng thái",
                })
                st.dataframe(disp, hide_index=True, use_container_width=True)

        if len(filt) > 0:
            st.markdown("##### Soi chi tiết một dòng lỗi (Row Drill-Down)")
            idx_opts = filt.index.tolist()
            chosen_idx = st.selectbox(
                "Chọn bản ghi lỗi để xem đầy đủ ngữ cảnh dòng dữ liệu:",
                idx_opts,
                format_func=lambda idx: (
                    f"Dòng #{filt.loc[idx, 'source_row']} · Cột '{filt.loc[idx, 'source_column']}' "
                    f"→ {filt.loc[idx, 'canonical_field']} | Giá trị gốc: {filt.loc[idx, 'raw_value']} ({filt.loc[idx, 'status']})"
                ),
            )
            rec = filt.loc[chosen_idx]
            fix_lbl = (
                "Cấu hình ánh xạ cột (Bước 3)" if rec["fix_target"] == "mapping"
                else "Tệp dữ liệu nguồn gốc (Excel/CSV)" if rec["fix_target"] == "source_file"
                else "Kiểm tra cả ánh xạ cột (Bước 3) và tệp nguồn"
            )
            st.markdown(
                f'''
                <div style="background:#f8fafc; border:1px solid #cbd5e1; border-radius:10px; padding:12px 15px; margin-bottom:0.65rem; font-size:13px;">
                    <div><b>Vị trí:</b> Tệp <code>{rec['source_file']}</code> · Sheet <code>{rec['sheet']}</code> · <b>Dòng #{rec['source_row']}</b> · Cột <code>{rec['source_column']}</code></div>
                    <div style="margin-top:4px;"><b>Ảnh hưởng phép tính:</b> {rec['why_it_matters']}</div>
                    <div style="margin-top:4px;"><b>Nơi cần xử lý:</b> <span style="color:#263238; font-weight:700;">{fix_lbl}</span> — {rec['what_to_do']}</div>
                </div>
                ''',
                unsafe_allow_html=True,
            )
            ctx_dict = rec["row_context"] or {}
            if ctx_dict:
                ctx_df = pd.DataFrame([ctx_dict])
                err_col_name = rec["source_column"]
                if err_col_name in ctx_df.columns:
                    styled_ctx = ctx_df.style.apply(
                        lambda s_col: ["background-color: #fee2e2; color: #991b1b; font-weight: 700;" if s_col.name == err_col_name else "" for _ in s_col],
                        axis=0,
                    )
                    st.dataframe(styled_ctx, hide_index=True, use_container_width=True)
                else:
                    st.dataframe(ctx_df, hide_index=True, use_container_width=True)

    elif res.issues:
        with st.expander(f"Xem {len(res.issues)} ghi nhận kiểm tra chất lượng dữ liệu", expanded=True):
            for i in res.issues[:20]:
                st.markdown(f"- **[{i.rule_id} · {i.status}]** {i.detail}")

    b1, b2, _ = st.columns([1, 1.5, 3.5])
    if b1.button("← Quay lại chỉnh ánh xạ", use_container_width=True):
        go(2)
    save_lbl = "Lưu nguồn dữ liệu này" if res.reconciliation_status == "RECONCILED" else "Lưu nguồn (Khóa phạm vi SKU lỗi)"
    if b2.button(save_lbl, type="primary", disabled=bool(res.blocked), use_container_width=True):
        import_batch(
            ws,
            file_hash=wz["hash"],
            file_path=wz["path"],
            file_name=wz["name"],
            platform=wz["platform"],
            shop=wz["shop"],
            family=wz["family"],
            role=wz["role"],
            sheet=wz["sheet"],
            header_row=wz["header"],
            mapping=wz["mapping"],
            period=(wz["p_start"], wz["p_end"]) if wz["role"] == "SALES_LINES" else None,
            complete=wz.get("complete", False),
        )
        st.session_state.wz = {"step": 0}
        st.toast("Đã lưu nguồn dữ liệu vào không gian phân tích")
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
