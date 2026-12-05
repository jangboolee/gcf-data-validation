"""The file registry: one FileModel per CSV export, one Column per field.

This is the single source of truth for column metadata. The checks read it (which columns are
numeric, dates, flags, controlled lists, country names, optional) and the data dictionary
(docs/data_dictionary.csv) is generated from it by ``python -m src.data_dictionary``.
"""

from src.data_model.column import Column, CountryNames, Kind
from src.data_model.file_model import FileModel

BOOLEAN, DATE, COUNT, AMOUNT = (
    Kind.BOOLEAN,
    Kind.DATE,
    Kind.COUNT,
    Kind.AMOUNT,
)
SINGLE = CountryNames.SINGLE
MULTIPLE = CountryNames.MULTIPLE

PUBLIC_PRIVATE = ("Private", "Public")
MODALITIES = ("PAP", "SAP")
THEMES = ("Cross-cutting", "Mitigation", "Adaptation")
PROJECT_SIZES = ("Micro", "Small", "Medium", "Large")
ESS_CATEGORIES = (
    "Category A",
    "Category B",
    "Category C",
    "Intermediation 1",
    "Intermediation 2",
    "Intermediation 3",
)
REGION_ACRONYMS = (
    "AFR",
    "LAC",
    "APAC",
    "ECM",
    "LAC, LAC",
    "APAC, AP",
    "AFR, AF",
)

COUNTRY = FileModel(
    file_name="country.csv",
    key="ISO3",
    description=(
        "One row per country, with its GCF region, SIDS and LDC flags, and the number and "
        "financing of its readiness (RP) and funded-activity (FA) records."
    ),
    columns=(
        Column(
            name="ISO3",
            description="ISO 3166-1 alpha-3 country code. Primary key.",
            pattern=r"[A-Z]{3}",
        ),
        Column(
            "Country Name",
            description="Country name as used in the GCF exports. Projects and Readiness refer "
            "to countries by this name; rule V03 resolves it to the ISO3.",
        ),
        Column(
            "Region",
            allowed_values=(
                "Asia and the Pacific",
                "Eastern Europe, Central Asia, and the Middle East",
                "Africa",
                "Latin America and the Caribbean",
                "Non-Eligible",
            ),
            description="GCF regional grouping of the country.",
        ),
        Column(
            "SIDS",
            BOOLEAN,
            description="TRUE if the country is a Small Island Developing State.",
        ),
        Column(
            "LDCs",
            BOOLEAN,
            description="TRUE if the country is a Least Developed Country.",
        ),
        Column(
            "# RP",
            COUNT,
            description="Number of readiness (RP) activities listing the country; a regional activity "
            "counts once for each country it lists. Reconciled to the readiness table "
            "by readiness_reconciliation.",
        ),
        Column(
            "# FA",
            COUNT,
            description="Number of funded activities (FA) listing the country. Reconciled to the "
            "projects table by country_reconciliation.",
        ),
        Column(
            "RP Financing $",
            AMOUNT,
            description="Readiness financing attributed to the country, in USD. How a regional "
            "activity's financing is split across its countries is not documented here.",
        ),
        Column(
            "FA Financing $",
            AMOUNT,
            description="Funded-activity financing attributed to the country, in USD. How a "
            "multi-country project is split across its countries is not documented here.",
        ),
    ),
)

ENTITY = FileModel(
    "entity.csv",
    key="Entity",
    description=(
        "One row per accredited entity, with its accreditation attributes and its approved "
        "funded-activity portfolio."
    ),
    columns=(
        Column(
            "Entity",
            description="Short code of the accredited entity. Primary key; Projects.Entity refers to it.",
        ),
        Column("Name", description="Full name of the entity."),
        Column(
            "Country",
            description="Country of the entity, as a country name. Resolved against the ISO 3166 "
            "country master by rule V15, not against the country table: entities can be "
            "based in countries that are not GCF recipients.",
            country_names=SINGLE,
            in_country_table=False,
        ),
        Column(
            "DAE",
            BOOLEAN,
            description="TRUE if the entity is a direct access entity.",
        ),
        Column(
            "Type",
            allowed_values=("Regional", "National", "International"),
            description="Geographic scope of the entity.",
        ),
        Column(
            "Stage",
            allowed_values=(
                "AMA 1st Draft Sent",
                "Terms and conditions accepted",
                "Update AE Decisions",
                "Effectiveness",
                "Execution",
                "Accredited",
            ),
            description="Stage of the entity in the GCF accreditation process.",
        ),
        Column(
            "BM",
            description="Board meeting reference (B.nn) recorded against the entity in the export.",
            optional=True,
        ),
        Column(
            "Size",
            allowed_values=(
                "Micro",
                "Small",
                "Medium",
                "Large",
                "Medium, Small",
                "Medium, Small, Micro",
            ),
            description="Project size category the entity is accredited for. Several categories "
            "can be listed in one cell, comma-separated.",
            optional=True,
        ),
        Column(
            "Sector",
            allowed_values=PUBLIC_PRIVATE,
            description="Whether the entity is public or private.",
        ),
        Column(
            "# Approved",
            COUNT,
            description="Number of approved projects of the entity. Reconciled to the projects "
            "table by entity_reconciliation.",
        ),
        Column(
            "FA Financing",
            AMOUNT,
            description="Total funded-activity financing of the entity's approved projects, in USD. "
            "Reconciled to the projects table by entity_reconciliation.",
        ),
    ),
)

