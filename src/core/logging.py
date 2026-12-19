"""Structured JSONL run logger for auditability and cost/latency telemetry."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class RunLogger:
    """Append-only structured JSONL logger scoped to a single run_id."""

    def __init__(self, run_id: str, logs_dir: Path | str = Path("logs")) -> None:
        self.run_id = run_id
        self.logs_dir = Path(logs_dir)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.logs_dir / f"{run_id}.jsonl"

    def log_event(
        self,
        event: str,
        *,
        agent: str = "core",
        level: str = "INFO",
        data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Append a single structured JSON record to the run's JSONL log file."""
        record: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "run_id": self.run_id,
            "agent": agent,
            "level": level.upper(),
            "event": event,
            "data": data or {},
        }
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")
        return record

    def read_events(self) -> list[dict[str, Any]]:
        """Read back all JSONL records emitted for this run."""
        if not self.log_path.exists():
            return []
        events: list[dict[str, Any]] = []
        with self.log_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                stripped = line.strip()
                if stripped:
                    events.append(json.loads(stripped))
        return events
