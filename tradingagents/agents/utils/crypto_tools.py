"""Tool wrappers for crypto-native data sources."""
from typing import Annotated

from langchain_core.tools import tool

from tradingagents.dataflows.interface import route_to_vendor


@tool
def get_funding_rate(
    symbol: Annotated[str, "crypto ticker symbol"],
) -> str:
    """Retrieve perpetual funding rates for a crypto symbol."""
    return route_to_vendor("get_funding", symbol)


@tool
def get_open_interest_data(
    symbol: Annotated[str, "crypto ticker symbol"],
) -> str:
    """Retrieve perpetual open interest for a crypto symbol."""
    return route_to_vendor("get_open_interest", symbol)


@tool
def get_token_onchain_data(
    symbol_or_address: Annotated[str, "crypto symbol or token contract address"],
) -> str:
    """Retrieve on-chain token context (TVL, price reference, chain metrics)."""
    return route_to_vendor("get_token_onchain", symbol_or_address)


@tool
def get_crypto_social_data(
    symbol: Annotated[str, "crypto ticker symbol"],
) -> str:
    """Retrieve crypto-native social sentiment (Farcaster/X when configured)."""
    return route_to_vendor("get_crypto_social", symbol)
