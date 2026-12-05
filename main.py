from scripts import (
    build_country_master,
    build_data_dictionary,
    build_rule_catalogue,
    run_validation_rules,
)


def main() -> None:

    build_country_master()
    build_data_dictionary()
    build_rule_catalogue()
    run_validation_rules()


if __name__ == "__main__":
    main()
