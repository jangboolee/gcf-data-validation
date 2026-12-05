from __future__ import annotations

import pandas as pd

from src.checks.helpers import (
    Tables,
    concat,
    country_mentions,
    empty,
    mentions_as_violations,
    readiness_iso,
    table,
    violations,
)
from src.definitions.files import COUNTRY, ENTITY, PROJECT, READINESS, REGISTRY


def countries_resolve(t: Tables) -> pd.DataFrame:
    """V03. Each country named in a column that declares in_country_table (Projects.Countries,
    Readiness.Country) must resolve to a record of the country table."""
    m = country_mentions(t, REGISTRY)
    listed = set(table(t, COUNTRY)[COUNTRY.key].dropna())
    bad = m[m["in_country_table"] & ~m[COUNTRY.key].isin(listed)]
    return mentions_as_violations(
        bad, "country name does not resolve to a record in the country table"
    )


def project_entity_exists(t: Tables) -> pd.DataFrame:
    p = table(t, PROJECT)
    return violations(
        p,
        ~p["Entity"].isin(table(t, ENTITY)[ENTITY.key]),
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
    prefix = r["Ref #"].astype("string").str[:3]
    return violations(
        r,
        iso.notna() & (prefix != iso),
        READINESS,
        "Ref #",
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
    return pd.DataFrame(
        {"n": df.groupby(["code", "region"]).size()}
    ).reset_index()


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
