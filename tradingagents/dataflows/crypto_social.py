"""Crypto-native social sentiment feed (Farcaster/Neynar or X when configured)."""
from __future__ import annotations

import logging
import os
from typing import Annotated

import requests

from .crypto_market import _base_from_symbol
from .polymarket import get_prediction_markets

logger = logging.getLogger(__name__)

NEYNAR_BASE = "https://api.neynar.com/v2"
REQUEST_TIMEOUT = 30


def _no_data_message(symbol: str, reason: str) -> str:
    return (
        f"NO_DATA_AVAILABLE: Crypto social sentiment for {symbol} is not configured "
        f"({reason}). Do not fabricate social posts — report that data is unavailable."
    )


def _fetch_neynar(symbol: str, api_key: str) -> str:
    base = _base_from_symbol(symbol)
    response = requests.get(
        f"{NEYNAR_BASE}/farcaster/cast/search",
        params={"q": base, "limit": 25},
        headers={"accept": "application/json", "api_key": api_key},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    casts = response.json().get("casts", [])
    if not casts:
        return _no_data_message(symbol, "no Farcaster casts matched query")

    lines = [f"## Farcaster / CT signal — {base}\n"]
    for cast in casts[:15]:
        text = (cast.get("text") or "").replace("\n", " ")[:200]
        author = (cast.get("author") or {}).get("username", "unknown")
        lines.append(f"- @{author}: {text}")
    return "\n".join(lines) + "\n"


def get_crypto_social(symbol: Annotated[str, "crypto symbol"]) -> str:
    """Return crypto-native social feed or a typed no-data string when unconfigured."""
    neynar_key = os.environ.get("NEYNAR_API_KEY", "").strip()
    x_bearer = os.environ.get("X_BEARER_TOKEN", "").strip() or os.environ.get(
        "TWITTER_BEARER_TOKEN", ""
    ).strip()

    if neynar_key:
        try:
            return _fetch_neynar(symbol, neynar_key)
        except requests.RequestException as exc:
            logger.warning("Neynar fetch failed for %r: %s", symbol, exc)
            return (
                f"Crypto social data unavailable (Neynar error: {exc}). "
                f"Proceed without social signal for {symbol}."
            )

    if x_bearer:
        return _no_data_message(
            symbol,
            "X/Twitter bearer token present but X search adapter not wired in this pass",
        )

    return _no_data_message(symbol, "set NEYNAR_API_KEY or X_BEARER_TOKEN to enable")


def get_crypto_news(
    symbol: Annotated[str, "crypto symbol"],
    start_date: Annotated[str, "start date YYYY-mm-dd"],
    end_date: Annotated[str, "end date YYYY-mm-dd"],
) -> str:
    """Crypto news context via prediction markets (keyless) for the asset."""
    base = _base_from_symbol(symbol)
    pm = get_prediction_markets(f"{base} crypto price", limit=4)
    return (
        f"## Crypto news context — {symbol} ({start_date} to {end_date})\n\n"
        f"### Prediction-market implied events\n{pm}"
    )
