from pathlib import Path

p = Path("marginiq/diagnostics.py")
text = p.read_text(encoding="utf-8")

old_th = '''@dataclass
class Thresholds:
    target_margin: Optional[D] = D("0.15")
    min_orders_for_action: int = 3
    high_cogs_share: Optional[D] = D("0.65")
    high_fee_share: Optional[D] = D("0.22")
    high_shipping_share: Optional[D] = D("0.10")
    high_return_rate: Optional[D] = D("0.10")
    channel_gap_pp: D = D("0.08")'''

new_th = '''class Thresholds:
    def __init__(
        self,
        version: str = "th-1",
        target_margin: Optional[D] = D("0.15"),
        min_orders_for_action: int = 3,
        high_cogs_share: Optional[D] = D("0.65"),
        high_fee_share: Optional[D] = D("0.22"),
        high_shipping_share: Optional[D] = D("0.10"),
        high_return_rate: Optional[D] = D("0.10"),
        channel_gap_pp: D = D("0.08"),
        **kwargs,
    ):
        self.version = version
        self.target_margin = target_margin
        self.min_orders_for_action = int(min_orders_for_action)
        self.high_cogs_share = high_cogs_share
        self.high_fee_share = high_fee_share
        self.high_shipping_share = high_shipping_share
        self.high_return_rate = high_return_rate
        self.channel_gap_pp = channel_gap_pp
        for k, v in kwargs.items():
            setattr(self, k, v)'''

assert old_th in text, "Không tìm thấy block Thresholds"
p.write_text(text.replace(old_th, new_th, 1), encoding="utf-8")
print("OK: Thresholds updated!")