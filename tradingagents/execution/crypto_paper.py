"""Paper-trading executor for crypto signals (perp-aware cost model)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from tradingagents.dataflows.crypto_market import get_mid_price

Side = Literal["long", "short", "flat"]
Signal = Literal["Buy", "Overweight", "Hold", "Underweight", "Sell"]


@dataclass
class FillResult:
    symbol: str
    signal: str
    side: Side
    size: float
    fill_price: float
    fee: float
    slippage: float
    funding_accrued: float = 0.0
    realized_pnl: float = 0.0
    position_size: float = 0.0
    entry_price: float = 0.0


@dataclass
class CryptoPaperExecutor:
    """Simulate fills against last closed mid with taker fee + slippage."""

    taker_fee_bps: float = 5.0
    slippage_bps: float = 3.0
    notional_usd: float = 10_000.0
    symbol: str = ""
    trade_date: str = ""
    position_side: Side = "flat"
    position_size: float = 0.0
    entry_price: float = 0.0
    cumulative_pnl: float = 0.0
    cumulative_funding: float = 0.0
    history: list[FillResult] = field(default_factory=list)

    def _fee_and_slip(self, price: float, size: float) -> tuple[float, float]:
        notional = abs(price * size)
        fee = notional * (self.taker_fee_bps / 10_000)
        slip = notional * (self.slippage_bps / 10_000)
        return fee, slip

    def _signal_to_target_side(self, signal: str) -> Side:
        normalized = signal.strip().lower()
        if normalized in ("buy", "overweight"):
            return "long"
        if normalized in ("sell", "underweight"):
            return "short"
        return "flat"

    def execute(self, signal: str, trade_date: str | None = None) -> FillResult:
        """Apply parsed PM rating to position; return fill summary."""
        date = trade_date or self.trade_date
        mid = get_mid_price(self.symbol, curr_date=date)
        target = self._signal_to_target_side(signal)
        size = self.notional_usd / mid if target != "flat" else 0.0
        if target == "short":
            size = -size

        realized = 0.0
        fee, slip = self._fee_and_slip(mid, abs(size) if size else abs(self.position_size))

        if self.position_side != "flat" and target != self.position_side:
            # Close existing
            close_size = self.position_size
            direction = 1 if self.position_side == "long" else -1
            realized = direction * (mid - self.entry_price) * abs(close_size)
            self.cumulative_pnl += realized - fee - slip
            self.position_side = "flat"
            self.position_size = 0.0
            self.entry_price = 0.0

        if target != "flat":
            self.position_side = target
            self.position_size = size
            self.entry_price = mid
            self.cumulative_pnl -= fee + slip

        fill = FillResult(
            symbol=self.symbol,
            signal=signal,
            side=target,
            size=abs(size),
            fill_price=mid,
            fee=fee,
            slippage=slip,
            funding_accrued=self.cumulative_funding,
            realized_pnl=realized,
            position_size=self.position_size,
            entry_price=self.entry_price,
        )
        self.history.append(fill)
        return fill

    def accrue_funding(self, rate_8h: float) -> float:
        """Accrue one 8h funding interval on open perp notional."""
        if self.position_side == "flat":
            return 0.0
        notional = abs(self.position_size * self.entry_price)
        payment = notional * rate_8h
        if self.position_side == "long":
            payment = -payment
        self.cumulative_funding += payment
        self.cumulative_pnl += payment
        return payment
