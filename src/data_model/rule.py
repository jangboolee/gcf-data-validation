from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from src.data_model.file_model import FileModel

if TYPE_CHECKING:
    import pandas as pd

    Tables = Mapping[str, pd.DataFrame]
    CheckFn = Callable[[Tables], pd.DataFrame]

# Regex pattern to verify rule ID format
RULE_ID_PATTERN = re.compile(r"^V\d{2,3}$")


class Tier(Enum):
    """Enum that dictates rule tier, either blocking or advisory:
    1. BLOCKING: A submission system would reject the record.
    2. ADVISORY: A warning is given to the submitter.
    """

    BLOCKING = "blocking"
    ADVISORY = "advisory"


@dataclass(frozen=True)
class Rule:
    """A validation rule.

    Attributes:
        rule_id (str): Stable identifier such as 'V01'.
        tier (Tier): BLOCKING or ADVISORY to indicate the rule's tier.
        tables (tuple[FileModel, ...]): The files the rule validates,
            represented as FileModel instances.
        description (str): One-sentence description; used for rule catalogue
            publishing.
        check_fn (CheckFn): Function taking the tables (keyed by file name) and
            returning a DataFrame of violations with columns table, key, field,
                value, message.
        halt_on_violation (bool, optional): If True and the rule finds
            violations, later rules are skipped. Defaults to False.
        active (bool, optional): False retires the rule without freeing its ID.
            Defaults to True.
        source (str, optional): The source where the rule's definition comes
            from. Defaults to "".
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
        """Rule-level post-initialization validation checks."""

        # 00: Check that the rule ID is a valid pattern
        if not RULE_ID_PATTERN.match(self.rule_id):
            raise ValueError(
                f"invalid rule_id {self.rule_id!r}: expected 'V' plus 2-3 digits"
            )
        # 01: Check that the tier is a Tier Enum
        if not isinstance(self.tier, Tier):
            raise TypeError(
                f"{self.rule_id}: tier must be a Tier, got {self.tier!r}"
            )
        # 02: Check that the tables are defined using FileModel objects
        if not self.tables or not all(
            isinstance(m, FileModel) for m in self.tables
        ):
            raise ValueError(
                f"{self.rule_id}: tables must be a non-empty tuple of FileModel"
            )
        # 03: Check that the rule has a description
        if not self.description.strip():
            raise ValueError(f"{self.rule_id}: description must not be empty")
        # 04: Check that the check function is callable
        if not callable(self.check_fn):
            raise TypeError(f"{self.rule_id}: check_fn must be callable")
