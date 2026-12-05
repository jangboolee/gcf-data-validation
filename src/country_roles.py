"""Classify every country by its link to the GCF: recipient, entity host, both or neither.

A country is a *recipient* if the country table records readiness (# RP) or funded-activity
(# FA) activity for it. Being listed in the country table without any activity does not count
(10 such countries exist, among them the one marked Non-Eligible). A country *hosts an entity* if
at least one accredited entity's Country resolves to it in the ISO 3166 master. The two overlap, so
they are separate flags; ``role`` is the combination, for filtering.
"""

from __future__ import annotations

import pandas as pd

from src.checks.helpers import Tables, fold_country, master_lookup, table
from src.definitions.files import COUNTRY, ENTITY, MASTER

BOTH = "recipient and entity host"
RECIPIENT = "recipient only"
HOST = "entity host only"
LISTED = "listed in country table, no activity"
NONE = "no GCF link"
ROLES = (BOTH, RECIPIENT, HOST, LISTED, NONE)

COLUMNS = [
    "ISO3",
    "Country Name",
    "Region",
    "in_master",
    "in_country_table",
    "recipient",
    "hosts_entity",
    "entities_n",
    "role",
]


def _role(recipient: bool, hosts_entity: bool, in_country_table: bool) -> str:
    if recipient and hosts_entity:
        return BOTH
    if recipient:
        return RECIPIENT
    if hosts_entity:
        return HOST
    return LISTED if in_country_table else NONE


def country_roles(t: Tables) -> pd.DataFrame:
    """One row per country in the master or the country table. Entities whose country does not
    resolve are left out of the counts (rule V15 reports them)."""
    master = table(t, MASTER)[[MASTER.key, "Country Name"]].rename(
        columns={"Country Name": "master_name"}
    )
    c = table(t, COUNTRY)
    gcf = pd.DataFrame(
        {
            COUNTRY.key: c[COUNTRY.key],
            "gcf_name": c["Country Name"],
            "Region": c["Region"],
            "recipient": (
                pd.to_numeric(c["# RP"], errors="coerce").fillna(0) > 0
            )
            | (pd.to_numeric(c["# FA"], errors="coerce").fillna(0) > 0),
        }
    ).drop_duplicates(COUNTRY.key)

    lookup = master_lookup(t)
    hosts = (
        table(t, ENTITY)["Country"]
        .map(fold_country)
        .map(lookup)
        .dropna()
        .value_counts()
        .rename("entities_n")
        .rename_axis(COUNTRY.key)
        .reset_index()
    )

    m = master.merge(gcf, on=COUNTRY.key, how="outer", indicator=True).merge(
        hosts, on=COUNTRY.key, how="left"
    )
    m["in_master"] = m["_merge"].isin(["both", "left_only"])
    m["in_country_table"] = m["_merge"].isin(["both", "right_only"])
    m["recipient"] = m["recipient"].fillna(False).astype(bool)
    m["entities_n"] = m["entities_n"].fillna(0).astype(int)
    m["hosts_entity"] = m["entities_n"] > 0
    m["Country Name"] = m["master_name"].fillna(m["gcf_name"])
    m["role"] = [
        _role(r, h, i)
        for r, h, i in zip(
            m["recipient"], m["hosts_entity"], m["in_country_table"]
        )
    ]
    # an entity country that resolves to an ISO3 outside both tables cannot occur: the lookup is built from them
    return m[COLUMNS].sort_values(COUNTRY.key, ignore_index=True)
