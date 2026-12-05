from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Kind(str, Enum):
    """What a column holds. The kind decides which checks apply to it."""

    TEXT = "text"
    BOOLEAN = "boolean"
    DATE = "date"
    COUNT = "count"
    AMOUNT = "amount"


class CountryNames(str, Enum):
    """Whether a text column holds country names that must resolve to an ISO3
    in the country table."""

    NONE = "none"
    SINGLE = "single"  # one country name per cell
    MULTIPLE = "multiple"  # comma-separated names in one cell


def _check_date_format(name: str, fmt: str) -> None:
    """Reject formats that cannot round-trip, such as a typo ('%Q') or no directive at all."""
    if "%" not in fmt:
        raise ValueError(
            f"{name}: date_format {fmt!r} contains no % directive"
        )
    sample = datetime(2001, 2, 3, 4, 5, 6)
    try:
        datetime.strptime(sample.strftime(fmt), fmt)
    except ValueError as exc:
        raise ValueError(
            f"{name}: date_format {fmt!r} is not a valid strptime format ({exc})"
        ) from exc


@dataclass(frozen=True)
class Column:
    """Metadata of one column of a file.

    Attributes:
        name: Header of the column in the CSV export.
        kind: What the column holds (Kind).
        optional: True if the cell may be empty. Everything else is reported by the
            mandatory-field rule when blank.
        country_names: For text columns holding country names, one or several per cell.
        allowed_values: The closed list of values allowed in a text column (empty: not restricted).
        pattern: Regular expression the whole cell must match, for a text column (None: no format check).
        date_format: strptime format of a date column (required for dates, not allowed otherwise).
        description: What the column means; this is what the data dictionary publishes.
    """

    name: str
    kind: Kind = Kind.TEXT
    optional: bool = False
    country_names: CountryNames = CountryNames.NONE
    in_country_table: bool = False
    allowed_values: tuple[str, ...] = ()
    pattern: str | None = None
    date_format: str | None = None  # required when kind is DATE
    description: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("column name must be a non-empty string")
        if not isinstance(self.kind, Kind):
            raise TypeError(
                f"{self.name}: kind must be a Kind, got {self.kind!r}"
            )
        if not isinstance(self.country_names, CountryNames):
            raise TypeError(
                f"{self.name}: country_names must be a CountryNames, got {self.country_names!r}"
            )
        if not isinstance(self.allowed_values, tuple) or not all(
            isinstance(v, str) for v in self.allowed_values
        ):
            raise TypeError(
                f"{self.name}: allowed_values must be a tuple of strings (a list is not hashable)"
            )

        if self.kind is Kind.DATE and not self.date_format:
            raise ValueError(f"{self.name}: date columns need a date_format")
        if self.kind is not Kind.DATE and self.date_format:
            raise ValueError(
                f"{self.name}: date_format applies to date columns only"
            )
        if self.kind is not Kind.TEXT and (
            self.allowed_values
            or self.pattern
            or self.country_names is not CountryNames.NONE
        ):
            raise ValueError(
                f"{self.name}: allowed_values, pattern and country_names apply to text columns only"
            )
        if self.in_country_table and self.country_names is CountryNames.NONE:
            raise ValueError(
                f"{self.name}: in_country_table applies to country-name columns only"
            )
        if self.allowed_values and self.country_names is not CountryNames.NONE:
            raise ValueError(
                f"{self.name}: a column cannot have both allowed_values and country_names"
            )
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
        if len(set(self.allowed_values)) != len(self.allowed_values):
            raise ValueError(
                f"{self.name}: allowed_values contains duplicates"
            )
        if self.date_format:
            _check_date_format(self.name, self.date_format)

    @property
    def is_numeric(self) -> bool:
        return self.kind in (Kind.COUNT, Kind.AMOUNT)
