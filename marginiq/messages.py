"""Error Message Contract (spec 10.3): what / why / what to do / reference. Never carries PII or raw rows."""
from __future__ import annotations
import re, uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class UserMessage:
    what: str
    why: str
    todo: str
    ref: str = ""

    def render(self) -> str:
        return (f"Điều gì đã xảy ra: {self.what}\nVì sao quan trọng: {self.why}\n"
                f"Cần làm: {self.todo}\nMã tham chiếu: {self.ref}")


def new_error_id() -> str:
    return "ERR-" + uuid.uuid4().hex[:8].upper()


_PII_HEADER = re.compile(r"(phone|mobile|email|e-mail|điện thoại|dien thoai|sđt|sdt|địa chỉ|dia chi|address|"
                         r"recipient|người nhận|nguoi nhan|người mua|nguoi mua|buyer|username|họ tên|ho ten|zip|postal)", re.I)


def is_pii_header(header: str) -> bool:
    return bool(_PII_HEADER.search(header or ""))


def mask_preview(headers: list, rows: list, limit: int = 5) -> list:
    """DQ-05: PII-looking columns are masked in previews/logs."""
    pii = {h for h in headers if is_pii_header(h)}
    return [{h: ("***" if h in pii else r.get(h)) for h in headers} for r in rows[:limit]]
