from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Kind(Enum):
    """Enum class of the data type of a column."""

    TEXT = "text"
    BOOLEAN = "boolean"
    DATE = "date"
    COUNT = "count"
    AMOUNT = "amount"


class CountryNames(Enum):
    """Enum class of the type of country names a country name column can be:
    1. None: Not checked as a country name column (default).
    2. Single: One country name per cell.
    3. Multiple: Multiple comma-separated country names per cell.
    """

    NONE = "none"
    SINGLE = "single"
    MULTIPLE = "multiple"


def _check_date_format(name: str, fmt: str) -> None:
    """Helper to check if a date format of a date column resolves to a valid
    datetime object.

    Args:
        name (str): Column name.
        fmt (str): Date format of the date column.

    Raises:
        ValueError: First error if there is no "%" directive.
        ValueError: Second error if the format doesn't resolve to a valid date.
    """

    if "%" not in fmt:
        raise ValueError(
            f"{name}: date_format {fmt!r} contains no % directive"
        )
    sample = datetime(2001, 2, 3, 4, 5, 6)
    try:
        datetime.strptime(sample.strftime(fmt), fmt)
    except ValueError as exc:
        raise ValueError(
            f"{name}: date_format {fmt!r} is not a valid format ({exc})"
        ) from exc


@dataclass(frozen=True)
class Column:
    """Metadata of a single column of a file.

    Attributes:
        name (str): Column name.
        kind (Kind): Data type of the column.
        optional (bool, optional): True if the cell may be empty. Everything
            else is reported by the mandatory-field rule when blank. Defaults
            to False.
        country_names (CountryNames, optional): For text columns holding
            country names, one or several per cell, using the CountryNames
            enum. Defaults to CountryNames.None.
        in_country_table (bool, optional): For columns with country name(s),
            indicates if the column needs to be resolved to the countries in
            the country table.
        allowed_values (tuple[str, ...]): The closed tuple of values allowed in
            a text column. Defaults to ().
        pattern (str | None, optional): Regular expression the whole cell must
            match, for a text column. Defaults to None.
        date_format (str | None, optional): strptime format of a date column
            (required for dates, not allowed otherwise). Defaults to None.
        description (str, optional): Description of the column meaning.
            Published in the data dictionary. Defaults to "".
    """

    name: str
    kind: Kind = Kind.TEXT
    optional: bool = False
    country_names: CountryNames = CountryNames.NONE
    in_country_table: bool = False
    allowed_values: tuple[str, ...] = ()
    pattern: str | None = None
    date_format: str | None = None
    description: str = ""

    def __post_init__(self) -> None:
        """Column-level post-initialization validation checks."""

        # 00: Check that the column header exists
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("column name must be a non-empty string")
        # 01: Check that kind is defined using Kind enum
        if not isinstance(self.kind, Kind):
            raise TypeError(
                f"{self.name}: kind must be a Kind, got {self.kind!r}"
            )
        # 02: Check country_names is defined using CountryNames enum
        if not isinstance(self.country_names, CountryNames):
            raise TypeError(
                f"{self.name}: country_names must be a CountryNames, got {self.country_names!r}"
            )
        # 03: Check allowed_values is a tuple of strings
        if not isinstance(self.allowed_values, tuple) or not all(
            isinstance(v, str) for v in self.allowed_values
        ):
            raise TypeError(
                f"{self.name}: allowed_values must be a tuple of strings (a list is not hashable)"
            )
        # 04: Check date columns hold a defined date format
        if self.kind is Kind.DATE and not self.date_format:
            raise ValueError(f"{self.name}: date columns need a date_format")
        # 05: Check date format is defined only for date columns
        if self.kind is not Kind.DATE and self.date_format:
            raise ValueError(
                f"{self.name}: date_format applies to date columns only"
            )
        # 06: Check allowed_values, pattern, and country_names are applied to
        # only text columns
        if self.kind is not Kind.TEXT and (
            self.allowed_values
            or self.pattern
            or self.country_names is not CountryNames.NONE
        ):
            raise ValueError(
                f"{self.name}: allowed_values, pattern and country_names apply to text columns only"
            )
        # 07: Check in_country_table only applies to country-name columns
        if self.in_country_table and self.country_names is CountryNames.NONE:
            raise ValueError(
                f"{self.name}: in_country_table applies to country-name columns only"
            )
        # 08: Check columns with allowed_values is not a country name column
        if self.allowed_values and self.country_names is not CountryNames.NONE:
            raise ValueError(
                f"{self.name}: a column cannot have both allowed_values and country_names"
            )
        # 09: Check that regex patterns are not applied to allowed_values or
        # country names, and that the pattern is valid
        if self.pattern is not None:
            if (
                self.allowed_values
                or self.country_names is not CountryNames.NONE
            ):
                raise ValueError(
                    f"{self.name}: a column has one of allowed_values, pattern and country_names"
                )
            try:
                re.compile(self.pattern)
            except re.error as exc:
                raise ValueError(
                    f"{self.name}: pattern is not a valid regex ({exc})"
                ) from exc
        # 10: Check for duplicates in allowed values
        if len(set(self.allowed_values)) != len(self.allowed_values):
            raise ValueError(
                f"{self.name}: allowed_values contains duplicates"
            )
        # 11: Check that date formats are valid formats
        if self.date_format:
            _check_date_format(self.name, self.date_format)

    @property
    def is_numeric(self) -> bool:
        """Property to define numeric columns holding counts or amounts.

        Returns:
            bool: True if numeric, false if not.
        """

        return self.kind in (Kind.COUNT, Kind.AMOUNT)
