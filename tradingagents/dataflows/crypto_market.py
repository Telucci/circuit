"""Crypto OHLCV and technical indicators via CCXT (optional dependency).

Fetches closed candles only to prevent look-ahead bias. Indicators reuse the
same stockstats math as the equities path.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Annotated

import pandas as pd
from dateutil.relativedelta import relativedelta
from stockstats import wrap

from .config import get_config
from .errors import NoMarketDataError, VendorNotConfiguredError
from .stockstats_utils import _assert_ohlcv_not_stale, _clean_dataframe
from .symbol_utils import normalize_symbol

logger = logging.getLogger(__name__)

try:
    import ccxt  # type: ignore
except ImportError:  # pragma: no cover - stock-only installs
    ccxt = None  # type: ignore

REQUEST_TIMEOUT_MS = 30_000

# Map Yahoo-style BASE-USD to CCXT unified symbol BASE/QUOTE.
_CRYPTO_BASES = frozenset(
    {"BTC", "ETH", "SOL", "XRP", "ADA", "DOGE", "LTC", "BCH", "DOT", "AVAX", "LINK"}
)


def _require_ccxt():
    if ccxt is None:
        raise VendorNotConfiguredError(
            "ccxt is not installed. Install with: pip install ccxt"
        )


def _base_from_symbol(symbol: str) -> str:
    canonical = normalize_symbol(symbol)
    for suffix in ("-USD", "-USDT", "-USDC"):
        if canonical.endswith(suffix):
            return canonical[: -len(suffix)]
    compact = canonical.replace("-", "")
    for quote in ("USDT", "USDC", "USD"):
        if compact.endswith(quote):
            return compact[: -len(quote)]
    return compact


def symbol_to_ccxt_pair(symbol: str) -> tuple[str, str]:
    """Return (unified_symbol, base) e.g. ('BTC/USDT', 'BTC')."""
    base = _base_from_symbol(symbol)
    if base not in _CRYPTO_BASES:
        raise NoMarketDataError(symbol, normalize_symbol(symbol), "unsupported crypto base")
    quote = get_config().get("crypto_quote", "USDT")
    return f"{base}/{quote}", base


def _get_exchange():
    _require_ccxt()
    cfg = get_config()
    exchange_id = (cfg.get("crypto_exchange") or "binance").lower()
    if not hasattr(ccxt, exchange_id):
        raise VendorNotConfiguredError(f"Unknown CCXT exchange: {exchange_id}")
    exchange_cls = getattr(ccxt, exchange_id)
    return exchange_cls({"enableRateLimit": True, "timeout": REQUEST_TIMEOUT_MS})


def _timeframe_to_ms(timeframe: str) -> int:
    unit = timeframe[-1]
    amount = int(timeframe[:-1])
    multipliers = {"m": 60_000, "h": 3_600_000, "d": 86_400_000, "w": 604_800_000}
    if unit not in multipliers:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    return amount * multipliers[unit]


def _drop_incomplete_candle(df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
    """Remove the still-forming (unclosed) candle at the series tail."""
    if df.empty:
        return df
    tf_ms = _timeframe_to_ms(timeframe)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    last_open_ms = int(pd.to_datetime(df["Date"].iloc[-1], utc=True).timestamp() * 1000)
    if last_open_ms + tf_ms > now_ms:
        return df.iloc[:-1].copy()
    return df


def get_crypto_ohlcv(
    symbol: str,
    timeframe: str = "1d",
    lookback: int = 365,
    curr_date: str | None = None,
) -> pd.DataFrame:
    """Fetch OHLCV from CCXT; only closed candles through ``curr_date``."""
    unified, base = symbol_to_ccxt_pair(symbol)
    canonical = normalize_symbol(symbol)
    exchange = _get_exchange()

    since = int(
        (datetime.now(timezone.utc) - timedelta(days=lookback + 5)).timestamp() * 1000
    )
    try:
        raw = exchange.fetch_ohlcv(unified, timeframe=timeframe, since=since, limit=lookback + 30)
    except Exception as exc:
        raise NoMarketDataError(symbol, canonical, f"CCXT fetch failed: {exc}") from exc

    if not raw:
        raise NoMarketDataError(symbol, canonical, "CCXT returned no candles")

    df = pd.DataFrame(raw, columns=["timestamp", "Open", "High", "Low", "Close", "Volume"])
    df["Date"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True).dt.tz_convert(None)
    df = df.drop(columns=["timestamp"])
    df = _clean_dataframe(df)
    df = _drop_incomplete_candle(df, timeframe)

    if curr_date:
        curr_dt = pd.to_datetime(curr_date)
        df = df[df["Date"] <= curr_dt]
        _assert_ohlcv_not_stale(df, curr_date, symbol, canonical)

    if df.empty:
        raise NoMarketDataError(symbol, canonical, "no closed candles for date range")
    return df


def get_crypto_stock_data(
    symbol: Annotated[str, "crypto ticker symbol"],
    start_date: Annotated[str, "Start date YYYY-mm-dd"],
    end_date: Annotated[str, "End date YYYY-mm-dd"],
) -> str:
    """Vendor implementation for ``get_stock_data`` in crypto mode."""
    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    lookback = max(30, (datetime.strptime(end_date, "%Y-%m-%d") - start_dt).days + 30)
    df = get_crypto_ohlcv(symbol, timeframe="1d", lookback=lookback, curr_date=end_date)
    start_dt = pd.to_datetime(start_date)
    end_dt = pd.to_datetime(end_date)
    df = df[(df["Date"] >= start_dt) & (df["Date"] <= end_dt)]

    if df.empty:
        canonical = normalize_symbol(symbol)
        raise NoMarketDataError(symbol, canonical, f"no rows between {start_date} and {end_date}")

    canonical = normalize_symbol(symbol)
    unified, _ = symbol_to_ccxt_pair(symbol)
    exchange = get_config().get("crypto_exchange", "binance")
    header = (
        f"# Crypto OHLCV for {canonical} ({unified} on {exchange}) "
        f"from {start_date} to {end_date}\n"
        f"# Closed candles only (no look-ahead). Entry at bar t+1 after signal at t.\n"
        f"# Total records: {len(df)}\n\n"
    )
    return header + df.to_csv(index=False)


def _indicator_descriptions() -> dict[str, str]:
    return {
        "close_50_sma": "50 SMA: medium-term trend.",
        "close_200_sma": "200 SMA: long-term trend benchmark.",
        "close_10_ema": "10 EMA: responsive short-term average.",
        "macd": "MACD: momentum via EMA differences.",
        "rsi": "RSI: overbought/oversold momentum.",
        "boll": "Bollinger middle band (20 SMA).",
        "atr": "ATR: average true range volatility.",
    }


def _compute_indicator_series(df: pd.DataFrame, indicator: str, curr_date: str) -> dict[str, float | str]:
    wrapped = wrap(df.copy())
    wrapped["Date"] = wrapped["Date"].dt.strftime("%Y-%m-%d")
    wrapped[indicator]  # trigger stockstats calculation
    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    series: dict[str, float | str] = {}
    for _, row in wrapped.iterrows():
        date_str = row["Date"]
        if datetime.strptime(date_str, "%Y-%m-%d") > curr_dt:
            continue
        val = row.get(indicator)
        if pd.isna(val):
            series[date_str] = "N/A"
        else:
            series[date_str] = float(val)
    return series


def get_crypto_indicators(
    symbol: Annotated[str, "crypto ticker symbol"],
    indicator: Annotated[str, "technical indicator name"],
    curr_date: Annotated[str, "current trading date YYYY-mm-dd"],
    look_back_days: Annotated[int, "days to look back"],
) -> str:
    """Vendor implementation for ``get_indicators`` in crypto mode."""
    descriptions = _indicator_descriptions()
    if indicator not in descriptions:
        raise ValueError(
            f"Indicator {indicator} not supported. Choose from: {list(descriptions.keys())}"
        )

    lookback = max(look_back_days + 250, 365)
    df = get_crypto_ohlcv(symbol, timeframe="1d", lookback=lookback, curr_date=curr_date)
    series = _compute_indicator_series(df, indicator, curr_date)

    curr_dt = datetime.strptime(curr_date, "%Y-%m-%d")
    before = curr_dt - relativedelta(days=look_back_days)
    lines = [
        f"## Crypto indicator: {indicator}",
        descriptions[indicator],
        "Computed on closed candles only. Signal at bar t implies entry at t+1.\n",
    ]
    current = curr_dt
    while current >= before:
        date_str = current.strftime("%Y-%m-%d")
        value = series.get(date_str, "N/A: Not a trading day (weekend or holiday)")
        lines.append(f"{date_str}: {value}")
        current -= relativedelta(days=1)
    return "\n".join(lines) + "\n"


def get_mid_price(symbol: str, curr_date: str | None = None) -> float:
    """Last closed mid/close for paper execution."""
    df = get_crypto_ohlcv(symbol, timeframe="1d", lookback=5, curr_date=curr_date)
    return float(df["Close"].iloc[-1])
