"""Checks that compare one file with another (references, flags, codes)."""

from __future__ import annotations

import pandas as pd

from src.checks.helpers import (
    Tables,
    concat,
    country_lookup,
    empty,
    fold_country,
    frame,
    master_lookup,
    normalize_country,
    readiness_iso,
    record_labels,
    sheet_rows,
    split_countries,
    table,
    violations,
)
from src.data_model.column import CountryNames
from src.definitions.files import COUNTRY, ENTITY, PROJECT, READINESS, REGISTRY


def countries_resolve(t: Tables) -> pd.DataFrame:
    lookup = country_lookup(t)
    msg = "country name does not resolve to an ISO3 in the country table"
    out = []
    for m in REGISTRY:
        df = table(t, m)
        for col in m.country_name_columns:
            if col.country_names is CountryNames.MULTIPLE:
                rows = [
                    (i, k, n)
                    for i, k, cell in zip(
                        sheet_rows(df.index),
                        record_labels(df, m),
                        df[col.name],
                    )
                    for n in split_countries(cell)
                    if normalize_country(n) not in lookup
                ]
                out.append(
                    frame(
                        m.file_name,
                        [i for i, _, _ in rows],
                        [k for _, k, _ in rows],
                        col.name,
                        [n for _, _, n in rows],
                        msg,
                    )
                )
            else:
                out.append(
                    violations(
                        df,
                        ~df[col.name]
                        .map(normalize_country)
                        .isin(list(lookup)),
                        m,
                        col.name,
                        msg,
                    )
                )
    return concat(out)


def project_entity_exists(t: Tables) -> pd.DataFrame:
    p = table(t, PROJECT)
    return violations(
        p,
        ~p["Entity"].isin(table(t, ENTITY)[ENTITY.key]),
        PROJECT,
        "Entity",
        "entity is not in the entity table",
    )


def entity_country_in_master(t: Tables) -> pd.DataFrame:
    """Entities.Country must be a country name the ISO 3166 master (or GCF's own spelling) resolves.
    Blank cells are left to the mandatory-field check."""
    e = table(t, ENTITY)
    unresolved = e["Country"].notna() & ~e["Country"].map(fold_country).isin(
        list(master_lookup(t))
    )
    return violations(
        e,
        unresolved,
        ENTITY,
        "Country",
        "country name does not resolve to an ISO3 in the country master",
    )


def flags_match_countries(t: Tables) -> pd.DataFrame:
    c = table(t, COUNTRY).drop_duplicates(COUNTRY.key).set_index(COUNTRY.key)
    r = table(t, READINESS)
    iso = readiness_iso(t)
    out = []
    for flag in ("SIDS", "LDCs"):
        ref = iso.map(c[flag]).astype("string").str.upper()
        own = r[flag].astype("string").str.upper()
        out.append(
            violations(
                r,
                ref.notna() & own.notna() & (ref != own),
                READINESS,
                flag,
                "flag differs from the country table",
            )
        )
    return concat(out)


def ref_prefix_matches_country(t: Tables) -> pd.DataFrame:
    r = table(t, READINESS)
    iso = readiness_iso(t)
    prefix = r[READINESS.reference].astype("string").str[:3]
    return violations(
        r,
        iso.notna() & (prefix != iso),
        READINESS,
        READINESS.reference,
        "Ref # prefix does not match the ISO3 of the country",
    )


def region_crosswalk(t: Tables) -> pd.DataFrame:
    """Readiness region code -> country-table Region, with counts. Useful for the data dictionary."""
    c = table(t, COUNTRY).drop_duplicates(COUNTRY.key).set_index(COUNTRY.key)
    df = pd.DataFrame(
        {
            "code": table(t, READINESS)["Region"],
            "region": readiness_iso(t).map(c["Region"]),
        }
    ).dropna()
    return df.groupby(["code", "region"]).size().rename("n").reset_index()


def region_coding_consistent(t: Tables) -> pd.DataFrame:
    """Each readiness region code should map to a single country-table Region name."""
    c = table(t, COUNTRY).drop_duplicates(COUNTRY.key).set_index(COUNTRY.key)
    r = table(t, READINESS)
    df = pd.DataFrame(
        {"code": r["Region"], "region": readiness_iso(t).map(c["Region"])}
    )
    known = df.dropna()
    if known.empty:
        return empty()
    modal = known.groupby("code")["region"].agg(lambda s: s.mode().iloc[0])
    expected = df["code"].map(modal)
    bad = expected.notna() & df["region"].notna() & (expected != df["region"])
    return violations(
        r,
        bad,
        READINESS,
        "Region",
        "region code maps to a different Region than other rows with this code",
    )
