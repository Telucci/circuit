"""Append-only hash-chained JSONL run log for Circuit arena track records."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


GENESIS_HASH = "0" * 64


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def _content_hash(payload: dict[str, Any]) -> str:
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def _read_last_hash(log_path: Path) -> str:
    if not log_path.exists():
        return GENESIS_HASH
    last_line = ""
    with open(log_path, encoding="utf-8") as fh:
        for line in fh:
            stripped = line.strip()
            if stripped:
                last_line = stripped
    if not last_line:
        return GENESIS_HASH
    try:
        return json.loads(last_line).get("entry_hash", GENESIS_HASH)
    except json.JSONDecodeError:
        return GENESIS_HASH


class RunLogWriter:
    """Write one hash-linked entry per completed decision."""

    def __init__(self, run_dir: str | Path):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.run_dir / "run_log.jsonl"

    def append(
        self,
        *,
        symbol: str,
        trade_date: str,
        reports: dict[str, str],
        signal: str,
        fill: dict[str, Any] | None = None,
        pnl: float | None = None,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prev_hash = _read_last_hash(self.log_path)
        timestamp = datetime.now(timezone.utc).isoformat()
        body: dict[str, Any] = {
            "timestamp": timestamp,
            "symbol": symbol,
            "trade_date": trade_date,
            "reports": reports,
            "signal": signal,
            "fill": fill,
            "pnl": pnl,
            "prev_hash": prev_hash,
        }
        if extra:
            body.update(extra)
        entry_hash = _content_hash({**body, "entry_hash": ""})
        record = {**body, "entry_hash": entry_hash}

        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")
        return record


def default_run_log_dir(results_dir: str, symbol: str) -> Path:
    safe = symbol.replace("/", "-").replace("\\", "-")
    return Path(results_dir) / safe / "circuit"
