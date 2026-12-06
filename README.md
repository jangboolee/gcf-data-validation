# gcf-data-validation

Automated data-quality validation for the public exports of the
[Green Climate Fund](https://www.greenclimate.fund/) (GCF) portfolio.

The project reads four GCF exports (projects, countries, entities, readiness
activities), checks them against a set of documented validation rules,
reconciles the tables against each other, and publishes the results together
with a data dictionary and a rule catalogue that are generated from the same
definitions the checks run on.

The test of the project is reproducibility: every figure in a report can be
traced back to a rule, a row of a source file and the date it was run.

## What it produces

| Output | Where | What it is |
|---|---|---|
| Violations | `reports/violations.csv` | One row per rule violation: rule, tier, file, spreadsheet row, record label, field, value, message |
| Rule summary | `reports/rule_summary.csv` | One row per rule: rows checked, violations, records affected |
| Entity reconciliation | `reports/reconciliation_entities.csv` | Entity `# Approved` and `FA Financing` against the project table |
| Country reconciliation | `reports/reconciliation_countries.csv` | Country `# FA` against the projects that list the country |
| Readiness reconciliation | `reports/reconciliation_readiness.csv` | Country `# RP` against the readiness activities that list the country |
| Country roles | `reports/country_roles.csv` | Every country as recipient, entity host, both, listed without activity, or unaffiliated |
| Region crosswalk | `reports/region_crosswalk.csv` | Readiness region code against the country table's region |
| Data dictionary | `docs/data_dictionary.csv` | One row per column of every file, generated from the file definitions |
| Rule catalogue | `docs/validation_rules.csv` | One row per rule, generated from the rule definitions |
| Country master | `reference/iso3166_countries.csv` | ISO 3166-1 country list used to resolve country names |

## Quick start

Requirements: [uv](https://docs.astral.sh/uv/) and Python 3.13 or newer (3.14 is
pinned in `.python-version`).

```bash
uv sync
```

Place the four GCF exports in `data/`:

```
data/
  country.csv
  entity.csv
  project.csv
  readiness.csv
```

Run everything from the repository root (the default folders are relative to the
working directory):

```bash
uv run python main.py
```

```
Input an option:
	1: Only build the validation documents.
	2: Only run the validation checks.
	3: Execute entire validation pipeline.
Enter 1, 2, 3:
```

Each step can also be run on its own:

```bash
uv run python -m scripts.build_country_master    # rebuild reference/iso3166_countries.csv
uv run python -m scripts.build_data_dictionary   # rebuild docs/data_dictionary.csv if out of date
uv run python -m scripts.build_rule_catalogue    # rebuild docs/validation_rules.csv if out of date
uv run python -m scripts.run_validation_rules    # run the rules and write the reports
```

Running a script this way prints a harmless `RuntimeWarning` from `runpy`, because
`scripts/__init__.py` imports all four scripts before the one you asked for runs.

> **Note on the country master.** Options 1 and 3 rebuild
> `reference/iso3166_countries.csv` from the installed `pycountry`, which rewrites
> the file (at the least its `Retrieved` date, and its contents if `pycountry` has
> been upgraded). The file is meant to be rebuilt deliberately and committed after
> review, so that a validation run does not change when `pycountry` does.

## Repository layout

```
main.py                         interactive menu: build documents, run checks, or both
scripts/
  build_country_master.py       builds the ISO 3166 master from pycountry
  build_data_dictionary.py      renders docs/data_dictionary.csv from the file definitions
  build_rule_catalogue.py       renders docs/validation_rules.csv from the rule definitions
  run_validation_rules.py       runs the rules, the reconciliations and writes reports/
src/
  data_model/                   classes only: Column, FileModel, Rule (no instances)
    column.py                   Kind, CountryNames, Column
    file_model.py               FileModel and the views the checks use
    rule.py                     Tier, Rule
  definitions/                  the instances
    files.py                    the FileModels and their Columns (single source of truth)
    rules.py                    the Rule registry (RULES)
  checks/                       the implementation behind each rule
    helpers.py                  Tables, violation frames, country-name resolution
    structure.py                columns, keys, formats, lists, numbers, dates, flags
    references.py               countries, entities, flags and regions across tables
    outliers.py                 statistical checks
    config.py                   country spelling aliases discovered while checking
  loader.py                     reads the exports and the reference file
  reconcile.py                  reconciliations between the tables
  country_roles.py              classifies each country by its link to the GCF
data/                           the GCF exports (inputs)
reference/                      versioned reference data (the country master)
docs/                           generated data dictionary and rule catalogue
reports/                        generated validation reports
tests/                          unit tests
```

## How it works

### Describing the data

A fact about a column is declared once, on its `Column` in
`src/definitions/files.py`, and everything else reads it from there.

| `Column` field | Meaning |
|---|---|
| `kind` | `TEXT`, `BOOLEAN`, `DATE`, `COUNT` or `AMOUNT` |
| `optional` | The cell may be empty; otherwise a blank is reported by the mandatory-field rule |
| `allowed_values` | A closed list of values for a text column |
| `pattern` | A regular expression the whole cell must match |
| `date_format` | `strptime` format of a date column |
| `country_names` | `NONE`, `SINGLE` or `MULTIPLE` country names per cell |
| `in_country_table` | Each country named must also be a record of the country table |
| `description` | What the column means; published in the data dictionary |

A `FileModel` holds a file's columns and derives the lists the checks need
(`numeric_columns`, `amount_columns`, `bool_columns`, `date_columns`,
`controlled_columns`, `pattern_columns`, `country_name_columns`,
`country_table_columns`, `required_columns`). To change what a check does for a
column, change the column. To document a column, write its `description`, then
rebuild the data dictionary.

Both classes validate themselves when they are created, so an inconsistent
definition (a date column with no format, a pattern on a number, a key that can be
blank) fails at import rather than during a run.

### Keys

`FileModel.key` is the primary-key column, or `None` for a file that has none, and
it must be stated either way. `readiness.csv` has no primary key: `Ref #` repeats
(some rows carry a free-text label shared by several activities) and can be blank,
and no combination of other columns is unique. Its `Ref #` is declared as the
file's `reference`, which labels a record in the reports. A record is always
identified by its row.

### Rules

A `Rule` has a stable ID (`V01`), a tier, the files it validates, a description
and a check function. The check function receives every table (the checks look
things up across files) and returns a DataFrame of violations.

| Tier | Meaning |
|---|---|
| `blocking` | A submission system would reject the record |
| `advisory` | A warning to the submitter |

A rule with `halt_on_violation` stops the run when it finds violations, because
later rules depend on it. Only V01 (the expected columns) does. A rule is retired
with `active=False`, which keeps its ID.

| Rule | Tier | Files | What it checks |
|---|---|---|---|
| V01 | blocking | country, entity, project, readiness | Expected columns are present in every file (the run stops if not) |
| V02 | blocking | country, entity, project | Primary keys are unique and non-null in every file that has one |
| V03 | blocking | country, project | Identifier formats are valid |
| V04 | blocking | country, entity, project, readiness | Controlled lists contain only known values |
| V05 | blocking | country, entity, project, readiness | Numeric fields (amounts and counts) are numeric, non-negative and stored at full precision |
| V06 | blocking | readiness | Approved Date parses to a valid date and is not in the future |
| V07 | blocking | country, entity, readiness | Flags (SIDS, LDCs, DAE, NAP) are TRUE or FALSE |
| V08 | blocking | project, readiness | Every country in Project.Countries and Readiness.Country resolves to a record in the country table |
| V09 | blocking | project | Projects.Entity exists in Entities.Entity |
| V10 | advisory | readiness | Readiness SIDS and LDCs flags match Countries |
| V11 | advisory | readiness | Region coding is consistent across tables |
| V12 | advisory | country, entity, project, readiness | Mandatory fields are fully populated |
| V13 | advisory | country, entity, project, readiness | Financing outliers on a log scale are flagged for review |
| V14 | advisory | entity | Every country name in every country-name column resolves to a country in the ISO 3166 master |
| V15 | advisory | country, entity, project, readiness | No row is identical to another row in every column |

`docs/validation_rules.csv` is the generated catalogue and also lists the check
function behind each rule.

### Violations

Every check returns the same columns:

| Column | Meaning |
|---|---|
| `table` | The file the violation is in |
| `row` | The row as a spreadsheet shows it: the header is row 1, the first record is row 2 |
| `key` | The record's primary key, or for a file without one its reference column. It can repeat or be blank, so use `row` to find the record |
| `field` | The column checked (`(header)` for a missing column, `(row)` for a whole-row check) |
| `value` | The offending value |
| `message` | What is wrong |

The runner adds `rule_id` and `tier` in front, and `snapshot_date` is added when
the reports are written. `records_affected` in the summary counts distinct rows,
not distinct keys.

### Country names

Country names are resolved to ISO 3166 alpha-3 codes through one path. Each name
in every country-name column is looked up in the ISO master, with the spellings
used in GCF's own country table accepted as aliases (for example `Naoero` and
`Vatican City`), after folding case, accents and a trailing `(the)`. Names that
the ISO list writes the other way round (`Korea, Republic of`) match too.

