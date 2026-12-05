from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.checks.helpers import Tables
from src.definitions.files import REFERENCE, REGISTRY

DATA_DIR = Path(".") / "data"
REFERENCE_DIR = Path(".") / "reference"


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def load_tables(
    data_dir: Path = DATA_DIR, reference_dir: str | Path = REFERENCE_DIR
) -> Tables:
    """Read each GCF export from data_dir and each reference file from reference_dir, as strings.
    Blank cells become NaN; text such as 'NA' is kept."""
    tables = {
        m.file_name: _read(Path(data_dir) / m.file_name) for m in REGISTRY
    }
    tables.update(
        {
            m.file_name: _read(Path(reference_dir) / m.file_name)
            for m in REFERENCE
        }
    )
    return tables
