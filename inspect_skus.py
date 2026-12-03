from pathlib import Path

p = Path("views/skus.py")
txt = p.read_text(encoding="utf-8")

# In ra các dòng quan trọng để kiểm tra biến đang dùng trong views/skus.py
for idx, ln in enumerate(txt.splitlines(), 1):
    if any(k in ln for k in ["st.columns", "Cấu Trúc", "Chẩn Đoán", "findings", "results"]):
        print(f"{idx}: {ln}")
