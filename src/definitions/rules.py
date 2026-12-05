"""The rule registry: one Rule instance per validation rule.

IDs are frozen: never renumber or reuse one. To stop using a rule set ``active=False``.
RULES is in execution order, which is not the same as ID order (V13, the schema check, runs
first and halts the run if it fails). The catalogue (docs/validation_rules.csv) is generated
from this file by ``python -m src.rule_catalogue``; do not edit the CSV by hand.
"""

from src.checks import outliers, references, structure
from src.data_model.rule import Rule, Tier
from src.definitions.files import COUNTRY, ENTITY, PROJECT, READINESS, REGISTRY

RULES: tuple[Rule, ...] = (
    Rule(
        "V13",
        Tier.BLOCKING,
        REGISTRY,
        "Expected columns are present in every file (the run stops if not)",
        structure.expected_columns_present,
        halt_on_violation=True,
    ),
    Rule(
        "V01",
        Tier.BLOCKING,
        tuple(m for m in REGISTRY if m.has_key),
        "Primary keys are unique and non-null in every file that has one",
        structure.primary_keys_unique_and_present,
    ),
    Rule(
        "V14",
        Tier.BLOCKING,
        (PROJECT, COUNTRY, READINESS),
        "Identifier formats are valid (FP###, ISO3, XXX-RS-###)",
        structure.formats_valid,
    ),
    Rule(
        "V02",
        Tier.BLOCKING,
        REGISTRY,
        "Numeric fields (amounts and counts) are numeric, non-negative and stored at full precision",
        structure.numeric_fields_valid,
    ),
    Rule(
        "V03",
        Tier.BLOCKING,
        (PROJECT, READINESS),
        "Every country in Project.Countries and Readiness.Country resolves to a record in the country table",
        references.countries_resolve,
    ),
    Rule(
        "V04",
        Tier.BLOCKING,
        (PROJECT,),
        "Projects.Entity exists in Entities.Entity",
        references.project_entity_exists,
    ),
    Rule(
        "V05",
        Tier.BLOCKING,
        (READINESS,),
        "Approved Date parses to a valid date and is not in the future",
        structure.approved_date_valid,
    ),
    Rule(
        "V06",
        Tier.BLOCKING,
        (COUNTRY, ENTITY, READINESS),
        "Flags (SIDS, LDCs, DAE, NAP) are TRUE or FALSE",
        structure.flags_boolean,
    ),
    Rule(
        "V07",
        Tier.BLOCKING,
        REGISTRY,
        "Controlled lists (Sector, Theme, Status, Modality, ESS Category, Project Size) contain only known values",
        structure.controlled_lists,
    ),
    Rule(
        "V08",
        Tier.ADVISORY,
        (READINESS,),
        "Readiness SIDS and LDCs flags match Countries",
        references.flags_match_countries,
    ),
    Rule(
        "V09",
        Tier.ADVISORY,
        (READINESS,),
        "Readiness Ref # prefix matches the activity's country",
        references.ref_prefix_matches_country,
    ),
    Rule(
        "V10",
        Tier.ADVISORY,
        (READINESS,),
        "Region coding is consistent across tables",
        references.region_coding_consistent,
    ),
    Rule(
        "V11",
        Tier.ADVISORY,
        REGISTRY,
        "Mandatory fields such as Entities.BM are populated",
        structure.required_fields_populated,
    ),
    Rule(
        "V12",
        Tier.ADVISORY,
        REGISTRY,
        "Financing outliers on a log scale are flagged for review",
        outliers.financing_outliers,
    ),
    Rule(
        "V15",
        Tier.ADVISORY,
        (ENTITY,),
        "Every country name, in every country-name column, resolves to a country in the ISO 3166 master",
        references.country_names_in_master,
        source="reference/iso3166_countries.csv",
    ),
    Rule(
        "V16",
        Tier.ADVISORY,
        REGISTRY,
        "No row is identical to another row in every column (readiness has no primary key)",
        structure.duplicate_rows,
    ),
)

RULES_BY_ID = {r.rule_id: r for r in RULES}
if len(RULES_BY_ID) != len(RULES):
    raise ValueError("duplicate rule_id in RULES")
