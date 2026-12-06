"""Reusable HTML components. All user-derived text is escaped. Output is flattened so Markdown never treats it as code."""
from __future__ import annotations
from html import escape as esc
from decimal import Decimal
import streamlit as st
from marginiq.models import ResultStatus, Attribution

CHIP = {  # status -> (label, tone, what, why, todo)
    ResultStatus.CALCULABLE: ("Có thể tính", "g", "Đủ dữ liệu để tính Scoped Profit.", "Kết quả có thể dùng trong phạm vi metric đã công bố.", "Xem breakdown và chẩn đoán."),
    ResultStatus.ALLOCATED: ("Đã phân bổ", "g", "Một phần phí ở cấp Order/Package được phân bổ xuống SKU theo driver đã duyệt.", "Kết quả phụ thuộc phương pháp phân bổ.", "Xem method và tổng gốc trong chi tiết SKU."),
    ResultStatus.ESTIMATED: ("Ước tính", "y", "Có khoản được ước tính theo giả định có nguồn.", "Độ tin cậy thấp hơn số liệu thực tế.", "Kiểm tra giả định; bổ sung phí thực tế nếu có."),
    ResultStatus.INCOMPLETE: ("Chưa đầy đủ", "y", "Thiếu dữ liệu hoặc còn khoản chưa quy thuộc cho SKU này.", "Không thể gọi là lợi nhuận hoàn chỉnh; không tính vào tổng.", "Bổ sung giá vốn/dữ liệu thiếu hoặc duyệt driver phân bổ."),
    ResultStatus.NEEDS_REVIEW: ("Cần xem lại", "y", "Mapping hoặc ngữ nghĩa dữ liệu chưa chắc chắn.", "Kết quả chưa được công bố để tránh sai lệch.", "Xác nhận SKU/mapping hoặc coverage kỳ."),
    ResultStatus.BLOCKED: ("Bị chặn", "r", "Một điều kiện bắt buộc chưa đạt (ví dụ currency, revenue basis).", "Công bố số liệu lúc này có thể sai.", "Sửa theo lý do ghi trong phần giới hạn."),
    ResultStatus.NOT_DEFINED: ("Margin chưa xác định", "n", "Doanh thu bằng 0 nên không có mẫu số.", "Không hiển thị 0% để tránh hiểu sai.", "Chi phí vẫn được hiển thị riêng."),
    ResultStatus.NO_SALES: ("Không có giao dịch", "n", "Không có giao dịch trong kỳ (coverage đã xác nhận).", "Không phải lợi nhuận bằng 0 và không phải lỗ.", "Không cần xử lý."),
}

PROV_CHIP = {  # attribution -> (label, tone, what, why, todo)
    Attribution.ACTUAL_DIRECT: ("Thực tế", "g", "Khoản thu/chi ghi nhận trực tiếp ở cấp SKU/OrderLine từ báo cáo nguồn.", "Độ tin cậy cao nhất, không qua phân bổ.", "Đối chiếu nếu có sai lệch số học."),
    Attribution.ALLOCATED: ("Phân bổ", "g", "Khoản phí cấp Order/Package được chia về SKU theo driver được duyệt.", "Bảo toàn tổng gốc nhưng phụ thuộc driver.", "Kiểm tra driver và phần dư làm tròn trong chi tiết."),
    Attribution.ESTIMATED: ("Ước tính", "y", "Khoản chi phí dùng giả định/biểu phí tham chiếu thay cho số thực tế.", "Có thể chênh với quyết toán thực tế.", "Cập nhật báo cáo phí thực tế khi sẵn sàng."),
    Attribution.UNALLOCATED: ("Chưa quy thuộc", "y", "Khoản phí cấp đơn/kiện/shop chưa có khóa hoặc driver phân bổ hợp lệ.", "Không tự chia đều; làm giới hạn độ hoàn chỉnh của SKU.", "Bổ sung trọng lượng/kiện hoặc duyệt driver trong Cài đặt."),
    Attribution.PENDING: ("Sự kiện chờ xác nhận", "y", "Hàng trả về chưa xác nhận nhập kho và có thể bán lại.", "Chưa hoàn nhập giá vốn (COGS) để tránh lãi ảo.", "Cập nhật trạng thái nhập kho khi kiểm hàng xong."),
    Attribution.EXCLUDED: ("Loại trừ", "n", "Khoản do người mua/sàn chịu hoặc nằm ngoài phạm vi Scoped Profit.", "Không trừ vào lợi nhuận người bán.", "Chỉ dùng tham khảo đối chiếu."),
}


