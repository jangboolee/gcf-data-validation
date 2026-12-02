from dataclasses import dataclass


@dataclass(frozen=True)
class FileModel:
    file_name: str
    key: str
    columns: tuple[str, ...]
    numeric_columns: tuple[str, ...] = ()
    bool_columns: tuple[str, ...] = ()
    expected_values: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def __post_init__(self) -> None:
        unknown = (
            {self.key}
            | set(self.numeric_columns)
            | set(self.bool_columns)
            | {c for c, _ in self.expected_values}
        ) - set(self.columns)
        if unknown:
            raise ValueError(
                f"{self.file_name}: not in columns: {sorted(unknown)}"
            )

    @property
    def expected_values_map(self) -> dict[str, tuple[str, ...]]:
        return dict(self.expected_values)
