from __future__ import annotations

import re
import unicodedata

import pandas as pd

from src.checks import config
from src.data_model.column import CountryNames
from src.data_model.file_model import FileModel
from src.definitions.files import COUNTRY, MASTER, READINESS

Tables = dict[str, pd.DataFrame]  # keyed by FileModel.file_name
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
    df: pd.DataFrame, mask, model: FileModel, field: str | None, message: str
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


def country_lookup(t: Tables) -> dict[str, str]:
    """normalised country name -> ISO3, from the country table."""
    c = table(t, COUNTRY)
    return {
        normalize_country(n): iso
        for n, iso in zip(c["Country Name"], c[COUNTRY.key])
    }


def split_countries(cell) -> list[str]:
    """Split a multi-valued country cell. Limitation: a name that contains a comma is split wrongly."""
    if pd.isna(cell):
        return []
    return [c for c in re.split(r"\s*,\s*", str(cell).strip()) if c]


def readiness_iso(t: Tables) -> pd.Series:
    """ISO3 of each readiness row's country (NaN where it does not resolve)."""
    return (
        table(t, READINESS)["Country"]
        .map(normalize_country)
        .map(country_lookup(t))
    )


def country_pairs(t: Tables, model: FileModel) -> pd.DataFrame:
    """One row (row, ISO3) per record and country listed in the model's country-name columns.

    Names are resolved against the country table; names that do not resolve are dropped (rule V03
    reports them). A country listed twice in one record counts once. Records are told apart by row:
    readiness has no primary key."""
    lookup = country_lookup(t)
    df = table(t, model)
    pairs = []
    for row, *cells in zip(
        sheet_rows(df.index), *(df[c.name] for c in model.country_name_columns)
    ):
        for col, cell in zip(model.country_name_columns, cells):
            names = (
                split_countries(cell)
                if col.country_names is CountryNames.MULTIPLE
                else ([] if pd.isna(cell) else [cell])
            )
            pairs += [(row, lookup.get(normalize_country(n))) for n in names]
    out = (
        pd.DataFrame(pairs, columns=["row", COUNTRY.key])
        .dropna(subset=[COUNTRY.key])
        .drop_duplicates()
    )
    return out.reset_index(drop=True)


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
