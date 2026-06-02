"""Tokenomics analyst wiring tests."""
import unittest
from unittest import mock

import pytest
from langchain_core.messages import AIMessage

from tradingagents.agents.analysts.tokenomics_analyst import create_tokenomics_analyst


@pytest.mark.unit
class TokenomicsAnalystTests(unittest.TestCase):
    def test_creates_node_writing_tokenomics_report(self):
        llm = mock.Mock()
        runnable = mock.Mock()
        runnable.invoke.return_value = AIMessage(content="Tokenomics summary")
        llm.bind_tools.return_value = runnable

        prompt = mock.Mock()
        prompt.partial.return_value = prompt
        prompt.__or__ = mock.Mock(return_value=runnable)

        with mock.patch(
            "tradingagents.agents.analysts.tokenomics_analyst.ChatPromptTemplate.from_messages",
            return_value=prompt,
        ):
            node = create_tokenomics_analyst(llm)
            state = {
                "trade_date": "2026-04-18",
                "instrument_context": "BTC-USD crypto asset",
                "messages": [],
            }
            out = node(state)

        self.assertEqual(out["tokenomics_report"], "Tokenomics summary")
        self.assertEqual(out["fundamentals_report"], "Tokenomics summary")
        llm.bind_tools.assert_called_once()
