"""Apply crypto-native vendor routing when asset mode is crypto."""
from __future__ import annotations

import copy


CRYPTO_DATA_VENDORS = {
    "core_stock_apis": "ccxt",
    "technical_indicators": "ccxt",
    "fundamental_data": "ccxt",
    "news_data": "ccxt",
    "macro_data": "fred",
    "prediction_markets": "polymarket",
    "crypto_derivs": "binance",
    "crypto_onchain": "defillama",
    "crypto_social": "neynar",
}


def is_crypto_mode(config: dict, asset_type: str | None = None) -> bool:
    mode = (config.get("asset_mode") or "stock").lower()
    if asset_type and asset_type.lower() == "crypto":
        return True
    return mode == "crypto"


def apply_crypto_vendor_config(config: dict) -> dict:
    """Return a config copy with crypto vendors for market/news/social paths."""
    updated = copy.deepcopy(config)
    vendors = copy.deepcopy(updated.get("data_vendors", {}))
    vendors.update(CRYPTO_DATA_VENDORS)
    updated["data_vendors"] = vendors
    return updated