def h(s: str) -> str:
    return "".join(line.strip() for line in s.splitlines())


def html(s: str):
    st.markdown(h(s), unsafe_allow_html=True)


def vnd(x, signed=False) -> str:
    if x is None:
        return "—"
    n = int(Decimal(x).to_integral_value())
    s = f"{abs(n):,}".replace(",", ".")
    return ("−" if n < 0 else ("+" if signed and n > 0 else "")) + s


def pct(x, d=1) -> str:
    return "—" if x is None else f"{float(x) * 100:.{d}f}%".replace(".", ",")


def tone(x):
    return "—" if x is None else ("neg" if x < 0 else "pos")


def chip(status: ResultStatus, label=None) -> str:
    lb, t, what, why, todo = CHIP[status]
    return h(f'<span class="chip {t}" tabindex="0"><i></i>{esc(label or lb)}<span class="tip"><b>Điều gì xảy ra?</b><span>{esc(what)}</span>'
             f'<b>Vì sao quan trọng?</b><span>{esc(why)}</span><b>Nên làm gì?</b><span>{esc(todo)}</span></span></span>')


def provenance_chip(p: Attribution) -> str:
    lb, t, what, why, todo = PROV_CHIP[p]
    return h(f'<span class="chip {t}" tabindex="0"><i></i>{esc(lb)}<span class="tip"><b>Điều gì xảy ra?</b><span>{esc(what)}</span>'
             f'<b>Vì sao quan trọng?</b><span>{esc(why)}</span><b>Nên làm gì?</b><span>{esc(todo)}</span></span></span>')


def shared_filters(a, show_search: bool = False) -> list:
    """Synchronized filter bar across Overview, Portfolio, and Detail (spec 9.3 / IH-24)."""
    flt = st.session_state.setdefault("global_filters", {
        "platform": "Tất cả",
        "shop": "Tất cả",
        "profit_status": "Tất cả",
        "data_status": "Tất cả",
        "query": "",
    })
    plats = ["Tất cả"] + sorted({r.key[0] for r in a.results})
    if flt["platform"] not in plats:
        flt["platform"] = "Tất cả"

    shops_pool = [r.key[1] for r in a.results if flt["platform"] == "Tất cả" or r.key[0] == flt["platform"]]
    shops = ["Tất cả"] + sorted(set(shops_pool))
    if flt["shop"] not in shops:
        flt["shop"] = "Tất cả"

    p_opts = ["Tất cả", "Có lãi", "Đang lỗ", "Dưới mục tiêu", "Chưa đầy đủ / cần xem", "Khác"]
    d_opts = ["Tất cả", "Thực tế (Actual)", "Phân bổ (Allocated)", "Ước tính (Estimated)", "Chưa quy thuộc (Unallocated)", "Low Observation"]

    cols = st.columns([1, 1, 1.2, 1.3, 1.4, 0.7] if show_search else [1, 1, 1.2, 1.3, 0.7])
    flt["platform"] = cols[0].selectbox("Kênh", plats, index=plats.index(flt["platform"]), key="gf_plat")
    flt["shop"] = cols[1].selectbox("Shop", shops, index=shops.index(flt["shop"]), key="gf_shop")
    flt["profit_status"] = cols[2].selectbox("Trạng thái lợi nhuận", p_opts, index=p_opts.index(flt["profit_status"]), key="gf_pstat")
    flt["data_status"] = cols[3].selectbox("Trạng thái dữ liệu", d_opts, index=d_opts.index(flt["data_status"]), key="gf_dstat")

    reset_col = cols[5] if show_search else cols[4]
    if show_search:
        flt["query"] = cols[4].text_input("Tìm SKU / tên", value=flt["query"], placeholder="Ví dụ: áo thun, TT-001", key="gf_q")
    if reset_col.button("Reset", use_container_width=True, help="Đặt lại toàn bộ bộ lọc"):
        st.session_state.global_filters = {"platform": "Tất cả", "shop": "Tất cả", "profit_status": "Tất cả", "data_status": "Tất cả", "query": ""}
        st.rerun()

    low_obs_skus = {f.sku_key for f in a.diag.findings if f.rule_id == "R07"}
    below_target_skus = {f.sku_key for f in a.diag.findings if f.rule_id == "R02"}

    out = []
    for r in a.results:
        if flt["platform"] != "Tất cả" and r.key[0] != flt["platform"]:
            continue
        if flt["shop"] != "Tất cả" and r.key[1] != flt["shop"]:
            continue

        # Profit status filter
        ps = flt["profit_status"]
        if ps != "Tất cả":
            if ps == "Có lãi" and not (r.eligible and r.scoped_profit >= 0):
                continue
            if ps == "Đang lỗ" and not (r.eligible and r.scoped_profit < 0):
                continue
            if ps == "Dưới mục tiêu" and r.key not in below_target_skus:
                continue
            if ps == "Chưa đầy đủ / cần xem" and r.status not in (ResultStatus.INCOMPLETE, ResultStatus.NEEDS_REVIEW, ResultStatus.BLOCKED):
                continue
            if ps == "Khác" and r.status not in (ResultStatus.NOT_DEFINED, ResultStatus.NO_SALES):
                continue

        # Data status filter
        ds = flt["data_status"]
        if ds != "Tất cả":
            if ds == "Thực tế (Actual)" and r.status != ResultStatus.CALCULABLE:
                continue
            if ds == "Phân bổ (Allocated)" and Attribution.ALLOCATED not in r.provenance:
                continue
            if ds == "Ước tính (Estimated)" and Attribution.ESTIMATED not in r.provenance:
                continue
            if ds == "Chưa quy thuộc (Unallocated)" and not r.unallocated_event_ids:
                continue
            if ds == "Low Observation" and r.key not in low_obs_skus:
                continue

        if show_search and flt["query"]:
            q = flt["query"].lower()
            if q not in (a.name(r.key) + r.key[2]).lower():
                continue
        out.append(r)
    return out


