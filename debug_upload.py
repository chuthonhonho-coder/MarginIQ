from pathlib import Path

# 1. Bật showErrorDetails = true để hiện chi tiết lỗi ngay nếu có
cfg = Path(".streamlit/config.toml")
cfg.parent.mkdir(exist_ok=True)
if cfg.exists():
    ctxt = cfg.read_text(encoding="utf-8")
    if "showErrorDetails" in ctxt:
        import re
        ctxt = re.sub(r"showErrorDetails\s*=\s*\w+", "showErrorDetails = true", ctxt)
    else:
        ctxt += "\n[client]\nshowErrorDetails = true\n"
    cfg.write_text(ctxt, encoding="utf-8")
else:
    cfg.write_text("[client]\nshowErrorDetails = true\n", encoding="utf-8")

# 2. Tìm file trang Nạp & Ánh Xạ và sửa luôn lỗi lặp số "1. 1. " -> "1. "
for p in Path("views").glob("*.py"):
    t = p.read_text(encoding="utf-8")
    if "Nạp & Ánh Xạ Báo Cáo Đa Kênh" in t:
        print("FOUND_UPLOAD_VIEW:", p)
        t_new = t.replace("1. 1. ", "1. ").replace("2. 2. ", "2. ").replace("3. 3. ", "3. ").replace("4. 4. ", "4. ")
        if t_new != t:
            p.write_text(t_new, encoding="utf-8")
            print("FIXED_NUMBERING:", p)
