from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from src.data_model.column import Column, CountryNames, Kind


@dataclass(frozen=True)
class FileModel:
    """Metadata of one CSV export.

    Attributes:
        file_name (str): Name of the CSV file.
        key (str | None): Name of the primary-key column, or None for a file
            that has none.
        columns (tuple[Column, ...]): Every column, in the order of the file.
        reference (str | None, optional): For a file without a key, the column
            that names a record in reports. Does not need to be unique and can
            be NULL. Defaults to None.
        description (str, Optional): What one row of the file represents;
            published in the data dictionary. Defaults to "".
    """

    file_name: str
    key: str | None
    columns: tuple[Column, ...]
    reference: str | None = None
    description: str = ""

    def __post_init__(self) -> None:
        """File-level post-initialization validation checks."""

        # 00: Check that the file name exists
        if not self.file_name.strip():
            raise ValueError("file_name must not be empty")
        # 01: Check that the file has column definitions
        if not isinstance(self.columns, tuple) or not self.columns:
            raise ValueError(
                f"{self.file_name}: columns must be a non-empty tuple of Column"
            )
        # 02: Check that all defined columns are Column instances
        if not all(isinstance(c, Column) for c in self.columns):
            raise TypeError(
                f"{self.file_name}: columns must all be Column instances"
            )
        # 03: Check for duplicated column names
        names = self.column_names
        duplicated = sorted({n for n in names if names.count(n) > 1})
        if duplicated:
            raise ValueError(
                f"{self.file_name}: duplicate column names: {duplicated}"
            )
        # For files with a defined primary key
        if self.key is not None:
            # 04: Check that the key is defined as a column
            if self.key not in names:
                raise ValueError(
                    f"{self.file_name}: key {self.key!r} is not in columns"
                )
            # 05: Check that the primary key column is text and mandatory
            key_column = self.get_column_by_name(self.key)
            if key_column.kind is not Kind.TEXT or key_column.optional:
                raise ValueError(
                    f"{self.file_name}: key {self.key!r} must be a required text column"
                )
            # 06: Check that files with primary keys don't have reference keys
            if self.reference is not None:
                raise ValueError(
                    f"{self.file_name}: a file with a primary key needs no reference column"
                )
        # For files with a refence key column
        elif self.reference is not None:
            # 07: Check that the reference key column is defined as a column
            if self.reference not in names:
                raise ValueError(
                    f"{self.file_name}: reference {self.reference!r} is not in columns"
                )
            # 08: Check that the reference key column is text
            if (
                self.get_column_by_namecolumn(self.reference).kind
                is not Kind.TEXT
            ):
                raise ValueError(
                    f"{self.file_name}: reference {self.reference!r} must be a text column"
                )

    @property
    def label(self) -> str:
        """Property of the file name, without the file extension.

        Returns:
            str: The file name without the file extension.
        """

        return Path(self.file_name).stem

    @property
    def column_names(self) -> tuple[str, ...]:
        """Property of the column names.

        Returns:
            tuple[str, ...]: Tuple of column names.
        """
        return tuple(c.name for c in self.columns)

    @property
    def has_key(self) -> bool:
        """Property that shows if the file has a primary key defined.

        Returns:
            bool: True if PK is defined, False if not.
        """
        return self.key is not None

    @property
    def key_column(self) -> Column | None:
        """Property of the primary key name, if applicable.

        Returns:
            Column | None: The column name of the primary key, None if the file
                has no primary key.
        """
        return (
            self.get_column_by_name(self.key) if self.key is not None else None
        )

    @property
    def record_column(self) -> str | None:
        """Property showing the column that identifies each row of the file.

        Returns:
            str | None: The primary key if defined, the reference key if not.
        """
        return self.key if self.key is not None else self.reference

    def get_column_by_name(self, name: str) -> Column:
        """Method to return the Column object of a file based on the column
        name.

        Args:
            name (str): Column name.

        Raises:
            KeyError: Error if the column name is not found within the file.

        Returns:
            Column: The Column data model of the column.
        """

        for c in self.columns:
            if c.name == name:
                return c
        raise KeyError(
            f"{self.file_name}: no column {name!r}; columns are {list(self.column_names)}"
        )

    def get_columns_by_kind(self, *kinds: Kind) -> tuple[Column, ...]:
        """Method to return a tuple of Column objects of a file based on the
        column Kinds.

        Returns:
            tuple[Column, ...]: Tuple of Column objects of the defined Kind.
        """

        return tuple(c for c in self.columns if c.kind in kinds)

    @property
    def numeric_columns(self) -> tuple[Column, ...]:
        """Property to return the numeric columns of a file.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for numeric columns.
        """
        return self.get_columns_by_kind(Kind.COUNT, Kind.AMOUNT)

    @property
    def amount_columns(self) -> tuple[Column, ...]:
        """Property to return the amount columns of a file.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for amount columns.
        """
        return self.get_columns_by_kind(Kind.AMOUNT)

    @property
    def bool_columns(self) -> tuple[Column, ...]:
        """Property to return the Boolean columns of a file.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for Boolean columns.
        """
        return self.get_columns_by_kind(Kind.BOOLEAN)

    @property
    def date_columns(self) -> tuple[Column, ...]:
        """Property to return the date columns of a file.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for date columns.
        """
        return self.get_columns_by_kind(Kind.DATE)

    @property
    def controlled_columns(self) -> tuple[Column, ...]:
        """Property to return controlled columns with restricted values.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for controlled columns.
        """
        return tuple(c for c in self.columns if c.allowed_values)

    @property
    def pattern_columns(self) -> tuple[Column, ...]:
        """Property to return columns with a defined regex pattern.

        Returns:
            tuple[Column, ...]: Tuple of Column objects with regex patterns.
        """
        return tuple(c for c in self.columns if c.pattern is not None)

    @property
    def country_name_columns(self) -> tuple[Column, ...]:
        """Property to return columns with country names.

        Returns:
            tuple[Column, ...]: Tuple of Column objects with country names.
        """
        return tuple(
            c for c in self.columns if c.country_names is not CountryNames.NONE
        )

    @property
    def country_table_columns(self) -> tuple[Column, ...]:
        """Property to return columns with country names that need to be
        resolved against the country.csv file of GCF countries.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for country name
                columns that need to be resolved against country.csv.
        """
        return tuple(
            c for c in self.country_name_columns if c.in_country_table
        )

    @property
    def required_columns(self) -> tuple[Column, ...]:
        """Property to return mandatory columns.

        Returns:
            tuple[Column, ...]: Tuple of Column objects for required columns.
        """
        return tuple(c for c in self.columns if not c.optional)
