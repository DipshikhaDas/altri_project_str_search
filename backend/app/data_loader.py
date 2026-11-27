import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.models import SeedData


def _read(data_dir: Path, name: str) -> list[dict[str, Any]]:
    with (data_dir / name).open() as f:
        rows: list[dict[str, Any]] = json.load(f, parse_float=Decimal)
    return rows


def load_raw(data_dir: Path) -> SeedData:
    return SeedData.model_validate(
        {
            "markets": _read(data_dir, "markets.json"),
            "deals": _read(data_dir, "deals.json"),
            "clients": _read(data_dir, "clients.json"),
            "feedback": _read(data_dir, "feedback.json"),
            "calls": _read(data_dir, "call_summaries.json"),
            "issues": [],
        }
    )
