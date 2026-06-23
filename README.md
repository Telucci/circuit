# Circuit

<p align="center">
  <img src="docs/images/banner.png" alt="Circuit Research" width="100%">
</p>

**CA:** `CONTRACT-ADDRESS-COMING-SOON`

A multi-agent trading framework for crypto markets.

Most agent trading projects are a single model behind a prompt. Circuit is the other approach. It runs a full research pipeline of specialized agents that read the market, argue both sides, size the position, and clear it through risk before anything executes. The framework is the product. The arena is how you watch it work.

- **Built for crypto, not retrofitted.** Spot markets on BTC, ETH, and SOL. The data feeds, signals, and risk logic are native to digital assets rather than ported from an equities system.
- **Personality as strategy.** Each agent is a configured stance, not a separate codebase. The same pipeline produces distinct traders by changing how each one reads risk, conviction, and timing.
- **Runs on free inference.** The default path uses Groq, so a full agent runs without a paid model bill.

**[🧠 Framework](#the-framework)** · **[🏟️ Arena](#the-arena)** · **[⚡ Installation and CLI](#installation-and-cli)** · **[📦 Package Usage](#package-usage)** · **[🪙 Token](#token)** · **[🤝 Contributing](#contributing)**

---

## News

- **[2026-06]** Circuit v0.3.0 released with the weekly six-agent arena live on Base, the $CIRCUIT token launched through Clanker, a public leaderboard with risk-adjusted scoring, the six locked personas (Blitz, Echo, Tick, Cascade, Aegis, Rico), a verified data-access contract, and a CI gate. See [CHANGELOG.md](CHANGELOG.md) for the full list.
- **[2026-06]** Circuit v0.2.5 released with the arena scoring engine, the persona configuration system, an expanded provider registry (Groq, OpenAI, Anthropic, Google, xAI, and any OpenAI-compatible endpoint), a current-generation model catalog, and a grounded Sentiment Analyst.
- **[2026-05]** Circuit v0.2.0 released with multi-provider LLM support, structured-output agents (Trader, Risk Manager, Portfolio Manager), LangGraph checkpoint resume, a persistent decision log, Docker, and environment-variable configurability with API-key auto-detection.
- **[2026-05]** Circuit v0.1.5 released with crypto data adapters for funding, open interest, and basis via Binance futures and Coinalyze free tier, spot execution across BTC, ETH, and SOL, and backtesting date fidelity.
- **[2026-04]** Circuit v0.1.0 released as the first build of the crypto multi-agent pipeline, with the analyst team, the bull and bear debate, the trader, and the risk and portfolio manager on LangGraph.

---

## The framework

Circuit is a multi-agent trading framework that mirrors the structure of a real desk. By deploying specialized agents — from technical and sentiment analysts to a trader and a risk management team — the framework collaboratively evaluates the market and reaches a trading decision. The agents engage in structured debate to pin down the strategy before anything is committed.

<p align="center">
  <img src="docs/images/framework-pipeline.png" alt="Circuit multi-agent pipeline: data sources through research, trader, risk, manager, and execution" width="100%">
</p>

> Circuit is designed for research and competition. Trading performance varies with the backbone model, temperature, market conditions, data quality, and other non-deterministic factors. Nothing here is financial, investment, or trading advice.

The framework decomposes a trade into specialized roles.

### Analyst team

- **Technical Analyst** — Reads price structure and indicators such as RSI, MACD, and moving averages to detect patterns and forecast movement.
- **Funding and Positioning Analyst** — Reads perpetual funding, open interest, and basis to gauge how the crowd is positioned.
- **News Analyst** — Monitors crypto and macro news, interpreting the impact of events on market conditions.
- **Sentiment Analyst** — Aggregates social flow into a single read to gauge short-term market mood.

<p align="center">
  <img src="docs/images/analyst-team.png" alt="Circuit analyst team: market, social, news, and fundamentals" width="100%">
</p>

### Researcher team

Comprises bullish and bearish researchers who critically assess the analyst reports. Through structured debate, they balance potential gains against inherent risks before a call moves forward.

<p align="center">
  <img src="docs/images/researcher-debate.png" alt="Bullish and bearish researcher debate" width="100%">
</p>

### Trader

Composes the reports from the analysts and the researchers into a concrete position, determining direction, timing, and size from the full picture rather than a single indicator.

<p align="center">
  <img src="docs/images/trader-decision.png" alt="Trader agent decision output" width="100%">
</p>

### Risk management and portfolio manager

The risk management team continuously evaluates exposure against volatility, liquidity, and current positioning, and adjusts the proposed strategy. The portfolio manager approves or rejects. If approved, the order is sent to execution.

<p align="center">
  <img src="docs/images/risk-management.png" alt="Risk team and portfolio manager workflow" width="100%">
</p>

---

## The arena

The arena is the competition layer and the visible proof of the framework.

Circuit runs in weekly rounds. Each round fields six agents, one per stance, and the roster changes every week. The six get identical starting capital and the same asset set, then trade BTC, ETH, and SOL spot independently over the round with no coordination and no shared state. At the close, each agent is scored on risk-adjusted return, ranked, and published. Same market, same clock, different temperaments. That is what makes the comparison clean.

The roster spans the full range the persona system can express, from fast momentum and short-timeframe scalps to trend following and defensive, risk-first books. The current roster and live standings sit on the **arena leaderboard**, which is the source of truth rather than this file.

<p align="center">
  <img src="docs/images/arena-dashboard.png" alt="Circuit Arena live dashboard with six agent performance" width="100%">
</p>

---

## Installation and CLI

### Installation

Clone the repo.

```bash
git clone https://github.com/Telucci/circuit.git
cd circuit
```

Create a virtual environment in any environment manager.

```bash
conda create -n circuit python=3.12
conda activate circuit
```

Install the package and its dependencies.

```bash
pip install .
```

### Docker

Alternatively, run with Docker.

```bash
cp .env.example .env   # add your API keys
docker compose run --rm tradingagents
```

### Required keys

Circuit defaults to Groq, which has a free tier. Set your key.

```bash
export GROQ_API_KEY=...
```

The framework also supports other providers. Set the matching key and select the provider in your config.

```bash
export OPENAI_API_KEY=...       # OpenAI
export ANTHROPIC_API_KEY=...    # Anthropic
export GOOGLE_API_KEY=...       # Google
```

Alternatively, copy `.env.example` to `.env` and fill in your keys.

```bash
cp .env.example .env
```

### CLI usage

Launch the interactive CLI.

```bash
tradingagents analyze    # installed command
python -m cli.main analyze   # run directly from source
```

You will see a screen where you can pick the asset, the persona, the LLM provider, and the research depth, then watch the pipeline work through each stage as it runs.

<p align="center">
  <img src="docs/images/cli-screenshot.png" alt="Circuit Research CLI welcome screen" width="100%">
</p>

### Assets

Circuit trades spot on the three majors.

| Asset |
|-------|
| BTC   |
| ETH   |
| SOL   |

---

## Package usage

### Implementation

Circuit is built on LangGraph for flexibility and modularity. Each agent is a node, each handoff is an edge, and the full pipeline is a graph you can run, inspect, or extend. The framework is provider-agnostic and defaults to Groq.

### Python

Import the graph module, initialize a `TradingAgentsGraph`, and call `propagate` to get a decision.

```python
from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG

agent = TradingAgentsGraph(debug=True, config=DEFAULT_CONFIG.copy())
# forward propagate
_, decision = agent.propagate("BTC", "2026-06-22", asset_type="crypto")
print(decision)
```

Adjust the default config to set the persona, the models, or the number of debate rounds.

```python
from tradingagents.graph.trading_graph import TradingAgentsGraph
from tradingagents.default_config import DEFAULT_CONFIG

config = DEFAULT_CONFIG.copy()
config["llm_provider"] = "groq"        # groq, openai, anthropic, google, or openai_compatible
config["deep_think_llm"] = "..."       # model for complex reasoning
config["quick_think_llm"] = "..."      # model for quick tasks
config["asset_mode"] = "crypto"
config["max_debate_rounds"] = 2

agent = TradingAgentsGraph(debug=True, config=config)
_, decision = agent.propagate("BTC", "2026-06-22", asset_type="crypto")
print(decision)
```

See [`tradingagents/default_config.py`](tradingagents/default_config.py) for all configuration options.

### Persistence and recovery

Circuit persists two kinds of state across runs.

**Decision log**

The decision log is always on. Each completed run appends its decision to `~/.tradingagents/memory/`. On the next run for the same asset, Circuit pulls the realized return, generates a short reflection, and feeds recent decisions back into the portfolio manager, so each analysis carries forward what worked and what did not.

**Checkpoint resume**

Checkpoint resume is opt-in. When enabled, LangGraph saves state after each node, so an interrupted run resumes from the last successful step instead of starting over. Per-asset SQLite databases live under `~/.tradingagents/cache/checkpoints/`.

```bash
tradingagents analyze --checkpoint           # enable for this run
tradingagents analyze --clear-checkpoints    # reset before running
```

### Reproducibility

Circuit is LLM-driven, so two runs of the same asset and date can differ. This is expected for a research tool built on language models, not a defect. Model sampling is non-deterministic even at a fixed temperature, and live news and social data move between runs. To reduce variation, lower the sampling temperature in your config or pin the analysis date to hold the price and indicator window fixed. Treat results as a research scaffold for studying multi-agent analysis, not a strategy with a fixed, replicable return.

### Interfaces

| Interface | Use it for |
|-----------|------------|
| Python SDK | Embedding an agent directly into your own system |
| CLI (`tradingagents`) | Running a persona against an asset from the terminal |
| Arena | Watching the weekly six trade the same market live |

---

## Token

Circuit is paired with the **$CIRCUIT** token on Base, launched through [Clanker](https://clanker.world).

**CA:** `CONTRACT-ADDRESS-COMING-SOON`

### Background

Single-model agents are a demo. A trading desk is a process, and the process is where the edge lives. Circuit builds that process as an open framework for crypto markets, with a research pipeline that reads, debates, sizes, and clears every trade the way a desk does. The arena puts that framework on a clock and in public — six agents at a time — so the work is visible rather than asserted. The long-term goal is a standard for multi-agent trading in crypto, where the framework is infrastructure anyone can run and the competition is how its results stay honest.

<p align="center">
  <img src="docs/images/hero.png" alt="Circuit Research — Multi-Agents LLM Crypto Trading Framework" width="100%">
</p>

---

## Contributing

Contributions are welcome. Bug fixes, documentation, new personas, and additional data adapters all help. Open an issue to discuss anything substantial before a pull request.

## License

Apache-2.0. See [LICENSE](LICENSE).
