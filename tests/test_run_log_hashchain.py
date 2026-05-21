"""Hash-chained run log tests."""
import json
import tempfile
import unittest
from pathlib import Path

import pytest

from tradingagents.circuit.run_log import GENESIS_HASH, RunLogWriter, _content_hash


@pytest.mark.unit
class RunLogHashchainTests(unittest.TestCase):
    def test_first_entry_links_genesis(self):
        with tempfile.TemporaryDirectory() as tmp:
            writer = RunLogWriter(Path(tmp))
            record = writer.append(
                symbol="BTC-USD",
                trade_date="2026-04-18",
                reports={"market_report": "m"},
                signal="Hold",
            )
            self.assertEqual(record["prev_hash"], GENESIS_HASH)
            self.assertEqual(len(record["entry_hash"]), 64)

    def test_second_entry_links_first_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            writer = RunLogWriter(Path(tmp))
            first = writer.append(
                symbol="BTC-USD",
                trade_date="2026-04-18",
                reports={},
                signal="Hold",
            )
            second = writer.append(
                symbol="BTC-USD",
                trade_date="2026-04-19",
                reports={},
                signal="Buy",
            )
            self.assertEqual(second["prev_hash"], first["entry_hash"])

    def test_entry_hash_is_stable_for_payload(self):
        payload = {"a": 1, "prev_hash": GENESIS_HASH}
        h1 = _content_hash({**payload, "entry_hash": ""})
        h2 = _content_hash({**payload, "entry_hash": ""})
        self.assertEqual(h1, h2)

    def test_jsonl_file_has_two_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            writer = RunLogWriter(Path(tmp))
            writer.append(symbol="ETH-USD", trade_date="2026-04-18", reports={}, signal="Hold")
            writer.append(symbol="ETH-USD", trade_date="2026-04-19", reports={}, signal="Sell")
            lines = (Path(tmp) / "run_log.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(lines), 2)
            json.loads(lines[1])