def brand():
    html('<div class="brand"><div class="mark"><i style="height:8px;background:#C43D4B"></i><i style="height:13px;background:#D69E2E"></i>'
         '<i style="height:20px;background:#2E8B57"></i></div>MarginIQ</div>')


def preloader():
    html('<div class="pre"><div class="mark"><i></i><i></i><i></i></div><div class="wm">MarginIQ</div></div>')


def header(eyebrow, title, sub=""):
    html(f'<div class="rv"><div class="mq-eyebrow">{esc(eyebrow)}</div><div class="mq-title">{esc(title)}</div>'
         f'<div class="mq-sub">{esc(sub)}</div></div>')


def h2(text, i=0):
    html(f'<div class="mq-h2 rv" style="--i:{i}">{esc(text)}</div>')


def kpis(items):
    """items: (label, value_html, note)."""
    cells = "".join(f'<div class="kpi rv" style="--i:{i}"><div class="l">{esc(l)}</div><div class="v">{v}</div><div class="n">{esc(n)}</div></div>'
                    for i, (l, v, n) in enumerate(items))
    html(f'<div class="kpis">{cells}</div>')


def note(text, kind=""):
    html(f'<div class="note {kind} rv">{esc(text)}</div>')


def stepper(labels, now, done_upto):
    cells = "".join(f'<div class="step {"done" if i < done_upto else ""} {"now" if i == now else ""} {"lock" if i > done_upto else ""}">{i + 1}. {esc(l)}</div>'
                    for i, l in enumerate(labels))
    html(f'<div class="steps">{cells}</div>')


def distribution(parts):
    """parts: (label, count, css_color)."""
    tot = sum(c for _, c, _ in parts) or 1
    segs = "".join(f'<div style="width:{c / tot * 100:.2f}%;background:{col}" title="{esc(l)}: {c}"></div>' for l, c, col in parts if c)
    leg = "".join(f'<span style="--c:{col}">{esc(l)}<b>{c}</b></span>' for l, c, col in parts)
    html(f'<div class="dist">{segs}</div><div class="legend">{leg}</div>')


def diverging_bars(rows):
    """rows: (label, value Decimal). Zero line at center; width proportional to |value|."""
    mx = max((abs(v) for _, v in rows), default=Decimal(1)) or Decimal(1)
    out = ""
    for i, (lb, v) in enumerate(rows):
        w = float(abs(v) / mx) * 50
        pos = v >= 0
        style = f'left:50%;width:{w:.2f}%;background:var(--green)' if pos else f'left:{50 - w:.2f}%;width:{w:.2f}%;background:var(--red)'
        out += (f'<div class="bar"><div class="t" title="{esc(lb)}">{esc(lb)}</div><div class="track mid"><div class="fill" style="{style};--i:{i}"></div></div>'
                f'<div class="a {tone(v)}">{vnd(v, True)}</div></div>')
    html(f'<div class="bars">{out}</div>')


