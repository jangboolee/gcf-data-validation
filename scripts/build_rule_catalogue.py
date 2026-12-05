from __future__ import annotations

import io
from collections.abc import Iterable
from csv import DictWriter
from pathlib import Path

from src.data_model.file_model import FileModel
from src.data_model.rule import Rule
from src.definitions.rules import RULES

DEFAULT_PATH = Path("docs/validation_rules.csv")
COLUMNS = [
    "id",
    "tier",
    "tables",
    "description",
    "status",
    "source",
    "check_function",
]


def get_table_label(model: FileModel) -> str:
    return model.label


def make_rule_row(rule: Rule) -> dict[str, str]:
    return {
        "id": rule.rule_id,
        "tier": rule.tier.value,
        "tables": ", ".join(sorted(get_table_label(m) for m in rule.tables)),
        "description": rule.description,
        "status": "active" if rule.active else "retired",
        "source": rule.source,
        "check_function": f"{rule.check_fn.__module__}.{rule.check_fn.__name__}",
    }


def render_rule_rows(rules: Iterable[Rule] = RULES) -> str:
    rows = sorted((make_rule_row(r) for r in rules), key=lambda row: row["id"])
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate rule ids in the registry")
    buf = io.StringIO()
    writer = DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def build_rule_catalogue(
    path: Path = DEFAULT_PATH, rules: Iterable[Rule] = RULES
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_rule_rows(rules), encoding="utf-8", newline="")


def is_up_to_date(
    path: Path = DEFAULT_PATH, rules: Iterable[Rule] = RULES
) -> bool:
    return path.exists() and path.read_text(
        encoding="utf-8"
    ) == render_rule_rows(rules)


def main(argv=None) -> None:

    if is_up_to_date():
        print("Rule catalogue already up-to-date.")
    else:
        build_rule_catalogue()
        print("Rule catalogue built.")


if __name__ == "__main__":
    main()
