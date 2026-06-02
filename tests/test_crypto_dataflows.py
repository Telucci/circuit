"""Crypto dataflow unit tests (mocked HTTP/CCXT)."""
import unittest
from unittest import mock

import pandas as pd
import pytest

from tradingagents.dataflows import crypto_derivs, crypto_market, crypto_onchain, crypto_social


@pytest.mark.unit
class CryptoMarketTests(unittest.TestCase):
    def test_symbol_to_ccxt_pair(self):
        with mock.patch("tradingagents.dataflows.crypto_market.get_config", return_value={"crypto_quote": "USDT"}):
            pair, base = crypto_market.symbol_to_ccxt_pair("BTC-USD")
        self.assertEqual(pair, "BTC/USDT")
        self.assertEqual(base, "BTC")

    def test_get_crypto_stock_data_formats_csv(self):
        frame = pd.DataFrame(
            {
                "Date": pd.to_datetime(["2026-04-01", "2026-04-02"]),
                "Open": [1.0, 2.0],
                "High": [1.1, 2.1],
                "Low": [0.9, 1.9],
                "Close": [1.05, 2.05],
                "Volume": [100.0, 200.0],
            }
        )
        with mock.patch.object(crypto_market, "get_crypto_ohlcv", return_value=frame):
            out = crypto_market.get_crypto_stock_data("BTC-USD", "2026-04-01", "2026-04-02")
        self.assertIn("Crypto OHLCV", out)
        self.assertIn("2026-04-01", out)


@pytest.mark.unit
class CryptoDerivsTests(unittest.TestCase):
    def test_funding_binance_formats_rows(self):
        payload = [{"fundingRate": "0.0001", "fundingTime": 1}]
        with mock.patch("requests.get") as get_mock:
            get_mock.return_value.raise_for_status = lambda: None
            get_mock.return_value.json.return_value = payload
            with mock.patch.object(crypto_derivs, "_binance_symbol", return_value="BTCUSDT"):
                out = crypto_derivs._funding_binance("BTC-USD")
        self.assertIn("Funding rate", out)
        self.assertIn("0.0100%", out)

    def test_open_interest_network_error_degrades(self):
        import requests

        with mock.patch("requests.get", side_effect=requests.RequestException("boom")):
            out = crypto_derivs.get_open_interest("BTC-USD")
        self.assertIn("unavailable", out.lower())


@pytest.mark.unit
class CryptoOnchainTests(unittest.TestCase):
    def test_unknown_symbol_returns_no_data(self):
        out = crypto_onchain.get_token_onchain("UNKNOWNCOIN")
        self.assertIn("NO_DATA_AVAILABLE", out)

    def test_known_symbol_formats_price(self):
        with mock.patch.object(crypto_onchain, "_request") as req:
            req.side_effect = [
                {"coins": {"coingecko:bitcoin": {"price": 50000}}},
                [{"name": "Bitcoin", "tvl": 1}],
            ]
            out = crypto_onchain.get_token_onchain("BTC-USD")
        self.assertIn("50,000", out)


@pytest.mark.unit
class CryptoSocialTests(unittest.TestCase):
    def test_unconfigured_returns_no_data(self):
        with mock.patch.dict("os.environ", {}, clear=True):
            out = crypto_social.get_crypto_social("BTC-USD")
        self.assertIn("NO_DATA_AVAILABLE", out)

    def test_crypto_news_includes_prediction_markets(self):
        with mock.patch.object(crypto_social, "get_prediction_markets", return_value="pm-block"):
            out = crypto_social.get_crypto_news("BTC-USD", "2026-04-01", "2026-04-07")
        self.assertIn("pm-block", out)
