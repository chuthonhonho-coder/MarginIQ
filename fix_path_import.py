from pathlib import Path

p = Path("app.py")
txt = p.read_text(encoding="utf-8")
txt = txt.replace(
    "import streamlit.components.v1 as _stc",
    "from pathlib import Path\nimport streamlit.components.v1 as _stc",
    1,
)
p.write_text(txt, encoding="utf-8")
print("FIXED_PATH_IMPORT")
