from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Iterable

import pandas as pd

from src.checks import config
from src.data_model.column import Column, CountryNames
from src.data_model.file_model import FileModel
from src.definitions.files import COUNTRY, MASTER, READINESS

Tables = dict[str, pd.DataFrame]
VIOLATION_COLS = ["table", "row", "key", "field", "value", "message"]


def get_table(t: Tables, model: FileModel) -> pd.DataFrame:
    """Helper to retrieve the dataframe of the corresponding FileModel data
    model.

    Args:
        t (Tables): Dictionary of all tables, keyed by their filename.
        model (FileModel): The FileModel data model to get the table for.

    Returns:
        pd.DataFrame: A DataFrame of the FileModel's data.
    """

    return t[model.file_name]


def get_empty_df() -> pd.DataFrame:
    """Helper to create an empty base dataframe of a violation results
    dataframe.

    Returns:
        pd.DataFrame: Empty base violation result dataframe.
    """
    return pd.DataFrame(columns=VIOLATION_COLS)


def concat_violations(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Helper to concatenate all violation results into a single dataframe.

    Args:
        frames (list[pd.DataFrame]): All violation results.

    Returns:
        pd.DataFrame: Conctenated single dataframe.
    """

    dfs = [df for df in frames if len(df)]
    return pd.concat(dfs, ignore_index=True) if dfs else get_empty_df()


def get_row_nums(index: pd.RangeIndex) -> list[int]:
    """Return a list of integers, corresponding to the row numbers of the
    indexed dataframe.

    Args:
        index (pd.RangeIndex): Index of a dataframe.

    Returns:
        list[int]: The row numbers of the dataframe, starting from 2 to skip
            the header row.
    """

    return [int(i) + 2 for i in index]


def get_labels(df: pd.DataFrame, model: FileModel) -> pd.Series:
    """Return a Series of the dataframe's primary key or reference column, or
    a series of None values if the dataframe has neither.

    Args:
        df (pd.DataFrame): The dataframe to extract labels for.
        model (FileModel): FileModel of the file to extract labels for.

    Returns:
        pd.Series: A series of the dataframe's primary key or reference column.
    """
    column = model.record_column
    return (
        df[column]
        if column is not None
        else pd.Series([None] * len(df), index=df.index)
    )


def create_violations_df(
    df: pd.DataFrame,
    mask: pd.Series,
    model: FileModel,
    field: str,
    message: str,
) -> pd.DataFrame:
    """Create a separate dataframe of the rows that violate a data validation
    rule.

    Args:
        df (pd.DataFrame): The complete, original dataframe.
        mask (pd.Series): A mask indicating the records violating a data
            validation rule.
        model (FileModel): A FileModel of the table with the violations.
        field (str): The field being checked for the violations.
        message (str): Description of the rule violation.

    Returns:
        pd.DataFrame: A dataframe of the rows violating a data validation rule.
    """

    mask = pd.Series(mask, index=df.index).fillna(False).astype(bool)
    bad = df.loc[mask]
    values = bad[field] if field in bad else [None] * len(bad)

    rows = get_row_nums(bad.index)
    n = len(rows)

    return pd.DataFrame(
        {
            "table": [model.file_name] * n,
            "row": rows,
            "key": get_labels(df=bad, model=model),
            "field": field,
            "value": list(values),
            "message": [message] * n,
        },
        columns=VIOLATION_COLS,
    )


def blank(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype("string").str.strip() == "")


def normalize_country(name) -> str | None:
    """Lower-case, drop a trailing '(the)', collapse spaces, apply COUNTRY_ALIASES."""
    if pd.isna(name):
        return None
    s = re.sub(r"\s*\(the\)\s*$", "", str(name).strip(), flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).casefold()
    return config.COUNTRY_ALIASES.get(s, s)


def split_countries(cell) -> list[str]:
    """Split a multi-valued country cell. Limitation: a name that contains a comma is split wrongly."""
    if pd.isna(cell):
        return []
    return [c for c in re.split(r"\s*,\s*", str(cell).strip()) if c]


def readiness_iso(t: Tables) -> pd.Series:
    """ISO3 of each readiness row's country (NaN where it does not resolve; a regional activity that
    lists several countries has no single one)."""
    return get_table(t, READINESS)["Country"].map(country_resolver(t))


def listed_names(cell, column: Column) -> list[str]:
    """The country names in one cell of a country-name column. A blank cell lists none: blanks are
    the mandatory-field check's business."""
    if column.country_names is CountryNames.MULTIPLE:
        return split_countries(cell)
    return [] if pd.isna(cell) else [str(cell)]


