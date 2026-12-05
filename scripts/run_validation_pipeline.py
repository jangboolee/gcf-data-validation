"""Run all active rules and the reconciliations on a dated snapshot and write the reports.

python -m src.validation_pipeline --data-dir data/raw --snapshot-date 2026-12-02
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from src.checks.helpers import Tables, empty, table
from src.checks.references import region_crosswalk
from src.country_roles import country_roles
from src.data_model.rule import Rule
from src.definitions.rules import RULES
from src.loader import REFERENCE_DIR, load_tables
from src.reconcile import (
    country_reconciliation,
    entity_reconciliation,
    readiness_reconciliation,
)


def run_all(
    tables: Tables, rules: Iterable[Rule] = RULES
) -> tuple[pd.DataFrame, pd.DataFrame, bool]:
    """Run the active rules in registry order. Returns (violations, summary, halted).

    A rule with halt_on_violation that finds violations stops the run: later rules depend on it."""
    frames, rows, halted = [], [], False
    for rule in rules:
        if not rule.active:
            continue
        v = rule.check_fn(tables).copy()
        v.insert(0, "rule_id", rule.rule_id)
        v.insert(1, "tier", rule.tier.value)
        frames.append(v)
        rows.append(
            {
                "rule_id": rule.rule_id,
                "tier": rule.tier.value,
                "files": ", ".join(m.file_name for m in rule.tables),
                "description": rule.description,
                "rows_checked": int(
                    sum(len(table(tables, m)) for m in rule.tables)
                ),
                "violations": len(v),
                "records_affected": int(
                    v[["table", "row"]].drop_duplicates().shape[0]
                ),
            }
        )
        if rule.halt_on_violation and len(v):
            halted = True
            break
    violations = pd.concat(frames, ignore_index=True) if frames else empty()
    summary = pd.DataFrame(rows).sort_values("rule_id", ignore_index=True)
    return violations, summary, halted


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--data-dir",
        default="data/",
        help="folder with the CSV files named in src/definitions/files.py",
    )
    ap.add_argument(
        "--reference-dir",
        default=REFERENCE_DIR,
        help="folder with the reference files (country master)",
    )
    ap.add_argument("--out-dir", default="reports")
    ap.add_argument(
        "--snapshot-date",
        required=True,
        help="date the data was downloaded, e.g. 2026-12-02",
    )
    args = ap.parse_args(argv)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    tables = load_tables(args.data_dir, args.reference_dir)

    violations, summary, halted = run_all(tables)
    for df in (violations, summary):
        df.insert(0, "snapshot_date", args.snapshot_date)
    violations.to_csv(out / "violations.csv", index=False)
    summary.to_csv(out / "rule_summary.csv", index=False)
    print(
        summary.drop(columns=["snapshot_date", "files"]).to_string(index=False)
    )

    if halted:
        print(
            "\nSchema check failed: fix the columns first (see reports/violations.csv)."
        )
        return 1

    entity_reconciliation(tables).to_csv(
        out / "reconciliation_entities.csv", index=False
    )
    country_reconciliation(tables).to_csv(
        out / "reconciliation_countries.csv", index=False
    )
    readiness_reconciliation(tables).to_csv(
        out / "reconciliation_readiness.csv", index=False
    )
    roles = country_roles(tables)
    roles.to_csv(out / "country_roles.csv", index=False)
    print("\nCountry roles:\n" + roles["role"].value_counts().to_string())
    region_crosswalk(tables).to_csv(out / "region_crosswalk.csv", index=False)
    print(f"\nReports written to {out.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
