"""No-lookahead guards for crypto OHLCV."""
import unittest
from datetime import datetime, timezone
from unittest import mock

import pandas as pd
import pytest

from tradingagents.dataflows import crypto_market


@pytest.mark.unit
class CryptoNoLookaheadTests(unittest.TestCase):
    def test_drop_incomplete_candle_removes_open_bar(self):
        tf_ms = 86_400_000
        now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
        open_ms = now_ms - (now_ms % tf_ms)
        df = pd.DataFrame(
            {
                "Date": [
                    pd.to_datetime(open_ms - tf_ms, unit="ms", utc=True).tz_convert(None),
                    pd.to_datetime(open_ms, unit="ms", utc=True).tz_convert(None),
                ],
                "Open": [1.0, 2.0],
                "High": [1.0, 2.0],
                "Low": [1.0, 2.0],
                "Close": [1.0, 2.0],
                "Volume": [1.0, 2.0],
            }
        )
        trimmed = crypto_market._drop_incomplete_candle(df, "1d")
        self.assertEqual(len(trimmed), 1)

    def test_get_crypto_ohlcv_filters_to_curr_date(self):
        base_ms = int(pd.Timestamp("2026-04-01").timestamp() * 1000)
        day_ms = 86_400_000
        raw = [
            [base_ms, 1, 1, 1, 1, 10],
            [base_ms + day_ms, 2, 2, 2, 2, 10],
            [base_ms + 2 * day_ms, 3, 3, 3, 3, 10],
        ]
        fake_exchange = mock.Mock()
        fake_exchange.fetch_ohlcv.return_value = raw
        with mock.patch.object(crypto_market, "_get_exchange", return_value=fake_exchange):
            with mock.patch.object(crypto_market, "_drop_incomplete_candle", side_effect=lambda df, tf: df):
                with mock.patch.object(crypto_market, "_assert_ohlcv_not_stale"):
                    df = crypto_market.get_crypto_ohlcv(
                        "BTC-USD", timeframe="1d", lookback=30, curr_date="2026-04-02"
                    )
        self.assertTrue((df["Date"] <= pd.to_datetime("2026-04-02")).all())
