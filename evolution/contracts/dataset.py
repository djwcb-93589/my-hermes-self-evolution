"""Evaluation dataset example contracts."""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    DatasetSource,
    Difficulty,
    ensure_bool,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_json_object,
    ensure_non_empty_string,
    ensure_string,
    ensure_string_tuple,
    reject_unknown_fields,
    require_fields,
)
from evolution.errors import InvalidContractFieldError

_CONTRACT_NAME = "eval_example"
_FIELDS = (
    "contract_type",
    "schema_version",
    "example_id",
    "task_input",
    "expected_behavior",
    "source",
    "difficulty",
    "category",
    "required_toolsets",
    "fixture_id",
    "critical",
    "tags",
)


@dataclass(frozen=True, slots=True)
class EvalExample:
    """One explicit evaluation case and its expected behavior."""

    contract_type: str
    schema_version: str

    example_id: str
    task_input: str
    expected_behavior: str

    source: str
    difficulty: str
    category: str

    required_toolsets: tuple[str, ...]
    fixture_id: str | None
    critical: bool
    tags: tuple[str, ...]

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME, self.contract_type, self.schema_version, ContractType.EVAL_EXAMPLE
        )
        ensure_non_empty_string(self.example_id, _CONTRACT_NAME, "example_id")
        ensure_non_empty_string(self.task_input, _CONTRACT_NAME, "task_input")
        ensure_non_empty_string(self.expected_behavior, _CONTRACT_NAME, "expected_behavior")
        ensure_enum_value(self.source, DatasetSource, _CONTRACT_NAME, "source")
        ensure_enum_value(self.difficulty, Difficulty, _CONTRACT_NAME, "difficulty")
        ensure_non_empty_string(self.category, _CONTRACT_NAME, "category")
        ensure_string_tuple(self.required_toolsets, _CONTRACT_NAME, "required_toolsets")
        if self.fixture_id is not None:
            ensure_non_empty_string(self.fixture_id, _CONTRACT_NAME, "fixture_id")
        ensure_bool(self.critical, _CONTRACT_NAME, "critical")
        ensure_string_tuple(self.tags, _CONTRACT_NAME, "tags")

    def to_dict(self) -> dict[str, object]:
        """Convert this example to JSON-compatible basic values."""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "example_id": self.example_id,
            "task_input": self.task_input,
            "expected_behavior": self.expected_behavior,
            "source": self.source,
            "difficulty": self.difficulty,
            "category": self.category,
            "required_toolsets": list(self.required_toolsets),
            "fixture_id": self.fixture_id,
            "critical": self.critical,
            "tags": list(self.tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvalExample":
        """Strictly restore an example from a decoded JSON object."""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVAL_EXAMPLE,
        )
        required_toolsets = object_data["required_toolsets"]
        tags = object_data["tags"]
        if not isinstance(required_toolsets, list):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.required_toolsets: expected a JSON array; actual "
                f"{type(required_toolsets).__name__} {required_toolsets!r}"
            )
        if not isinstance(tags, list):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.tags: expected a JSON array; actual "
                f"{type(tags).__name__} {tags!r}"
            )
        required_toolsets_tuple = tuple(required_toolsets)
        tags_tuple = tuple(tags)
        ensure_string_tuple(required_toolsets_tuple, _CONTRACT_NAME, "required_toolsets")
        ensure_string_tuple(tags_tuple, _CONTRACT_NAME, "tags")
        fixture_id = object_data["fixture_id"]
        if fixture_id is not None:
            fixture_id = ensure_non_empty_string(fixture_id, _CONTRACT_NAME, "fixture_id")
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            example_id=ensure_non_empty_string(object_data["example_id"], _CONTRACT_NAME, "example_id"),
            task_input=ensure_non_empty_string(object_data["task_input"], _CONTRACT_NAME, "task_input"),
            expected_behavior=ensure_non_empty_string(
                object_data["expected_behavior"], _CONTRACT_NAME, "expected_behavior"
            ),
            source=ensure_enum_value(object_data["source"], DatasetSource, _CONTRACT_NAME, "source"),
            difficulty=ensure_enum_value(object_data["difficulty"], Difficulty, _CONTRACT_NAME, "difficulty"),
            category=ensure_non_empty_string(object_data["category"], _CONTRACT_NAME, "category"),
            required_toolsets=required_toolsets_tuple,
            fixture_id=fixture_id,
            critical=ensure_bool(object_data["critical"], _CONTRACT_NAME, "critical"),
            tags=tags_tuple,
        )
