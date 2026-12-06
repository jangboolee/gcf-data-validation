"""Reconciliation checks between the GCF tables, and against published headline figures.

A difference is not automatically an error: it can come from cut-off dates, definitions
(for example how a multi-country project is allocated) or rounding. Report differences
together with the data date and the likely reason.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.checks.helpers import Tables, country_pairs, get_table
from src.data_model.file_model import FileModel
from src.definitions.files import COUNTRY, ENTITY, PROJECT, READINESS


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def _within(a: pd.Series, b: pd.Series, rel_tol: float) -> pd.Series:
    return (a - b).abs() <= rel_tol * np.maximum(a.abs(), b.abs())


def entity_reconciliation(t: Tables, rel_tol: float = 0.005) -> pd.DataFrame:
    """Entity '# Approved' and 'FA Financing' against the project table, grouped by entity.

    rel_tol allows for rounding: the exports show some amounts with three significant digits.
    """
    p = get_table(t, PROJECT)
    p = p.assign(fa=_num(p["FA Financing"]))
    from_projects = (
        p.groupby("Entity")
        .agg(projects_n=(PROJECT.key, "nunique"), projects_fa=("fa", "sum"))
        .reset_index()
    )
    e = get_table(t, ENTITY)
    from_entities = pd.DataFrame(
        {
            "Entity": e[ENTITY.key],
            "entities_n": _num(e["# Approved"]),
            "entities_fa": _num(e["FA Financing"]),
        }
    )
    m = from_entities.merge(
        from_projects, on="Entity", how="outer", indicator="found_in"
    )
    m["found_in"] = m["found_in"].map(
        {
            "both": "both",
            "left_only": "entities only",
            "right_only": "projects only",
        }
    )
    for col in ("entities_n", "entities_fa", "projects_n", "projects_fa"):
        m[col] = m[col].fillna(0)
    m["count_diff"] = m["entities_n"] - m["projects_n"]
    m["fa_diff"] = m["entities_fa"] - m["projects_fa"]
    m["count_match"] = m["count_diff"] == 0
    m["fa_within_tolerance"] = _within(
        m["entities_fa"], m["projects_fa"], rel_tol
    )
    return m


def _country_count_reconciliation(
    t: Tables, model: FileModel, country_count_col: str, count_name: str
) -> pd.DataFrame:
    """A country-table count against the number of records of `model` that list the country."""
    counts = (
        country_pairs(t, model)
        .groupby(COUNTRY.key)
        .size()
        .rename(count_name)
        .reset_index()
    )
    c = get_table(t, COUNTRY)
    c = c[[COUNTRY.key, "Country Name"]].assign(
        countries_n=_num(c[country_count_col])
    )
    m = c.merge(counts, on=COUNTRY.key, how="left")
    m[count_name] = m[count_name].fillna(0)
    m["count_diff"] = m["countries_n"] - m[count_name]
    m["count_match"] = m["count_diff"] == 0
    return m


def country_reconciliation(t: Tables) -> pd.DataFrame:
    """Country '# FA' against the number of projects that list the country.

    Amounts are not compared: how GCF allocates a multi-country project across countries
    is unknown here, so state that as a limitation instead of guessing.
    """
    return _country_count_reconciliation(t, PROJECT, "# FA", "projects_n")


def readiness_reconciliation(t: Tables) -> pd.DataFrame:
    """Country '# RP' against the number of readiness activities that list the country.

    A regional activity lists several countries and counts once for each. Amounts are not
    compared, for the same reason as in country_reconciliation. Activities with no country
    cannot be attributed to any country, so they are in neither side of this comparison.
    """
    return _country_count_reconciliation(t, READINESS, "# RP", "readiness_n")


def compare_to_published(
    label: str,
    computed: float,
    published: float,
    as_of: str,
    source: str,
    rel_tol: float = 0.005,
) -> dict:
    """One row for the reconciliation table: your figure against a published headline figure."""
    diff = computed - published
    return {
        "measure": label,
        "computed": computed,
        "published": published,
        "difference": diff,
        "relative_difference": diff / published if published else np.nan,
        "within_tolerance": abs(diff)
        <= rel_tol * max(abs(computed), abs(published)),
        "published_as_of": as_of,
        "source": source,
    }
