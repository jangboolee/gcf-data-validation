from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """
    Data model of a validation rule with the following attributes:
        1. rule_id (str): Unique identifier for the rule.
        2. tier (str): Rule tier, either `blocking` or `advisory`.
        3. tables (tuple[str]): Range of tables the rules are applicable to.
        4. description (str): Description of the rule.
        5. check_fn (Callable): Function to implement the rule.
    """

    rule_id: str
    tier: str
    tables: tuple[str]
    description: str
    check_fn: Callable
