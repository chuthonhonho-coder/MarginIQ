from pathlib import Path

# 1. Cập nhật views/overview.py: Truyền đầy đủ key_str(_sk) sang /detail?sku=...
p_ov = Path("views/overview.py")
ov_txt = p_ov.read_text(encoding="utf-8")

old_ov_link = '''            sk_param = _sk[2] if isinstance(_sk, tuple) and len(_sk) >= 3 else str(_sk or "")
            href = f"?nav=sku&sku={sk_param}"'''

new_ov_link = '''            from urllib.parse import quote as _url_quote
            sk_param = key_str(_sk) if isinstance(_sk, tuple) else str(_sk or "")
            href = f"/detail?sku={_url_quote(sk_param)}"'''

assert old_ov_link in ov_txt, "Không tìm thấy đoạn tạo href trong overview.py"
p_ov.write_text(ov_txt.replace(old_ov_link, new_ov_link, 1), encoding="utf-8")

# 2. Cập nhật views/detail.py: Đọc ?sku=... từ URL và khớp cả key_str(k) lẫn mã ngắn k[2]
p_det = Path("views/detail.py")
det_txt = p_det.read_text(encoding="utf-8")

old_det_pick = '''all_keys = [r.key for r in a.results]
cur_str = st.session_state.get("sku")
cur_key = next((k for k in all_keys if key_str(k) == cur_str), all_keys[0])'''

new_det_pick = '''all_keys = [r.key for r in a.results]
_q_sku = st.query_params.get("sku", "")
if _q_sku:
    st.session_state["sku"] = _q_sku
cur_str = st.session_state.get("sku")
cur_key = next(
    (k for k in all_keys if key_str(k) == cur_str or (isinstance(k, tuple) and len(k) >= 3 and k[2] == cur_str)),
    all_keys[0],
)'''

assert old_det_pick in det_txt, "Không tìm thấy đoạn chọn SKU trong detail.py"
p_det.write_text(det_txt.replace(old_det_pick, new_det_pick, 1), encoding="utf-8")

print("DONE_EXACT_SKU_LINKING")
