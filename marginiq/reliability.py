"""Idempotent batches, last-good-state commit, shop access control (IH-21/37/39)."""
from __future__ import annotations
import threading
from typing import Callable

from .messages import UserMessage, new_error_id


class AccessDenied(Exception):
    pass


def assert_shop_access(user_shops: set, shop_id: str):
    if shop_id not in user_shops:
        raise AccessDenied("Không có quyền truy cập dữ liệu của shop này.")   # no source data/PII in the message


class BatchRegistry:
    def __init__(self):
        self._lock = threading.Lock()
        self._by_key: dict = {}

    def register(self, shop_id: str, file_hash: str, profile: str) -> tuple:
        """Returns (batch_id, is_new). Retries/concurrent submits of the same file never create duplicate facts."""
        with self._lock:
            key = (shop_id, file_hash, profile)
            if key in self._by_key:
                return self._by_key[key], False
            bid = f"B{len(self._by_key) + 1:06d}"
            self._by_key[key] = bid
            return bid, True


class DatasetStore:
    def __init__(self):
        self._lock = threading.Lock()
        self.active = None

    def commit(self, build: Callable):
        """Build a new dataset off to the side; swap atomically only on success. Failure keeps last good state."""
        try:
            new = build()
        except Exception:
            return False, UserMessage("Không thể lưu dữ liệu mới", "Dữ liệu đang dùng trước đó vẫn được giữ nguyên.",
                                      "Thử lại; nếu lỗi lặp lại hãy gửi mã tham chiếu cho hỗ trợ.", new_error_id())
        with self._lock:
            self.active = new
        return True, None
