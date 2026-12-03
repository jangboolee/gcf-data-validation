from __future__ import annotations

from collections.abc import Iterable
from csv import DictWriter
from datetime import date
from pathlib import Path

from src.definitions.files import MASTER
from src.loader import REFERENCE_DIR

SOURCE = "pycountry (ISO 3166-1)"
DEFAULT_PATH = REFERENCE_DIR / MASTER.file_name


def get_master_country_data(
    countries: Iterable, source: str, version: str, retrieved: str
) -> list[dict[str, str]]:
    """Function to get data for the master country reference file based on
    pycountry.

    Args:
        countries (Iterable): Generator of countries from pycountry.
        source (str): Name of data source.
        version (str): Version of pycountry used.
        retrieved (str): Today's date, used for date of data retrieval .

    Raises:
        ValueError: Raises error if duplicate countries are found.

    Returns:
        list[dict[str, str]]: List of dictionaries, with one country per row.
    """

    # Build row of existing countries using pycountry
    rows = [
        {
            "ISO3": c.alpha_3,
            "Country Name": c.name,
            "Official Name": getattr(c, "official_name", "") or "",
            "Common Name": getattr(c, "common_name", "") or "",
            "Source": source,
            "Source Version": version,
            "Retrieved": retrieved,
        }
        for c in countries
    ]

    # Sort countries by ISO3
    rows.sort(key=lambda r: r["ISO3"])
    # Check for primary key (ISO3) duplication
    if len({r["ISO3"] for r in rows}) != len(rows):
        raise ValueError("duplicate ISO3 in the source")
    return rows


def create_reference_file(file_path: Path, rows: list[dict[str, str]]) -> bool:
    """Function to create a master country reference file.

    Args:
        file_path (Path): Path to use for reference file creation.
        rows (list[dict[str, str]]): Rows of country-level data.

    Returns:
        bool: True after completion.
    """

    # Ensure folder structure for the reference file exists
    file_path.parent.mkdir(parents=True, exist_ok=True)
    # Create the master country reference file
    with file_path.open(mode="w", encoding="utf-8", newline="") as f:
        writer = DictWriter(
            f=f, fieldnames=list(MASTER.column_names), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rowdicts=rows)

    print(f"Master country reference file created at: {file_path}")

    return True


def main() -> None:
    """Main method to execute all functions."""

    from importlib.metadata import version

    import pycountry

    # Get data for master country file
    rows = get_master_country_data(
        countries=pycountry.countries,
        source=SOURCE,
        version=version(distribution_name="pycountry"),
        retrieved=date.today().isoformat(),
    )
    # Generate master country reference file
    create_reference_file(file_path=DEFAULT_PATH, rows=rows)


if __name__ == "__main__":
    main()
