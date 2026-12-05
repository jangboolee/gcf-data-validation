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


def table(t: Tables, model: FileModel) -> pd.DataFrame:
    return t[model.file_name]


def empty() -> pd.DataFrame:
    return pd.DataFrame(columns=VIOLATION_COLS)


def concat(frames: list[pd.DataFrame]) -> pd.DataFrame:
    frames = [f for f in frames if len(f)]
    return pd.concat(frames, ignore_index=True) if frames else empty()


def sheet_rows(index) -> list[int]:
    """DataFrame index (0..n-1) -> spreadsheet row numbers: the header is row 1, the first record row 2."""
    return [int(i) + 2 for i in index]


def record_labels(df: pd.DataFrame, model: FileModel) -> pd.Series:
    """The primary key of each record, or its reference column, or None."""
    column = model.record_column
    return (
        df[column]
        if column is not None
        else pd.Series([None] * len(df), index=df.index)
    )


def frame(table_name, rows, keys, field, values, message) -> pd.DataFrame:
    n = len(rows)
    return pd.DataFrame(
        {
            "table": [table_name] * n,
            "row": list(rows),
            "key": list(keys),
            "field": [field] * n,
            "value": list(values),
            "message": [message] * n,
        },
        columns=VIOLATION_COLS,
    )


def violations(
    df: pd.DataFrame, mask, model: FileModel, field: str, message: str
) -> pd.DataFrame:
    mask = pd.Series(mask, index=df.index).fillna(False).astype(bool)
    bad = df.loc[mask]
    values = bad[field] if field in bad else [None] * len(bad)
    return frame(
        model.file_name,
        sheet_rows(bad.index),
        record_labels(bad, model),
        field,
        values,
        message,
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
    return table(t, READINESS)["Country"].map(country_resolver(t))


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
        df = table(t, m)
        for col in m.country_name_columns:
            for row, label, cell in zip(
                sheet_rows(df.index), record_labels(df, m), df[col.name]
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

    m = table(t, MASTER)
    for iso3, *names in zip(
        m[MASTER.key], m["Country Name"], m["Official Name"], m["Common Name"]
    ):
        for name in names:
            if pd.notna(name):
                for variant in _name_variants(name):
                    add(variant, iso3)
    c = table(t, COUNTRY)
    for name, iso3 in zip(c["Country Name"], c[COUNTRY.key]):
        add(name, iso3)
    if conflicts:
        raise ValueError(
            f"country names map to more than one ISO3: {conflicts}"
        )
    return lookup
