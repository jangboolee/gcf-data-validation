from src.data_model.file_model import FileModel

COUNTRY = FileModel(
    file_name="country.csv",
    key="ISO3",
    columns=(
        "ISO3",
        "Country Name",
        "Region",
        "SIDS",
        "LDCs",
        "# RP",
        "# FA",
        "RP Financing $",
        "FA Financing $",
    ),
    numeric_columns=("# RP", "# FA", "RP Financing $", "FA Financing $"),
    bool_columns=("SIDS", "LDCs"),
    expected_values=(
        (
            "Region",
            (
                "Asia and the Pacific",
                "Eastern Europe, Central Asia, and the Middle East",
                "Africa",
                "Latin America and the Caribbean",
                "Non-Eligible",
            ),
        ),
    ),
)

ENTITY = FileModel(
    "entity.csv",
    key="Entity",
    columns=(
        "Entity",
        "Name",
        "Country",
        "DAE",
        "Type",
        "Stage",
        "BM",
        "Size",
        "Sector",
        "# Approved",
        "FA Financing",
    ),
    numeric_columns=("# Approved", "FA Financing"),
    bool_columns=("DAE",),
    expected_values=(
        ("Type", ("Regional", "National", "International")),
        (
            "Stage",
            (
                "AMA 1st Draft Sent",
                "Terms and conditions accepted",
                "Update AE Decisions",
                "Effectiveness",
                "Execution",
                "Accredited",
            ),
        ),
        (
            "Size",
            (
                "Micro",
                "Small",
                "Medium",
                "Large",
                "Medium, Small",
                "Medium, Small, Micro",
            ),
        ),
        ("Sector", ("Private", "Public")),
    ),
)

PROJECT = FileModel(
    file_name="projects.csv",
    key="Ref #",
    columns=(
        "Ref #",
        "Modality",
        "Project Name",
        "Entity",
        "Countries",
        "BM",
        "Sector",
        "Theme",
        "Project Size",
        "ESS Category",
        "FA Financing",
    ),
    numeric_columns=("FA Financing",),
    expected_values=(("Sector", ("Private", "Public")),),
)

READINESS = FileModel(
    file_name="readiness.csv",
    key="Ref #",
    columns=(
        "Ref #",
        "Activity",
        "Project Title",
        "Country",
        "Delivery Partner",
        "Region",
        "SIDS",
        "LDCs",
        "NAP",
        "Status",
        "Approved Date",
        "Financing",
    ),
    numeric_columns=("Financing",),
    bool_columns=("SIDS", "LDCs", "NAP"),
    expected_values=(
        (
            "Region",
            ("AFR", "LAC", "APAC", "ECM", "LAC, LAC", "APAC, AP", "AFR, AF"),
        ),
        (
            "Status",
            (
                "Closed",
                "Cancelled",
                "Disbursed",
                "In Legal Processing",
                "Legal Agreement Effective",
            ),
        ),
    ),
)

REGISTRY = (PROJECT, COUNTRY, READINESS, ENTITY)
FILES_BY_NAME = {f.file_name: f for f in REGISTRY}
