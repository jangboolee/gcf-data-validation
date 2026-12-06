from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from pathlib import Path

import pandas as pd

from src.checks.helpers import Tables, get_empty_df, get_table
from src.checks.references import region_crosswalk
from src.country_roles import country_roles
from src.data_model.rule import Rule
from src.definitions.rules import RULES
from src.loader import load_tables
from src.reconcile import (
    country_reconciliation,
    entity_reconciliation,
    readiness_reconciliation,
)

OUT_DIR = Path(".") / "reports"
TODAY_DT = date.today().isoformat()


def run_validation_rules(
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
                    sum(len(get_table(tables, m)) for m in rule.tables)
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
    violations = (
        pd.concat(frames, ignore_index=True) if frames else get_empty_df()
    )
    summary = pd.DataFrame(rows).sort_values("rule_id", ignore_index=True)
    return violations, summary, halted


def main() -> int:

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tables = load_tables()
    violations, summary, halted = run_validation_rules(tables)
    for df in (violations, summary):
        df.insert(0, "snapshot_date", TODAY_DT)
    violations.to_csv(OUT_DIR / "violations.csv", index=False)
    summary.to_csv(OUT_DIR / "rule_summary.csv", index=False)
    print(
        summary.drop(columns=["snapshot_date", "files"]).to_string(index=False)
    )

    if halted:
        print(
            "\nSchema check failed: fix the columns first (see reports/violations.csv)."
        )
        return 1

    entity_reconciliation(tables).to_csv(
        OUT_DIR / "reconciliation_entities.csv", index=False
    )
    country_reconciliation(tables).to_csv(
        OUT_DIR / "reconciliation_countries.csv", index=False
    )
    readiness_reconciliation(tables).to_csv(
        OUT_DIR / "reconciliation_readiness.csv", index=False
    )
    roles = country_roles(tables)
    roles.to_csv(OUT_DIR / "country_roles.csv", index=False)
    print("\nCountry roles:\n" + roles["role"].value_counts().to_string())
    region_crosswalk(tables).to_csv(
        OUT_DIR / "region_crosswalk.csv", index=False
    )
    print(f"\nReports written to {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
