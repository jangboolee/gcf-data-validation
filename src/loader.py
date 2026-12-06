from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.checks.helpers import Tables
from src.definitions.files import REFERENCE, REGISTRY

DATA_DIR = Path(".") / "data"
REFERENCE_DIR = Path(".") / "reference"


def load_tables(
    data_dir: Path = DATA_DIR, reference_dir: str | Path = REFERENCE_DIR
) -> Tables:
    """Function to load the GCF export CSV files as DataFrames.

    Args:
        data_dir (Path, optional): Path containing the directory with the GCF
            data export CSV files. Defaults to DATA_DIR.
        reference_dir (str | Path, optional): Path containing the directory
            with the generated master country file. Defaults to REFERENCE_DIR.

    Returns:
        Tables: Dictionary of all tables, with filename as the key and a Pandas
            DataFrame as the value.
    """

    def _read(path: Path) -> pd.DataFrame:
        """Helper function to read in a CSV file into a Pandas DataFrame.

        Args:
            path (Path): Path of the CSV file to read.

        Returns:
            pd.DataFrame: The contents of the CSV file as a DataFrame.
        """

        return pd.read_csv(
            path, dtype=str, keep_default_na=False, na_values=[""]
        )

    # Initialize dataframe with all GCF export data files
    tables = {
        m.file_name: _read(Path(data_dir) / m.file_name) for m in REGISTRY
    }
    # Create entries for all reference files
    tables.update(
        {
            m.file_name: _read(Path(reference_dir) / m.file_name)
            for m in REFERENCE
        }
    )
    return tables