def country_resolver(t: Tables) -> Callable[[str], str | None]:
    """name -> ISO3, or None if the name is not a known country. One path for every table: the
    ISO 3166 master (with GCF's own spellings as aliases)."""
    lookup = master_lookup(t)
    return lambda name: lookup.get(fold_country(name))


MENTION_COLS = [
    "table",
    "row",
    "key",
    "field",
    "name",
    COUNTRY.key,
    "in_country_table",
]


def country_mentions(t: Tables, models: Iterable[FileModel]) -> pd.DataFrame:
    """One row per country name written in a country-name column of the given models, resolved to
    its ISO3 (NaN if unknown). `in_country_table` carries the column's declaration. Blank cells
    mention nothing. Both country rules, the reconciliations and the roles report start here."""
    resolve = country_resolver(t)
    rows = []
    for m in models:
        df = get_table(t, m)
        for col in m.country_name_columns:
            for row, label, cell in zip(
                get_row_nums(df.index), get_labels(df, m), df[col.name]
            ):
                rows += [
                    (
                        m.file_name,
                        row,
                        label,
                        col.name,
                        name,
                        resolve(name),
                        col.in_country_table,
                    )
                    for name in listed_names(cell, col)
                ]
    out = pd.DataFrame(rows, columns=MENTION_COLS)
    out["in_country_table"] = out["in_country_table"].astype(bool)
    return out


def mentions_as_violations(
    mentions: pd.DataFrame, message: str
) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "table": mentions["table"],
            "row": mentions["row"],
            "key": mentions["key"],
            "field": mentions["field"],
            "value": mentions["name"],
            "message": message,
        },
        columns=VIOLATION_COLS,
    ).reset_index(drop=True)


def country_pairs(t: Tables, model: FileModel) -> pd.DataFrame:
    """One row (row, ISO3) per record and known country the model's country-name columns list. A
    country listed twice in one record counts once. Records are told apart by row: readiness has no
    primary key."""
    m = country_mentions(t, [model])
    return (
        m.dropna(subset=[COUNTRY.key])[["row", COUNTRY.key]]
        .drop_duplicates()
        .reset_index(drop=True)
    )


def fold_country(name) -> str | None:
    """normalize_country plus accent stripping, so 'Cote d'Ivoire' and 'Côte d'Ivoire' match."""
    if pd.isna(name):
        return None
    decomposed = unicodedata.normalize("NFKD", str(name))
    return normalize_country(
        "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    )


def _name_variants(name: str) -> set[str]:
    """ISO inverts some names ('Korea, Republic of'); GCF writes them 'Republic of Korea (the)'
    or 'Bolivia (Plurinational State of)'. Return the spellings to match, with and without 'The'."""
    variants = {name}
    if "," in name:
        head, tail = (part.strip() for part in name.split(",", 1))
        variants |= {f"{tail} {head}", f"{head} ({tail})"}
    return variants | {
        re.sub(r"^the\s+", "", v, flags=re.IGNORECASE) for v in variants
    }


def master_lookup(t: Tables) -> dict[str, str]:
    """folded country name -> ISO3, from the country master plus GCF's own spellings in the
    country table (for names the master spells differently). Raises if one name maps to two ISO3."""
    lookup: dict[str, str] = {}
    conflicts: list[str] = []

    def add(name, iso3):
        key = fold_country(name)
        if key is not None and lookup.setdefault(key, iso3) != iso3:
            conflicts.append(f"{name!r}: {lookup[key]} and {iso3}")

    m = get_table(t, MASTER)
    for iso3, *names in zip(
        m[MASTER.key], m["Country Name"], m["Official Name"], m["Common Name"]
    ):
        for name in names:
            if pd.notna(name):
                for variant in _name_variants(name):
                    add(variant, iso3)
    c = get_table(t, COUNTRY)
    for name, iso3 in zip(c["Country Name"], c[COUNTRY.key]):
        add(name, iso3)
    if conflicts:
        raise ValueError(
            f"country names map to more than one ISO3: {conflicts}"
        )
    return lookup