Two rules read the result:

- **V08 (blocking)**: every country named in a column declared
  `in_country_table=True` (`Project.Countries`, `Readiness.Country`) must also be
  a record of the country table.
- **V14 (advisory)**: every country named in any country-name column, including
  `Entity.Country`, must be a known country. An entity can be based in a country
  that is not a GCF recipient, so `Entity.Country` is checked against the master
  only.

A regional readiness activity lists several countries in one cell, so
`Readiness.Country` is `MULTIPLE`. Blank cells name no country; they are the
mandatory-field rule's business.

### Reconciliations and country roles

The reconciliations compare the totals the exports state about themselves with
what their own rows add up to. A difference is not automatically an error: it can
come from cut-off dates, rounding, or how a multi-country project is allocated.
Amounts are therefore compared only with a tolerance (entities) or not at all
(countries).

`country_roles.csv` classifies every country in the master or the country table:

| Role | Meaning |
|---|---|
| `recipient and entity host` | Has readiness or funded-activity records and hosts an accredited entity |
| `recipient only` | Has readiness or funded-activity records |
| `entity host only` | Hosts an accredited entity, with no activity |
| `listed in country table, no activity` | In the country table but with no readiness or funded activity |
| `no GCF link` | In the master only |

### Reference data

`reference/iso3166_countries.csv` is a snapshot of ISO 3166-1 built from
`pycountry`. The source, its version and the build date are written into every
row. It is read as committed, like an input file, and is not one of the GCF
exports.

