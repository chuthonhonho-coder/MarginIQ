import streamlit as st
import pandas as pd
from marginiq.models import ResultStatus
from ui import components as c
from ui.state import require_analysis, key_str

a = require_analysis()
c.header("SKU Portfolio", "Danh mục sản phẩm", "Tìm, lọc và chọn một SKU để xem bằng chứng chẩn đoán.")
LBL = {ResultStatus.CALCULABLE: "● Có thể tính", ResultStatus.ALLOCATED: "● Đã phân bổ", ResultStatus.ESTIMATED: "◐ Ước tính", ResultStatus.INCOMPLETE: "◔ Chưa đầy đủ",
       ResultStatus.NEEDS_REVIEW: "◔ Cần xem lại", ResultStatus.BLOCKED: "■ Bị chặn", ResultStatus.NOT_DEFINED: "○ Margin chưa xác định", ResultStatus.NO_SALES: "○ Không giao dịch"}

filtered = c.shared_filters(a, show_search=True)
rules = sorted({f.rule_id for f in a.diag.findings})
rule = st.selectbox("Lọc theo Rule chẩn đoán", ["Tất cả"] + rules, key="pf_rule")

rows = []
for r in filtered:
    fr = {f.rule_id for f in a.findings(r.key)}
    if rule != "Tất cả" and rule not in fr:
        continue
    rows.append(dict(
        key=key_str(r.key), SKU=r.key[2], Tên=a.name(r.key), Kênh=r.key[0].title(), Shop=r.key[1],
        **{"Doanh thu": float(r.revenue) if r.revenue is not None else None},
        **{"Số lượng": float(r.quantity) if r.quantity is not None else None},
        **{"Lợi nhuận": float(r.scoped_profit) if r.scoped_profit is not None else (float(r.partial_contribution) if r.partial_contribution is not None else None)},
        Margin=float(r.margin) if r.margin is not None else None,
        **{"Trạng thái": LBL[r.status]},
        **{"Phát hiện": ", ".join(sorted(fr)) or "—"},
    ))
df = pd.DataFrame(rows)
st.caption(f"{len(df)} SKU. Với SKU chưa đầy đủ, cột Lợi nhuận là đóng góp một phần (chưa phải lợi nhuận hoàn chỉnh).")
if df.empty:
    c.note("Không có SKU khớp bộ lọc.")
    st.stop()
ev = st.dataframe(df.drop(columns="key"), hide_index=True, use_container_width=True, on_select="rerun", selection_mode="single-row",
                  column_config={"Doanh thu": st.column_config.NumberColumn(format="%.0f"), "Lợi nhuận": st.column_config.NumberColumn(format="%.0f"),
                                 "Số lượng": st.column_config.NumberColumn(format="%.0f"), "Margin": st.column_config.NumberColumn(format="percent")})
if ev.selection.rows:
    st.session_state.sku = df.iloc[ev.selection.rows[0]]["key"]
    st.switch_page("views/detail.py")
st.caption("Chọn một dòng để mở chi tiết SKU.")