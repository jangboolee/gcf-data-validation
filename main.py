from scripts import (
    build_country_master,
    build_data_dictionary,
    build_rule_catalogue,
    run_validation_rules,
)


def build_documents() -> None:
    """Wraps all document building functions into a single function."""

    build_country_master()
    build_data_dictionary()
    build_rule_catalogue()


OPTIONS = {
    "1": ("Only build the validation documents.", (build_documents,)),
    "2": ("Only run the validation checks.", (run_validation_rules,)),
    "3": (
        "Execute entire validation pipeline.",
        (build_documents, run_validation_rules),
    ),
}


def prompt_user_input() -> str:
    """Function to prompt user for a valid input for validation pipeline
    execution.

    Returns:
        str: The user's choice, either "1", "2" or "3".
    """

    keys = ", ".join(OPTIONS)
    print("Input an option:")
    for key, (label, _) in OPTIONS.items():
        print(f"\t{key}: {label}")
    while True:
        choice = input(f"Enter {keys}: ").strip()
        if choice in OPTIONS:
            return choice
        print(f"{choice!r} is invalid. Please enter one of {keys}.")


def run_validation_pipeline(option: str) -> None:
    """Function to selectively execute steps of the validation pipeline based
    on the user's response.

    Args:
        option (str): The user's choice, either "1", "2" or "3".
    """

    for step in OPTIONS[option][1]:
        step()


def main() -> None:
    run_validation_pipeline(prompt_user_input())


if __name__ == "__main__":
    main()
