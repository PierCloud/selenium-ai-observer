import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ObservationStore:
    def __init__(self, runs_dir: Path) -> None:
        self._runs_dir = runs_dir

    def save(self, test_name: str, payload: dict[str, Any]) -> tuple[str, Path]:
        self._runs_dir.mkdir(parents=True, exist_ok=True)
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        artifact_path = self._runs_dir / f"{safe_name(test_name)}-{run_id}.json"

        enriched_payload = dict(payload)
        enriched_payload["received_at"] = datetime.now(timezone.utc).isoformat()
        artifact_path.write_text(
            json.dumps(enriched_payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        return run_id, artifact_path


def safe_name(value: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in ("-", "_") else "-" for char in value)
    return cleaned.strip("-") or "test"