## Testing

```bash
uv run python -m unittest discover -s tests
```

Run it from the repository root. The tests are plain `unittest`, need no network,
and write nothing outside temporary folders.

| File | Covers |
|---|---|
| `test_column.py`, `test_file_model.py` | The data model and its validation, and what `files.py` declares |
| `test_rule_model.py` | The `Rule` model, the rule registry, and each rule's declared files |
| `test_checks.py` | The structure, reference and outlier checks |
| `test_helpers.py`, `test_country_mentions.py` | Violation frames, row numbers, labels, country-name resolution |
| `test_reconcile.py`, `test_country_roles.py` | The reconciliations and the country roles |
| `test_loader.py` | Reading the exports and the reference file |
| `test_run_validation_rules.py` | The runner, the reports it writes, a run on sample rows, and the committed data and reports |
| `test_build_*.py` | The three build scripts, and the committed dictionary, catalogue and master |
| `test_main.py` | The menu |

`tests/support.py` holds `base_tables()`, a small set of tables that raises no
violations, so a test changes one cell and expects exactly one rule to notice.
`tests/fixtures/` holds the first five rows of each export.

Some of the tests compare committed files with a fresh build: the data
dictionary, the rule catalogue and the reports. If one fails after a change to the
definitions, rebuild the file (option 1 or 2 of the menu) and commit it.

Two tests are marked as expected failures. They record that V03 and V14 declare
fewer files than the columns their checks sweep. Remove the decorator once the
rule's files are widened.

`scripts/__init__.py` re-exports each script's `main()` under the script's own
name, so `scripts.run_validation_rules` is a function, not a module. Import
module-level names with `from scripts.run_validation_rules import ...`, or use
`importlib.import_module` when a test needs to patch the module.

## Extending

**Document or change a column.** Edit its `Column` in `src/definitions/files.py`
and rebuild the data dictionary.

**Add a column check to an existing rule.** Declare it on the column (a pattern,
allowed values, a kind). The rule that sweeps that kind of column picks it up.

**Add a rule.** Write the check in `src/checks/` as a function that takes the
tables and returns violations built with `create_violations_df`. Add a `Rule` to
`RULES` in `src/definitions/rules.py` with a new ID (never reuse one), then rebuild
the rule catalogue. Add a test using `base_tables()`.

**Add a file.** Declare a `FileModel` in `src/definitions/files.py`, add it to
`REGISTRY`, and place the export in `data/`.

## Type checking

The code is type-hinted and checked with [pyrefly](https://pyrefly.org/).

## License

Apache License 2.0. See `LICENSE`.
