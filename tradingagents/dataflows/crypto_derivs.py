"""Perpetual funding rates, open interest, and basis via public exchange APIs."""
from __future__ import annotations

import logging
from typing import Annotated

import requests

from .config import get_config
from .crypto_market import symbol_to_ccxt_pair

logger = logging.getLogger(__name__)

BINANCE_FUTURES_BASE = "https://fapi.binance.com"
HYPERLIQUID_INFO_URL = "https://api.hyperliquid.xyz/info"
REQUEST_TIMEOUT = 30


def _request_json(url: str, *, method: str = "GET", json_body: dict | None = None) -> dict | list:
    if method == "GET":
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
    else:
        response = requests.post(url, json=json_body, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def _binance_symbol(symbol: str) -> str:
    base, _ = symbol_to_ccxt_pair(symbol)
    quote = get_config().get("crypto_quote", "USDT")
    return f"{base}{quote}"


def _funding_binance(symbol: str) -> str:
    pair = _binance_symbol(symbol)
    response = requests.get(
        f"{BINANCE_FUTURES_BASE}/fapi/v1/fundingRate",
        params={"symbol": pair, "limit": 5},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    rows = response.json()
    if not rows:
        return f"NO_DATA_AVAILABLE: No Binance funding data for {pair}."

    lines = [f"## Funding rate — {pair} (Binance perp)\n"]
    for row in rows:
        rate = float(row["fundingRate"])
        lines.append(
            f"- {row['fundingTime']}: rate {rate:.6f} "
            f"({rate * 100:.4f}% per 8h interval)"
        )
    latest = float(rows[-1]["fundingRate"])
    regime = "positive (longs pay shorts)" if latest > 0 else "negative (shorts pay longs)"
    lines.append(f"\nLatest regime: {regime}.")
    return "\n".join(lines) + "\n"


def _funding_hyperliquid(symbol: str) -> str:
    base, _ = symbol_to_ccxt_pair(symbol)
    payload = {"type": "metaAndAssetCtxs"}
    meta, contexts = _request_json(HYPERLIQUID_INFO_URL, method="POST", json_body=payload)
    universe = meta.get("universe", [])
    idx = next((i for i, u in enumerate(universe) if u.get("name") == base), None)
    if idx is None:
        return f"NO_DATA_AVAILABLE: {base} not listed on Hyperliquid."

    ctx = contexts[idx]
    funding = float(ctx.get("funding", 0))
    oi = float(ctx.get("openInterest", 0))
    mark = float(ctx.get("markPx", 0))
    return (
        f"## Funding — {base} (Hyperliquid perp)\n"
        f"- Mark price: {mark}\n"
        f"- Funding rate: {funding:.6f}\n"
        f"- Open interest (contracts): {oi:,.0f}\n"
    )


def _open_interest_binance(symbol: str) -> str:
    pair = _binance_symbol(symbol)
    response = requests.get(
        f"{BINANCE_FUTURES_BASE}/fapi/v1/openInterest",
        params={"symbol": pair},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    row = response.json()
    oi = float(row.get("openInterest", 0))
    return (
        f"## Open interest — {pair} (Binance perp)\n"
        f"- Contracts OI: {oi:,.4f}\n"
        f"- Timestamp: {row.get('time')}\n"
    )


def _open_interest_hyperliquid(symbol: str) -> str:
    base, _ = symbol_to_ccxt_pair(symbol)
    payload = {"type": "metaAndAssetCtxs"}
    meta, contexts = _request_json(HYPERLIQUID_INFO_URL, method="POST", json_body=payload)
    universe = meta.get("universe", [])
    idx = next((i for i, u in enumerate(universe) if u.get("name") == base), None)
    if idx is None:
        return f"NO_DATA_AVAILABLE: {base} not on Hyperliquid."
    oi = float(contexts[idx].get("openInterest", 0))
    return f"## Open interest — {base} (Hyperliquid)\n- OI: {oi:,.0f} contracts\n"


def get_funding(symbol: Annotated[str, "crypto symbol"]) -> str:
    """Latest perp funding rates for a crypto symbol."""
    source = (get_config().get("funding_source") or "binance").lower()
    try:
        if source == "hyperliquid":
            return _funding_hyperliquid(symbol)
        return _funding_binance(symbol)
    except requests.RequestException as exc:
        logger.warning("Funding fetch failed for %r: %s", symbol, exc)
        return (
            f"Funding data unavailable (network error: {exc}). "
            f"Proceed without funding signal for {symbol}."
        )


def get_open_interest(symbol: Annotated[str, "crypto symbol"]) -> str:
    """Current perpetual open interest."""
    source = (get_config().get("funding_source") or "binance").lower()
    try:
        if source == "hyperliquid":
            return _open_interest_hyperliquid(symbol)
        return _open_interest_binance(symbol)
    except requests.RequestException as exc:
        logger.warning("Open interest fetch failed for %r: %s", symbol, exc)
        return (
            f"Open interest data unavailable (network error: {exc}). "
            f"Proceed without OI signal for {symbol}."
        )
