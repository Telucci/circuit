"""Crypto paper executor tests."""
import unittest
from unittest import mock

import pytest

from tradingagents.execution.crypto_paper import CryptoPaperExecutor


@pytest.mark.unit
class CryptoPaperExecTests(unittest.TestCase):
    def test_buy_opens_long_with_fees(self):
        executor = CryptoPaperExecutor(symbol="BTC-USD", trade_date="2026-04-18")
        with mock.patch(
            "tradingagents.execution.crypto_paper.get_mid_price", return_value=50_000.0
        ):
            fill = executor.execute("Buy")
        self.assertEqual(fill.side, "long")
        self.assertGreater(fill.fee, 0)
        self.assertEqual(executor.position_side, "long")

    def test_hold_flattens_position(self):
        executor = CryptoPaperExecutor(symbol="BTC-USD", trade_date="2026-04-18")
        with mock.patch(
            "tradingagents.execution.crypto_paper.get_mid_price", return_value=50_000.0
        ):
            executor.execute("Buy")
            fill = executor.execute("Hold")
        self.assertEqual(fill.side, "flat")
        self.assertEqual(executor.position_side, "flat")

    def test_funding_accrual_on_open_perp(self):
        executor = CryptoPaperExecutor(symbol="BTC-USD", trade_date="2026-04-18")
        with mock.patch(
            "tradingagents.execution.crypto_paper.get_mid_price", return_value=50_000.0
        ):
            executor.execute("Buy")
            payment = executor.accrue_funding(0.0001)
        self.assertNotEqual(payment, 0.0)
