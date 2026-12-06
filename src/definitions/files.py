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
BM_PATTERN = r"\B\.\d{2,}"


COUNTRY = FileModel(
    file_name="country.csv",
    key="ISO3",
    description=(
        "One row per country, with its GCF region, SIDS and LDC flags, and "
        "the count and amount of its readiness (RP) and funded-activity (FA) "
        "records."
    ),
    columns=(
        Column(
            name="ISO3",
            description="ISO 3166-1 alpha-3 country code. Primary key.",
            pattern=r"[A-Z]{3}",
        ),
        Column(
            "Country Name",
            description="Country name as used in the GCF exports. It is also "
            "the authority for GCF's own spellings: names the master cannot "
            "match (for example Naoero and Vatican City) resolve through this "
            "column.",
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
            description="True if the country is a Small Island Developing State.",
        ),
        Column(
            "LDCs",
            BOOLEAN,
            description="TRUE if the country is a Least Developed Country.",
        ),
        Column(
            "# RP",
            COUNT,
            description="Number of readiness (RP) activities listing the "
            "country; a regional activity counts once for each country it "
            "lists. Reconciled to the readiness table by readiness_reconciliation.",
        ),
        Column(
            "# FA",
            COUNT,
            description="Number of funded activities (FA) listing the country. "
            "Reconciled to the projects table by country_reconciliation.",
        ),
        Column(
            "RP Financing $",
            AMOUNT,
            description="Readiness financing attributed to the country, in USD. "
            "How a regional activity's financing is split across its countries "
            "is not documented.",
        ),
        Column(
            "FA Financing $",
            AMOUNT,
            description="Funded-activity financing attributed to the country, "
            "in USD. How a multi-country project is split across its countries "
            "is not documented.",
        ),
    ),
)

ENTITY = FileModel(
    "entity.csv",
    key="Entity",
    description=(
        "One row per accredited entity, with its accreditation attributes "
        "and its approved funded-activity portfolio."
    ),
    columns=(
        Column(
            "Entity",
            description="Short code of the accredited entity. Primary key; "
            "Projects.Entity refers to it.",
        ),
        Column("Name", description="Full name of the entity."),
        Column(
            "Country",
            country_names=SINGLE,
            in_country_table=False,
            description="Country of the entity, as a country name. Resolved "
            "against the ISO 3166 country master by rule V15, and not against "
            "the country table, since entities can be based in countries that "
            "are not GCF recipients.",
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
            optional=True,
            pattern=BM_PATTERN,
            description="Board meeting reference recorded against "
            "the entity in the export.",
        ),
        Column(
            "Size",
            optional=True,
            allowed_values=(
                "Micro",
                "Small",
                "Medium",
                "Large",
                "Medium, Small",
                "Medium, Small, Micro",
            ),
            description="Project size category the entity is accredited for. "
            "Several categories can be listed in one cell, comma-separated.",
        ),
        Column(
            "Sector",
            allowed_values=PUBLIC_PRIVATE,
            description="Whether the entity is public or private.",
        ),
        Column(
            "# Approved",
            COUNT,
            description="Number of approved projects of the entity. "
            "Reconciled to the projects table by entity_reconciliation.",
        ),
        Column(
            "FA Financing",
            AMOUNT,
            description="Total funded-activity financing of the entity's "
            "approved projects, in USD. Reconciled to the projects table by "
            "entity_reconciliation.",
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
            description="Funding proposal reference key. Primary key.",
        ),
        Column(
            "Modality",
            description="Approval modality: PAP or SAP.",
            allowed_values=("PAP", "SAP"),
        ),
        Column(
            "Project Name", description="Title of the project or programme."
        ),
        Column(
            "Entity",
            description="Code of the accredited entity that submitted it. "
            "Must exist in Entities.Entity.",
        ),
        Column(
            "Countries",
            country_names=MULTIPLE,
            in_country_table=True,
            description="Countries of the project, as comma-separated country "
            "names. Each name must resolve to an ISO3 in the country table.",
        ),
        Column(
            "BM",
            pattern=BM_PATTERN,
            description="Board meeting at which the project was approved.",
        ),
        Column(
            "Sector",
            allowed_values=PUBLIC_PRIVATE,
            description="Whether the project is public or private sector.",
        ),
        Column(
            "Theme",
            description="Theme of the project's result area.",
            allowed_values=("Cross-cutting", "Mitigation", "Adaptation"),
        ),
        Column(
            "Project Size",
            description="Project size category.",
            allowed_values=("Micro", "Small", "Medium", "Large"),
        ),
        Column(
            "ESS Category",
            allowed_values=(
                "Category A",
                "Category B",
                "Category C",
                "Intermediation 1",
                "Intermediation 2",
                "Intermediation 3",
            ),
            description="Environmental and social safeguards category.",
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
            optional=True,
            description="Readiness reference",
        ),
        Column(
            "Activity",
            optional=True,
            allowed_values=(
                "Adaptation Planning",
                "Strategic Framework (SF)",
                "Support for direct access entities (ES)",
                "NDA Strengthening, including country programming (SP, NDA, CP)",
            ),
            description="Type of readiness activity.",
        ),
        Column(
            "Project Title", description="Title of the readiness activity."
        ),
        Column(
            "Country",
            optional=True,
            country_names=MULTIPLE,
            description="Countries of the activity, as comma-separated country "
            "names: a regional activity lists several. Each name must resolve "
            "to an ISO3 in the country table.",
            in_country_table=True,
        ),
        Column(
            "Delivery Partner",
            optional=True,
            description="Organisation delivering the activity, as a code.",
        ),
        Column(
            "Region",
            allowed_values=(
                "AFR",
                "LAC",
                "APAC",
                "ECM",
                "LAC, LAC",
                "APAC, AP",
                "AFR, AF",
            ),
            description="Region code: AFR, LAC, APAC or ECM. Can contain "
            "multiple region codes as a comma-separated value. Rule V10 "
            "checks that each code maps to one region in the country table.",
        ),
        Column(
            "SIDS",
            BOOLEAN,
            description="TRUE if the country is a Small Island Developing "
            "State. Rule V08 compares it with the country table.",
        ),
        Column(
            "LDCs",
            BOOLEAN,
            description="TRUE if the country is a Least Developed Country. "
            "Rule V08 compares it with the country table.",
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
            description="Date the activity was approved. Must not be in the future.",
        ),
        Column(
            "Financing",
            AMOUNT,
            description="Readiness financing approved for the activity, in USD.",
        ),
    ),
)

MASTER = FileModel(
    file_name="iso3166_countries.csv",
    key="ISO3",
    description=(
        "Master list of the countries and territories of ISO 3166-1. Used to "
        "resolve country names and to classify each country's role within GCF: "
        "recipients, entity host countries, both, or unaffiliated."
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

# Create registry of all GCF export file data models
REGISTRY = (
    PROJECT,
    COUNTRY,
    READINESS,
    ENTITY,
)
# Master country reference file
REFERENCE = (MASTER,)
# All data models
ALL_MODELS = REGISTRY + REFERENCE
# Hash map of all registry files, keyed by file name
FILES_BY_NAME = {f.file_name: f for f in REGISTRY}
