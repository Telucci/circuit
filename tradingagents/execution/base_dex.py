"""Stub interface for live Base DEX / perp execution (not wired in this pass)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

Side = Literal["buy", "sell"]


@dataclass
class SwapQuote:
    token_in: str
    token_out: str
    amount_in: float
    expected_out: float
    slippage_bps: float


@dataclass
class ExecutionResult:
    success: bool
    tx_hash: str | None
    message: str


class DexExecutor(Protocol):
    def quote_swap(self, token_in: str, token_out: str, amount_in: float) -> SwapQuote: ...

    def execute_swap(self, quote: SwapQuote) -> ExecutionResult: ...


class BaseDexExecutor:
    """Typed stub — live execution disabled unless LIVE_EXECUTION=true."""

    def __init__(self, live_execution: bool = False):
        self.live_execution = live_execution

    def quote_swap(self, token_in: str, token_out: str, amount_in: float) -> SwapQuote:
        if not self.live_execution:
            raise NotImplementedError(
                "Live Base DEX execution is disabled (LIVE_EXECUTION=false)."
            )
        raise NotImplementedError("Base DEX swap not implemented in this pass.")

    def execute_swap(self, quote: SwapQuote) -> ExecutionResult:
        if not self.live_execution:
            return ExecutionResult(
                success=False,
                tx_hash=None,
                message="Live execution disabled.",
            )
        raise NotImplementedError("Base DEX swap not implemented in this pass.")
