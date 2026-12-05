from __future__ import annotations

import pandas as pd

from src.checks.helpers import (
    VIOLATION_COLS,
    Tables,
    blank,
    concat,
    empty,
    table,
    violations,
)
from src.definitions.files import REGISTRY

_SCI = r"^\s*[+-]?\d+(?:\.\d+)?[eE][+-]?\d+\s*$"


def expected_columns_present(t: Tables) -> pd.DataFrame:
    rows = [
        (m.file_name, 1, "(header)", col, None, "expected column is missing")
        for m in REGISTRY
        for col in m.column_names
        if col not in table(t, m).columns
    ]
    return pd.DataFrame(rows, columns=VIOLATION_COLS) if rows else empty()


def primary_keys_unique_and_present(t: Tables) -> pd.DataFrame:
    """Files without a primary key (readiness) are skipped: see duplicate_rows for what they get."""
    out = []
    for m in REGISTRY:
        if not m.has_key:
            continue
        df = table(t, m)
        out.append(
            violations(df, blank(df[m.key]), m, m.key, "key is missing")
        )
        out.append(
            violations(
                df,
                df[m.key].duplicated(keep=False) & df[m.key].notna(),
                m,
                m.key,
                "key is duplicated",
            )
        )
    return concat(out)


def formats_valid(t: Tables) -> pd.DataFrame:
    """Every column with a pattern must match it. A blank cell fails, unless the column is optional."""
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.pattern_columns:
            ok = (
                df[col.name]
                .fillna("")
                .astype("string")
                .str.strip()
                .str.fullmatch(col.pattern)
            )
            ok = ok.fillna(False).astype(bool) | (
                blank(df[col.name]) if col.optional else False
            )
            out.append(
                violations(
                    df,
                    ~ok,
                    m,
                    col.name,
                    f"value does not match pattern {col.pattern}",
                )
            )
    return concat(out)


def duplicate_rows(t: Tables) -> pd.DataFrame:
    """A row identical to another in every column, in any file. Readiness has no primary key, so
    this is its only uniqueness check. Both copies are reported; the rows may be genuine repeats."""
    out = []
    for m in REGISTRY:
        df = table(t, m)
        out.append(
            violations(
                df,
                df.duplicated(keep=False),
                m,
                "(row)",
                "row is identical to another row in every column",
            )
        )
    return concat(out)


def numeric_fields_valid(t: Tables) -> pd.DataFrame:
    """Numeric, non-negative and not in scientific notation. Blank cells are left to the
    mandatory-field check, so a missing value is reported once."""
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.numeric_columns:
            raw = df[col.name]
            num = pd.to_numeric(raw, errors="coerce")
            out.append(
                violations(
                    df,
                    raw.notna() & num.isna(),
                    m,
                    col.name,
                    "value is not numeric",
                )
            )
            out.append(
                violations(df, num < 0, m, col.name, "value is negative")
            )
            sci = (
                raw.fillna("").astype("string").str.contains(_SCI, regex=True)
            )
            out.append(
                violations(
                    df,
                    sci,
                    m,
                    col.name,
                    "stored in scientific notation (not full precision); use the raw export",
                )
            )
    return concat(out)


def flags_boolean(t: Tables) -> pd.DataFrame:
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.bool_columns:
            ok = (
                df[col.name]
                .astype("string")
                .str.strip()
                .str.upper()
                .isin(["TRUE", "FALSE"])
            )
            out.append(
                violations(df, ~ok, m, col.name, "flag is not TRUE or FALSE")
            )
    return concat(out)


def controlled_lists(t: Tables) -> pd.DataFrame:
    """Values must be in the model's expected_values. Blank cells are left to the mandatory-field check."""
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.controlled_columns:
            allowed = col.allowed_values
            ok = df[col.name].isna() | df[col.name].astype(
                "string"
            ).str.strip().isin(list(allowed))
            out.append(
                violations(
                    df,
                    ~ok,
                    m,
                    col.name,
                    f"value not in expected values {sorted(allowed)}",
                )
            )
    return concat(out)


def required_fields_populated(t: Tables) -> pd.DataFrame:
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.required_columns:
            if col.name not in df.columns:
                continue
            out.append(
                violations(
                    df,
                    blank(df[col.name]),
                    m,
                    col.name,
                    "required field is empty",
                )
            )
    return concat(out)


def approved_date_valid(t: Tables) -> pd.DataFrame:
    """Every date column declared in the models (today only Readiness.Approved Date), parsed with
    the column's own date_format."""
    today = pd.Timestamp.today().normalize()
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.date_columns:
            parsed = pd.to_datetime(
                df[col.name], format=col.date_format, errors="coerce"
            )
            out.append(
                violations(
                    df,
                    parsed.isna(),
                    m,
                    col.name,
                    f"date is missing or does not match '{col.date_format}'",
                )
            )
            out.append(
                violations(
                    df, parsed > today, m, col.name, "date is in the future"
                )
            )
    return concat(out)
