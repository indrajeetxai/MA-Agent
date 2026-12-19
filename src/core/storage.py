"""Run-scoped artifact storage helper for outputs/runs/<run_id>/."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel


def generate_run_id(prefix: str = "run") -> str:
    """Generate a sortable UTC timestamp + short UUID run identifier."""
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    suffix = uuid4().hex[:8]
    return f"{prefix}_{stamp}_{suffix}"


class RunStorage:
    """Manages reading and writing typed JSON and Markdown artifacts for a run."""

    def __init__(self, run_id: str, outputs_dir: Path | str = Path("outputs")) -> None:
        self.run_id = run_id
        self.outputs_dir = Path(outputs_dir)
        self.run_dir = self.outputs_dir / "runs" / run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, relative_path: str | Path) -> Path:
        """Return a path inside the run directory, ensuring parent dirs exist."""
        target = self.run_dir / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def write_json(self, relative_path: str | Path, payload: BaseModel | dict[str, Any]) -> Path:
        """Write a Pydantic model or dict as pretty-printed UTF-8 JSON."""
        target = self.path_for(relative_path)
        if isinstance(payload, BaseModel):
            content = payload.model_dump_json(indent=2)
        else:
            content = json.dumps(payload, indent=2, default=str)
        target.write_text(content + "\n", encoding="utf-8")
        return target

    def read_json(self, relative_path: str | Path) -> dict[str, Any]:
        """Read a JSON artifact from the run directory."""
        target = self.run_dir / relative_path
        return json.loads(target.read_text(encoding="utf-8"))

    def write_text(self, relative_path: str | Path, content: str) -> Path:
        """Write a plain-text or Markdown artifact to the run directory."""
        target = self.path_for(relative_path)
        target.write_text(content, encoding="utf-8")
        return target

    def read_text(self, relative_path: str | Path) -> str:
        """Read a plain-text or Markdown artifact from the run directory."""
        target = self.run_dir / relative_path
        return target.read_text(encoding="utf-8")