def waterfall(rows):
    """rows: (label, amount, kind) kind in revenue|cost|credit|result."""
    mx = max((abs(a) for _, a, _ in rows if a is not None), default=Decimal(1)) or Decimal(1)
    col = {"revenue": "#B8C4CA", "cost": "var(--red)", "credit": "var(--green)"}
    out = ""
    for i, (lb, a, k) in enumerate(rows):
        if a is None:
            continue
        c = col.get(k) or ("var(--green)" if a >= 0 else "var(--red)")
        sign = "−" if k == "cost" else ("+" if k == "credit" else "")
        out += (f'<div class="bar"><div class="t" style="{"font-weight:600" if k == "result" else ""}">{esc(lb)}</div>'
                f'<div class="track"><div class="fill" style="left:0;width:{float(abs(a) / mx) * 100:.2f}%;background:{c};--i:{i}"></div></div>'
                f'<div class="a" style="{"font-weight:600" if k == "result" else ""}">{sign}{vnd(abs(a)) if k in ("cost", "credit") else vnd(a)}</div></div>')
    html(f'<div class="bars">{out}</div>')


def skeleton(n=3):
    return h("".join(f'<div class="sk" style="width:{90 - i * 18}%"></div>' for i in range(n)))


def tag(label, tone_="n", tip=""):
    t = f'<span class="tip"><span>{esc(tip)}</span></span>' if tip else ""
    return h(f'<span class="chip {tone_}" tabindex="0"><i></i>{esc(label)}{t}</span>')
def shared_filters(a, show_search: bool = True):
    rs = list(getattr(a, "results", []) or [])
    if not rs:
        return rs
    platforms = sorted({r.platform for r in rs if getattr(r, "platform", None)})
    c1, c2, c3, c4 = st.columns([1.2, 1.3, 1.4, 1.8] if show_search else [1.2, 1.3, 1.4, 0.1])
    plat = c1.selectbox("Kênh", ["Tất cả"] + platforms, key="flt_plat")
    res_opt = c2.selectbox("Kết quả", ["Tất cả", "Đủ điều kiện", "Chưa đầy đủ / Bị chặn"], key="flt_res")
    diag_opt = c3.selectbox("Chẩn đoán", ["Tất cả", "Có cảnh báo", "Không có cảnh báo"], key="flt_diag")
    q = c4.text_input("Tìm SKU hoặc tên", placeholder="Ví dụ: áo thun, TT-001", key="flt_q").strip().lower() if show_search else ""

    out = []
    for r in rs:
        if plat != "Tất cả" and getattr(r, "platform", "") != plat:
            continue
        if res_opt == "Đủ điều kiện" and not getattr(r, "eligible", False):
            continue
        if res_opt == "Chưa đầy đủ / Bị chặn" and getattr(r, "eligible", False):
            continue
        findings = getattr(r, "findings", []) or []
        if diag_opt == "Có cảnh báo" and not findings:
            continue
        if diag_opt == "Không có cảnh báo" and findings:
            continue
        if q:
            hay = f"{getattr(r, 'sku_id', '')} {getattr(r, 'product_name', '')}".lower()
            if q not in hay:
                continue
        out.append(r)
    return out

def _inject_equal_height_css():
    st.markdown("""<style>
/* === GLOBAL EQUAL-HEIGHT CARDS & CONTAINERS ACROSS ALL PAGES === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card:empty, div.miq-card:empty { display: none !important; margin: 0 !important; padding: 0 !important; border: none !important; }
.miq-card {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    box-sizing: border-box !important;
}
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
}

/* === STRICT MAX-HEIGHT ROW SYNC ACROSS ALL PAGES === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    margin-bottom: 0 !important;
    box-sizing: border-box !important;
}


/* === STRICT EQUAL-HEIGHT ROW SYNC (KPI CARDS + CHARTS + TABLES) === */
div[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"],
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
    display: flex !important;
    flex-direction: column !important;
}
div[data-testid="stHorizontalBlock"] > div[data-testid="column"] > div,
div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div,
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlock"],
div[data-testid="stHorizontalBlock"] div[data-testid="stElementContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdown"],
div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"],
div[data-testid="stHorizontalBlock"] div[data-testid="stDataFrame"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"],
div[data-testid="stHorizontalBlock"] div[data-testid="stVerticalBlockBorderWrapper"] > div {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    height: 100% !important;
}
div[data-testid="stHorizontalBlock"] .miq-card,
div[data-testid="stHorizontalBlock"] .miq-chart-box {
    flex: 1 1 auto !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    height: 100% !important;
    margin-bottom: 0 !important;
    box-sizing: border-box !important;
}

</style>""", unsafe_allow_html=True)
