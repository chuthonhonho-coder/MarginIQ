from pathlib import Path

p = Path("marginiq/diagnostics.py")
text = p.read_text(encoding="utf-8")

start = text.index("def diagnose_comparison(")
end = text.index("\n\ndef diagnose(")

new_fn = '''def diagnose_comparison(*args, **kwargs):
    th = Thresholds()
    comparisons = []
    for a in args:
        if isinstance(a, Thresholds):
            th = a
        elif isinstance(a, list):
            comparisons = a
        elif hasattr(a, "pairs"):
            comparisons = [a]
    if "th" in kwargs and kwargs["th"] is not None:
        th = kwargs["th"]
    if "comparisons" in kwargs and kwargs["comparisons"] is not None:
        comparisons = kwargs["comparisons"]

    findings: List[Finding] = []
    for item in comparisons:
        if isinstance(item, tuple) and len(item) == 3:
            A, B, cmp = item
        else:
            cmp = item
            A = getattr(cmp, "platform_a", getattr(cmp, "a", "Kênh A"))
            B = getattr(cmp, "platform_b", getattr(cmp, "b", "Kênh B"))

        pairs = getattr(cmp, "pairs", {}) or {}
        for pid, (x, y) in pairs.items():
            if getattr(x, "margin", None) is None or getattr(y, "margin", None) is None:
                continue
            gap = x.margin - y.margin
            if abs(gap) >= th.channel_gap_pp:
                better = str(A).title() if gap > 0 else str(B).title()
                worse = str(B).title() if gap > 0 else str(A).title()
                worse_res = y if gap > 0 else x
                better_res = x if gap > 0 else y
                findings.append(
                    Finding(
                        rule_id="R06",
                        sku_key=worse_res.key,
                        issue=f"Biên lợi nhuận trên {worse} thấp hơn {better} {_pp(gap)} điểm %",
                        evidence={
                            "Đối chiếu đa kênh": f"Mã nội bộ {pid}: {better} đạt biên {_pct(better_res.margin)} ({_vnd(better_res.scoped_profit)}) · {worse} đạt biên {_pct(worse_res.margin)} ({_vnd(worse_res.scoped_profit)})",
                        },
                        interpretation=(
                            f"Cùng một sản phẩm vật lý ({pid}) nhưng hiệu quả sinh lời trên {worse} đang thấp hơn {better} {_pp(gap)} điểm phần trăm. "
                            f"Sự chênh lệch này cho thấy cấu trúc giá bán thực thu hoặc tỷ trọng phí sàn/vận chuyển trên {worse} đang tạo áp lực lớn hơn."
                        ),
                        suggested_action=(
                            f"Từ bằng chứng chênh lệch {_pp(gap)} điểm phần trăm trên mã {pid}: "
                            f"Đối chiếu bảng phân rã từng khoản phí và giá bán thực thu của sản phẩm này giữa {worse} và {better}; chưa đủ cơ sở để khuyến nghị chuyển dịch sản lượng giữa hai kênh."
                        ),
                        limitations=_dynamic_limitations(worse_res, getattr(worse_res, "revenue", None) or Z),
                        action_level="ACTIONABLE",
                        metric={"internal_product_id": pid},
                    )
                )
    return DiagnosticsOutput(findings=findings)'''

text = text[:start] + new_fn + text[end:]
text = text.replace(
    "    findings.extend(diagnose_comparison(comparisons, th))",
    "    findings.extend(diagnose_comparison(th, comparisons=comparisons).findings)",
)
p.write_text(text, encoding="utf-8")

# Kiểm tra ngay trong Python xem Engine chạy thông suốt chưa
from marginiq.store import Workspace
from marginiq.engine import Engine
res = Engine(Workspace()).build()
print("ALL_OK! Total SKUs:", len(res.results), "| Total findings:", len(res.diag.findings))
