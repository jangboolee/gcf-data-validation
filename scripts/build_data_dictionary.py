from __future__ import annotations

import io
from collections.abc import Iterable
from csv import DictWriter
from pathlib import Path

from src.data_model.column import Column, CountryNames, Kind
from src.data_model.file_model import FileModel
from src.definitions.files import ALL_MODELS

DEFAULT_PATH = Path("docs/data_dictionary.csv")
COLUMNS = [
    "table",
    "column",
    "position",
    "kind",
    "key",
    "required",
    "format",
    "allowed_values",
    "description",
]
VALUE_SEPARATOR = " | "


def get_column_data_format(model: FileModel, column: Column) -> str:
    """Function to get the expected data format of a FileModel's given column.

    Args:
        model (FileModel): A data model of a given file.
        column (Column): A Column instance from the file's data model.

    Returns:
        str: The expected data format for the file's column.
    """

    if column.kind is Kind.BOOLEAN:
        return "TRUE or FALSE"
    if column.kind is Kind.DATE:
        return column.date_format or ""
    if column.is_numeric:
        return "number >= 0"
    if column.pattern:
        return f"pattern {column.pattern}"
    if column.country_names is CountryNames.SINGLE:
        return "country name"
    if column.country_names is CountryNames.MULTIPLE:
        return "comma-separated country names"
    return "text"


def generate_column_dictionaries(model: FileModel) -> list[dict[str, str]]:
    """Function to generate a list of dictionaries for every column across a
    file.

    Args:
        model (FileModel): A data model of a given file.

    Returns:
        list[dict[str, str]]: List of dictionaries for all columns in a single
            file.
    """

    return [
        {
            "table": model.label,
            "column": column.name,
            "position": str(position),
            "kind": column.kind.value,
            "key": "primary"
            if column.name == model.key
            else "reference"
            if column.name == model.reference
            else "",
            "required": "FALSE" if column.optional else "TRUE",
            "format": get_column_data_format(model, column),
            "allowed_values": VALUE_SEPARATOR.join(column.allowed_values),
            "description": column.description,
        }
        for position, column in enumerate(model.columns, start=1)
    ]


def render_data_dictionary(models: Iterable[FileModel] = ALL_MODELS) -> str:
    """Function to render the data for the data dictionary in memory.

    Args:
        models (Iterable[FileModel], optional): Data models of all files.
            Defaults to ALL_MODELS.

    Raises:
        ValueError: Raises an error if duplicate tables are detected in the
            file registry.

    Returns:
        str: Contents of the rendered data dictionary.
    """

    # Get data models and labels of export files
    models = tuple(models)
    labels = [m.label for m in models]
    # Check if duplicate files exist in the registry
    if len(labels) != len(set(labels)):
        raise ValueError("duplicate table names in the registry")
    # Render a sorted list of column dictionaries for all files
    rows = sorted(
        (row for m in models for row in generate_column_dictionaries(m)),
        key=lambda row: (row["table"], int(row["position"])),
    )
    # Generate a in-memory text stream of the data dictionary contents
    buf = io.StringIO()
    writer = DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def build_data_dictionary(
    path: Path = DEFAULT_PATH, models: Iterable[FileModel] = ALL_MODELS
) -> bool:
    """Function to generate a CSV output of the data dictionary.

    Args:
        path (Path, optional): File path to save the output CSV. Defaults to
            DEFAULT_PATH.
        models (Iterable[FileModel], optional): The data models of all files.
            Defaults to ALL_MODELS.

    Returns:
        bool: True after completion.
    """

    # Ensure directory to save the data dictionary exists
    path.parent.mkdir(parents=True, exist_ok=True)
    # Generate the data dictionary CSV file
    path.write_text(
        render_data_dictionary(models), encoding="utf-8", newline=""
    )

    return True


def is_up_to_date(
    path: Path = DEFAULT_PATH, models: Iterable[FileModel] = ALL_MODELS
) -> bool:
    """Function to verify if the latest generated data dictionary file is
    up-to-date with the data dictionary generated in-memory.

    Args:
        path (Path, optional): Path of the latest generated data dictionary CSV
            file. Defaults to DEFAULT_PATH.
        models (Iterable[FileModel], optional): The data models of all files.
            Defaults to ALL_MODELS.

    Returns:
        bool: True if the file is up-to-date, False if not.
    """

    return path.exists() and path.read_text(
        encoding="utf-8"
    ) == render_data_dictionary(models)


def main() -> None:
    """Main function that generates the data dictionary if it is outdated."""

    if is_up_to_date():
        print("Data dictionary is already up-to-date.")
    else:
        build_data_dictionary()
        print("Data dictionary built.")


if __name__ == "__main__":
    main()
