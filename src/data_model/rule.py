"""Data model of a validation rule. Classes only: no rule instances live here."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from src.data_model.file_model import FileModel

if TYPE_CHECKING:  # keeps pandas out of the data model at import time
    import pandas as pd

    Tables = Mapping[str, pd.DataFrame]  # keyed by FileModel.file_name
    CheckFn = Callable[[Tables], pd.DataFrame]

RULE_ID_PATTERN = re.compile(r"^V\d{2,3}$")


class Tier(str, Enum):
    """BLOCKING: a submission system would reject the record. ADVISORY: a warning to the submitter."""

    BLOCKING = "blocking"
    ADVISORY = "advisory"


@dataclass(frozen=True)
class Rule:
    """A validation rule.

    Attributes:
        rule_id: Stable identifier such as 'V01'. Never renumber or reuse an ID; to stop
            using a rule set ``active=False`` and keep it in the registry.
        tier: Tier.BLOCKING or Tier.ADVISORY.
        tables: The files the rule validates (FileModel instances).
        description: One-sentence description; this is what the catalogue publishes.
        check_fn: Function taking the tables (keyed by file name) and returning a DataFrame of
            violations with columns table, key, field, value, message.
        halt_on_violation: If True and the rule finds violations, later rules are skipped
            (used for the schema check, which the other rules depend on).
        active: False retires the rule without freeing its ID.
        source: Where the rule's definition comes from (GCF documentation, observed data, ...).
    """

    rule_id: str
    tier: Tier
    tables: tuple[FileModel, ...]
    description: str
    check_fn: CheckFn
    halt_on_violation: bool = False
    active: bool = True
    source: str = ""

    def __post_init__(self) -> None:
        if not RULE_ID_PATTERN.match(self.rule_id):
            raise ValueError(
                f"invalid rule_id {self.rule_id!r}: expected 'V' plus 2-3 digits"
            )
        if not isinstance(self.tier, Tier):
            raise TypeError(
                f"{self.rule_id}: tier must be a Tier, got {self.tier!r}"
            )
        if not self.tables or not all(
            isinstance(m, FileModel) for m in self.tables
        ):
            raise ValueError(
                f"{self.rule_id}: tables must be a non-empty tuple of FileModel"
            )
        if not self.description.strip():
            raise ValueError(f"{self.rule_id}: description must not be empty")
        if not callable(self.check_fn):
            raise TypeError(f"{self.rule_id}: check_fn must be callable")