PROJECT = FileModel(
    file_name="project.csv",
    key="Ref #",
    description="One row per approved GCF project or programme (funding proposal).",
    columns=(
        Column(
            name="Ref #",
            pattern=r"[A-Z]{2,3}\d{3}",
            description="Funding proposal reference, 'FP' plus a sequence number (FP005). Primary key.",
        ),
        Column(
            "Modality",
            description="Approval modality: PAP or SAP.",
            allowed_values=MODALITIES,
        ),
        Column(
            "Project Name", description="Title of the project or programme."
        ),
        Column(
            "Entity",
            description="Code of the accredited entity that submitted it. Must exist in Entities.Entity.",
        ),
        Column(
            "Countries",
            country_names=MULTIPLE,
            description="Countries of the project, as comma-separated country names. Each name "
            "must resolve to an ISO3 in the country table.",
            in_country_table=True,
        ),
        Column(
            "BM",
            description="Board meeting (B.nn) at which the project was approved.",
        ),
        Column(
            "Sector",
            allowed_values=PUBLIC_PRIVATE,
            description="Whether the project is public or private sector.",
        ),
        Column(
            "Theme",
            description="Result-area theme: Adaptation, Mitigation or Cross-cutting.",
            allowed_values=THEMES,
        ),
        Column(
            "Project Size",
            description="Project size category: Micro, Small, Medium or Large.",
            allowed_values=PROJECT_SIZES,
        ),
        Column(
            "ESS Category",
            description="Environmental and social safeguards category: Category A, B or C, or "
            "Intermediation 1, 2 or 3.",
            allowed_values=ESS_CATEGORIES,
        ),
        Column(
            "FA Financing",
            AMOUNT,
            description="GCF financing approved for the project, in USD.",
        ),
    ),
)

READINESS = FileModel(
    file_name="readiness.csv",
    key=None,
    reference="Ref #",
    description="One row per approved readiness activity.",
    columns=(
        Column(
            "Ref #",
            description="Readiness reference",
            optional=True,
        ),
        Column(
            "Activity",
            description="Type of readiness activity.",
            optional=True,
        ),
        Column(
            "Project Title", description="Title of the readiness activity."
        ),
        Column(
            "Country",
            country_names=MULTIPLE,
            description="Countries of the activity, as comma-separated country names: a regional "
            "activity lists several. Each name must resolve to an ISO3 in the country "
            "table.",
            in_country_table=True,
        ),
        Column(
            "Delivery Partner",
            description="Organisation delivering the activity, as a code.",
            optional=True,
        ),
        Column(
            "Region",
            allowed_values=REGION_ACRONYMS,
            description="Region code: AFR, LAC, APAC or ECM. The malformed variants 'LAC, LAC', "
            "'APAC, AP' and 'AFR, AF' occur in the export and are accepted. Rule V10 "
            "checks that each code maps to one region in the country table.",
        ),
        Column(
            "SIDS",
            BOOLEAN,
            description="TRUE if the country is a Small Island Developing State. Rule V08 compares "
            "it with the country table.",
        ),
        Column(
            "LDCs",
            BOOLEAN,
            description="TRUE if the country is a Least Developed Country. Rule V08 compares it "
            "with the country table.",
        ),
        Column(
            "NAP",
            BOOLEAN,
            description="TRUE if the activity supports a National Adaptation Plan.",
        ),
        Column(
            "Status",
            allowed_values=(
                "Closed",
                "Cancelled",
                "Disbursed",
                "In Legal Processing",
                "Legal Agreement Effective",
            ),
            description="Status of the activity.",
        ),
        Column(
            "Approved Date",
            DATE,
            date_format="%b %d, %Y",
            description="Date the activity was approved, for example May 1, 2015. Must not be in the future.",
        ),
        Column(
            "Financing",
            AMOUNT,
            description="Readiness financing approved for the activity, in USD.",
        ),
    ),
)

# Reference data: not a GCF export. Read from reference/ (see src/loader.py), versioned with the code.
MASTER = FileModel(
    file_name="iso3166_countries.csv",
    key="ISO3",
    description=(
        "Master list of the countries and territories of ISO 3166-1. Used to resolve country names "
        "and to tell GCF recipients, entity host countries and unaffiliated countries apart."
    ),
    columns=(
        Column(
            name="ISO3",
            description="ISO 3166-1 alpha-3 country code. Primary key.",
            pattern=r"[A-Z]{3}",
        ),
        Column(
            "Country Name",
            description="Short name of the country or territory in the source.",
        ),
        Column(
            "Official Name",
            optional=True,
            description="Official name, where the source has one.",
        ),
        Column(
            "Common Name",
            optional=True,
            description="Common name, where it differs from the short name.",
        ),
        Column("Source", description="Where the list comes from."),
        Column(
            "Source Version",
            description="Version of the source the list was built from.",
        ),
        Column(
            "Retrieved",
            DATE,
            date_format="%Y-%m-%d",
            description="Date the list was built from the source.",
        ),
    ),
)

REGISTRY = (
    PROJECT,
    COUNTRY,
    READINESS,
    ENTITY,
)  # the GCF exports the rules validate
REFERENCE = (MASTER,)  # reference files the rules read
ALL_MODELS = REGISTRY + REFERENCE  # everything the data dictionary documents
FILES_BY_NAME = {f.file_name: f for f in REGISTRY}
