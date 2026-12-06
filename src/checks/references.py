from __future__ import annotations

import pandas as pd

from src.checks.helpers import (
    Tables,
    concat_violations,
    country_mentions,
    create_violations_df,
    get_empty_df,
    get_table,
    mentions_as_violations,
    readiness_iso,
)
from src.definitions.files import COUNTRY, ENTITY, PROJECT, READINESS, REGISTRY


def countries_resolve(t: Tables) -> pd.DataFrame:
    """V03. Each country named in a column that declares in_country_table (Projects.Countries,
    Readiness.Country) must resolve to a record of the country table."""
    m = country_mentions(t, REGISTRY)
    listed = set(get_table(t, COUNTRY)[COUNTRY.key].dropna())
    bad = m[m["in_country_table"] & ~m[COUNTRY.key].isin(listed)]
    return mentions_as_violations(
        bad, "country name does not resolve to a record in the country table"
    )


def project_entity_exists(t: Tables) -> pd.DataFrame:
    p = get_table(t, PROJECT)
    return create_violations_df(
        p,
        ~p["Entity"].isin(get_table(t, ENTITY)[ENTITY.key]),
        PROJECT,
        "Entity",
        "entity is not in the entity table",
    )


def country_names_in_master(t: Tables) -> pd.DataFrame:
    """V15. Each country named in any country-name column must resolve to a country in the ISO 3166
    master (or GCF's own spelling of a country in the country table)."""
    m = country_mentions(t, REGISTRY)
    return mentions_as_violations(
        m[m[COUNTRY.key].isna()],
        "country name does not resolve to a country in the master",
    )


def flags_match_countries(t: Tables) -> pd.DataFrame:
    c = (
        get_table(t, COUNTRY)
        .drop_duplicates(COUNTRY.key)
        .set_index(COUNTRY.key)
    )
    r = get_table(t, READINESS)
    iso = readiness_iso(t)
    out = []
    for flag in ("SIDS", "LDCs"):
        ref = iso.map(c[flag]).astype("string").str.upper()
        own = r[flag].astype("string").str.upper()
        out.append(
            create_violations_df(
                r,
                ref.notna() & own.notna() & (ref != own),
                READINESS,
                flag,
                "flag differs from the country table",
            )
        )
    return concat_violations(out)


def ref_prefix_matches_country(t: Tables) -> pd.DataFrame:
    r = get_table(t, READINESS)
    iso = readiness_iso(t)
    prefix = r["Ref #"].astype("string").str[:3]
    return create_violations_df(
        r,
        iso.notna() & (prefix != iso),
        READINESS,
        "Ref #",
        "Ref # prefix does not match the ISO3 of the country",
    )


def region_crosswalk(t: Tables) -> pd.DataFrame:
    """Readiness region code -> country-table Region, with counts. Useful for the data dictionary."""
    c = (
        get_table(t, COUNTRY)
        .drop_duplicates(COUNTRY.key)
        .set_index(COUNTRY.key)
    )
    df = pd.DataFrame(
        {
            "code": get_table(t, READINESS)["Region"],
            "region": readiness_iso(t).map(c["Region"]),
        }
    ).dropna()
    return pd.DataFrame(
        {"n": df.groupby(["code", "region"]).size()}
    ).reset_index()


def region_coding_consistent(t: Tables) -> pd.DataFrame:
    """Each readiness region code should map to a single country-table Region name."""
    c = (
        get_table(t, COUNTRY)
        .drop_duplicates(COUNTRY.key)
        .set_index(COUNTRY.key)
    )
    r = get_table(t, READINESS)
    df = pd.DataFrame(
        {"code": r["Region"], "region": readiness_iso(t).map(c["Region"])}
    )
    known = df.dropna()
    if known.empty:
        return get_empty_df()
    modal = known.groupby("code")["region"].agg(lambda s: s.mode().iloc[0])
    expected = df["code"].map(modal)
    bad = expected.notna() & df["region"].notna() & (expected != df["region"])
    return create_violations_df(
        r,
        bad,
        READINESS,
        "Region",
        "region code maps to a different Region than other rows with this code",
    )
