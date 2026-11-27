import os
from pathlib import Path

import pytest

from app.cleanup import clean
from app.data_loader import load_raw
from app.models import SeedData


@pytest.fixture(scope="session")
def raw() -> SeedData:
    data_dir = os.environ.get("DATA_DIR")
    path = Path(data_dir) if data_dir else Path(__file__).resolve().parents[2] / "data"
    return load_raw(path)


@pytest.fixture(scope="session")
def cleaned(raw: SeedData) -> SeedData:
    return clean(raw)
