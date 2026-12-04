from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from src.data_model.column import Column, CountryNames, Kind


@dataclass(frozen=True)
class FileModel:
    """Metadata of one CSV export.

    Attributes:
        file_name: Name of the CSV file, for example 'readiness.csv'.
        key: Name of the primary-key column.
        columns: Every column, in the order of the file.
        key_pattern: Regular expression the whole key must match (None: no format check).
        description: What one row of the file represents; published in the data dictionary.

    Everything the checks need (which columns are numeric, dates, flags, ...) is derived from
    ``columns`` by the properties below, so a fact about a column is declared once, on the Column.
    """

    file_name: str
    key: str
    columns: tuple[Column, ...]
    key_pattern: str | None = None
    description: str = ""

    def __post_init__(self) -> None:
        if not self.file_name.strip():
            raise ValueError("file_name must not be empty")
        if not isinstance(self.columns, tuple) or not self.columns:
            raise ValueError(
                f"{self.file_name}: columns must be a non-empty tuple of Column"
            )
        if not all(isinstance(c, Column) for c in self.columns):
            raise TypeError(
                f"{self.file_name}: columns must all be Column instances"
            )

        names = self.column_names
        duplicated = sorted({n for n in names if names.count(n) > 1})
        if duplicated:
            raise ValueError(
                f"{self.file_name}: duplicate column names: {duplicated}"
            )
        if self.key not in names:
            raise ValueError(
                f"{self.file_name}: key {self.key!r} is not in columns"
            )
        key_column = self.get_column_by_name(self.key)
        if key_column.kind is not Kind.TEXT or key_column.optional:
            raise ValueError(
                f"{self.file_name}: key {self.key!r} must be a required text column"
            )
        if self.key_pattern is not None:
            try:
                re.compile(self.key_pattern)
            except re.error as exc:
                raise ValueError(
                    f"{self.file_name}: key_pattern is not a valid regex ({exc})"
                ) from exc

    @property
    def label(self) -> str:
        """'projects.csv' -> 'projects'."""
        return Path(self.file_name).stem

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(c.name for c in self.columns)

    @property
    def key_column(self) -> Column:
        return self.get_column_by_name(self.key)

    def get_column_by_name(self, name: str) -> Column:
        for c in self.columns:
            if c.name == name:
                return c
        raise KeyError(
            f"{self.file_name}: no column {name!r}; columns are {list(self.column_names)}"
        )

    def get_columns_by_kind(self, *kinds: Kind) -> tuple[Column, ...]:
        return tuple(c for c in self.columns if c.kind in kinds)

    @property
    def numeric_columns(self) -> tuple[Column, ...]:
        """Counts and amounts."""
        return self.get_columns_by_kind(Kind.COUNT, Kind.AMOUNT)

    @property
    def amount_columns(self) -> tuple[Column, ...]:
        return self.get_columns_by_kind(Kind.AMOUNT)

    @property
    def bool_columns(self) -> tuple[Column, ...]:
        return self.get_columns_by_kind(Kind.BOOLEAN)

    @property
    def date_columns(self) -> tuple[Column, ...]:
        return self.get_columns_by_kind(Kind.DATE)

    @property
    def controlled_columns(self) -> tuple[Column, ...]:
        """Columns restricted to a closed list of values."""
        return tuple(c for c in self.columns if c.allowed_values)

    @property
    def country_name_columns(self) -> tuple[Column, ...]:
        return tuple(
            c for c in self.columns if c.country_names is not CountryNames.NONE
        )

    @property
    def required_columns(self) -> tuple[Column, ...]:
        return tuple(c for c in self.columns if not c.optional)
