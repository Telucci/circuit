"""On-chain token context via DefiLlama (keyless) and optional RPC flows."""
from __future__ import annotations

import logging
from typing import Annotated

import requests

from .crypto_market import _base_from_symbol
from .symbol_utils import normalize_symbol

logger = logging.getLogger(__name__)

DEFILLAMA_BASE = "https://api.llama.fi"
COINS_BASE = "https://coins.llama.fi"
REQUEST_TIMEOUT = 30

# Map common bases to DefiLlama / Coingecko coin ids.
_COIN_IDS = {
    "BTC": "coingecko:bitcoin",
    "ETH": "coingecko:ethereum",
    "SOL": "coingecko:solana",
    "XRP": "coingecko:ripple",
    "ADA": "coingecko:cardano",
    "DOGE": "coingecko:dogecoin",
    "LTC": "coingecko:litecoin",
    "DOT": "coingecko:polkadot",
    "AVAX": "coingecko:avalanche-2",
    "LINK": "coingecko:chainlink",
}


def _request(path: str, base_url: str = DEFILLAMA_BASE) -> dict | list:
    response = requests.get(f"{base_url}/{path}", timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    return response.json()


def _resolve_coin_id(symbol_or_address: str) -> str | None:
    raw = symbol_or_address.strip()
    if raw.startswith("0x") and len(raw) == 42:
        return f"ethereum:{raw.lower()}"
    base = _base_from_symbol(raw)
    return _COIN_IDS.get(base)


def get_token_onchain(symbol_or_address: Annotated[str, "symbol or contract address"]) -> str:
    """Token on-chain context: price, market cap proxy, chain TVL where available."""
    coin_id = _resolve_coin_id(symbol_or_address)
    canonical = normalize_symbol(symbol_or_address)

    if coin_id is None:
        return (
            f"NO_DATA_AVAILABLE: No on-chain mapping for '{symbol_or_address}'. "
            f"Supported bases: {', '.join(sorted(_COIN_IDS))}."
        )

    try:
        prices = _request(f"prices/current/{coin_id}", base_url=COINS_BASE)
        coin_data = prices.get("coins", {}).get(coin_id, {})
        price = coin_data.get("price")
        mcap = coin_data.get("confidence")  # llama uses confidence field loosely

        lines = [
            f"## On-chain context — {canonical}",
            f"- DefiLlama coin id: {coin_id}",
        ]
        if price is not None:
            lines.append(f"- Spot reference price (DefiLlama): ${float(price):,.2f}")
        else:
            lines.append("- Spot reference price: unavailable")

        # Chain-level TVL snapshot for major L1s
        chain_map = {"ETH": "Ethereum", "SOL": "Solana", "AVAX": "Avalanche"}
        base = _base_from_symbol(symbol_or_address)
        chain = chain_map.get(base)
        if chain:
            try:
                chains = _request("v2/chains")
                match = next((c for c in chains if c.get("name") == chain), None)
                if match:
                    tvl = match.get("tvl", 0)
                    lines.append(f"- {chain} chain TVL (DefiLlama): ${float(tvl):,.0f}")
            except requests.RequestException:
                lines.append(f"- {chain} chain TVL: unavailable")

        lines.append(
            "\nNote: Holder concentration and wallet flows require an indexer or RPC key; "
            "not configured in this build."
        )
        return "\n".join(lines) + "\n"
    except requests.RequestException as exc:
        logger.warning("On-chain fetch failed for %r: %s", symbol_or_address, exc)
        return (
            f"On-chain data unavailable (network error: {exc}). "
            f"Proceed without on-chain signal for {symbol_or_address}."
        )
