from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.data_model.column import Column, CountryNames, Kind


@dataclass(frozen=True)
class FileModel:
    """Metadata of one CSV export.

    Attributes:
        file_name: Name of the CSV file, for example 'readiness.csv'.
        key: Name of the primary-key column, or None for a file that has none. Declared explicitly
            so that having no key is a decision, not an omission.
        columns: Every column, in the order of the file.
        reference: For a file without a key, the column that names a record in reports. It need not
            be unique or present, so it never identifies a row: the row number does.
        description: What one row of the file represents; published in the data dictionary.

    Everything the checks need (which columns are numeric, dates, flags, ...) is derived from
    ``columns`` by the properties below, so a fact about a column is declared once, on the Column.
    """

    file_name: str
    key: str | None
    columns: tuple[Column, ...]
    reference: str | None = None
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
        if self.key is not None:
            if self.key not in names:
                raise ValueError(
                    f"{self.file_name}: key {self.key!r} is not in columns"
                )
            key_column = self.column(self.key)
            if key_column.kind is not Kind.TEXT or key_column.optional:
                raise ValueError(
                    f"{self.file_name}: key {self.key!r} must be a required text column"
                )
            if self.reference is not None:
                raise ValueError(
                    f"{self.file_name}: a file with a primary key needs no reference column"
                )
        elif self.reference is not None:
            if self.reference not in names:
                raise ValueError(
                    f"{self.file_name}: reference {self.reference!r} is not in columns"
                )
            if self.column(self.reference).kind is not Kind.TEXT:
                raise ValueError(
                    f"{self.file_name}: reference {self.reference!r} must be a text column"
                )

    @property
    def label(self) -> str:
        """'projects.csv' -> 'projects'."""
        return Path(self.file_name).stem

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(c.name for c in self.columns)

    @property
    def has_key(self) -> bool:
        return self.key is not None

    @property
    def key_column(self) -> Column | None:
        return self.column(self.key) if self.key is not None else None

    @property
    def record_column(self) -> str | None:
        """The column that names a record in reports: the key, else the reference, else none."""
        return self.key if self.key is not None else self.reference

    def column(self, name: str) -> Column:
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
    def pattern_columns(self) -> tuple[Column, ...]:
        """Columns whose cells must match a regular expression."""
        return tuple(c for c in self.columns if c.pattern is not None)

    @property
    def country_name_columns(self) -> tuple[Column, ...]:
        return tuple(
            c for c in self.columns if c.country_names is not CountryNames.NONE
        )

    @property
    def country_table_columns(self) -> tuple[Column, ...]:
        """Country-name columns whose countries must also be records of the country table."""
        return tuple(
            c for c in self.country_name_columns if c.in_country_table
        )

    @property
    def required_columns(self) -> tuple[Column, ...]:
        return tuple(c for c in self.columns if not c.optional)
