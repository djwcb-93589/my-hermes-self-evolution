"""评估数据集用例合同。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    DatasetSource,
    Difficulty,
    EvolutionTargetType,
    ensure_bool,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_int,
    ensure_json_object,
    ensure_non_empty_string,
    ensure_string,
    ensure_string_tuple,
    ensure_timezone_datetime,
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
    """一个明确的评估用例及其预期行为。"""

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
        """将用例转换为 JSON 兼容的基础值。"""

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
        """从解码后的 JSON 对象严格恢复用例。"""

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


_DATASET_CONTRACT_NAME = "eval_dataset"
_DATASET_FIELDS = (
    "contract_type",
    "schema_version",
    "dataset_id",
    "dataset_version",
    "target_type",
    "target_id",
    "target_display_name",
    "source",
    "random_seed",
    "train_examples",
    "val_examples",
    "holdout_examples",
    "created_at",
)


@dataclass(frozen=True, slots=True)
class EvalDataset:
    """可复现、按固定种子分割的离线评估数据集。"""

    contract_type: str
    schema_version: str

    dataset_id: str
    dataset_version: str
    target_type: str
    target_id: str
    target_display_name: str
    source: str
    random_seed: int

    train_examples: tuple[EvalExample, ...]
    val_examples: tuple[EvalExample, ...]
    holdout_examples: tuple[EvalExample, ...]
    created_at: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _DATASET_CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.EVAL_DATASET,
        )
        ensure_non_empty_string(self.dataset_id, _DATASET_CONTRACT_NAME, "dataset_id")
        ensure_non_empty_string(
            self.dataset_version, _DATASET_CONTRACT_NAME, "dataset_version"
        )
        ensure_enum_value(
            self.target_type,
            EvolutionTargetType,
            _DATASET_CONTRACT_NAME,
            "target_type",
        )
        ensure_non_empty_string(self.target_id, _DATASET_CONTRACT_NAME, "target_id")
        ensure_non_empty_string(
            self.target_display_name, _DATASET_CONTRACT_NAME, "target_display_name"
        )
        ensure_enum_value(self.source, DatasetSource, _DATASET_CONTRACT_NAME, "source")
        ensure_int(self.random_seed, _DATASET_CONTRACT_NAME, "random_seed")
        all_examples: list[EvalExample] = []
        for split_name, examples in (
            ("train_examples", self.train_examples),
            ("val_examples", self.val_examples),
            ("holdout_examples", self.holdout_examples),
        ):
            if not isinstance(examples, tuple) or not examples:
                raise InvalidContractFieldError(
                    f"{_DATASET_CONTRACT_NAME}.{split_name}: expected a non-empty "
                    f"tuple[EvalExample, ...]; actual {examples!r}"
                )
            for index, example in enumerate(examples):
                if not isinstance(example, EvalExample):
                    raise InvalidContractFieldError(
                        f"{_DATASET_CONTRACT_NAME}.{split_name}[{index}]: expected "
                        f"EvalExample; actual {type(example).__name__} {example!r}"
                    )
                if example.source != self.source:
                    raise InvalidContractFieldError(
                        f"{_DATASET_CONTRACT_NAME}.{split_name}[{index}].source: expected "
                        f"dataset source {self.source!r}; actual {example.source!r}"
                    )
                all_examples.append(example)
        example_ids = [example.example_id for example in all_examples]
        if len(set(example_ids)) != len(example_ids):
            raise InvalidContractFieldError(
                f"{_DATASET_CONTRACT_NAME}: expected globally unique example_id values; "
                "actual duplicate IDs exist"
            )
        ensure_timezone_datetime(self.created_at, _DATASET_CONTRACT_NAME, "created_at")

    def all_examples(self) -> tuple[EvalExample, ...]:
        """按 train、val、holdout 顺序返回所有用例。"""

        return self.train_examples + self.val_examples + self.holdout_examples

    def get_example(self, example_id: str) -> EvalExample:
        """按 ID 返回用例，不存在时抛出明确的合同错误。"""

        ensure_non_empty_string(example_id, _DATASET_CONTRACT_NAME, "example_id")
        for example in self.all_examples():
            if example.example_id == example_id:
                return example
        raise InvalidContractFieldError(
            f"{_DATASET_CONTRACT_NAME}.example_id: expected an ID present in the dataset; "
            f"actual missing {example_id!r}"
        )

    def split_of(self, example_id: str) -> str:
        """返回指定用例所在的分割名称。"""

        ensure_non_empty_string(example_id, _DATASET_CONTRACT_NAME, "example_id")
        for split_name, examples in (
            ("train", self.train_examples),
            ("val", self.val_examples),
            ("holdout", self.holdout_examples),
        ):
            if any(example.example_id == example_id for example in examples):
                return split_name
        raise InvalidContractFieldError(
            f"{_DATASET_CONTRACT_NAME}.example_id: expected an ID present in the dataset; "
            f"actual missing {example_id!r}"
        )

    def to_dict(self) -> dict[str, object]:
        """将数据集转换为全新的 JSON 兼容对象。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "target_display_name": self.target_display_name,
            "source": self.source,
            "random_seed": self.random_seed,
            "train_examples": [example.to_dict() for example in self.train_examples],
            "val_examples": [example.to_dict() for example in self.val_examples],
            "holdout_examples": [example.to_dict() for example in self.holdout_examples],
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvalDataset":
        """从 JSON 对象严格恢复数据集及其嵌套用例。"""

        object_data = ensure_json_object(data, _DATASET_CONTRACT_NAME)
        require_fields(object_data, _DATASET_CONTRACT_NAME, _DATASET_FIELDS)
        reject_unknown_fields(object_data, _DATASET_CONTRACT_NAME, _DATASET_FIELDS)
        ensure_contract_header_values(
            _DATASET_CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVAL_DATASET,
        )

        def decode_split(field_name: str) -> tuple[EvalExample, ...]:
            raw_examples = object_data[field_name]
            if not isinstance(raw_examples, list):
                raise InvalidContractFieldError(
                    f"{_DATASET_CONTRACT_NAME}.{field_name}: expected a JSON array; "
                    f"actual {type(raw_examples).__name__} {raw_examples!r}"
                )
            examples: list[EvalExample] = []
            for index, raw_example in enumerate(raw_examples):
                if not isinstance(raw_example, dict):
                    raise InvalidContractFieldError(
                        f"{_DATASET_CONTRACT_NAME}.{field_name}[{index}]: expected a "
                        f"JSON object; actual {type(raw_example).__name__} {raw_example!r}"
                    )
                try:
                    examples.append(EvalExample.from_dict(raw_example))
                except InvalidContractFieldError as exc:
                    raise InvalidContractFieldError(
                        f"{_DATASET_CONTRACT_NAME}.{field_name}[{index}]: {exc}"
                    ) from exc
            return tuple(examples)

        return cls(
            contract_type=ensure_string(
                object_data["contract_type"], _DATASET_CONTRACT_NAME, "contract_type"
            ),
            schema_version=ensure_string(
                object_data["schema_version"], _DATASET_CONTRACT_NAME, "schema_version"
            ),
            dataset_id=ensure_non_empty_string(
                object_data["dataset_id"], _DATASET_CONTRACT_NAME, "dataset_id"
            ),
            dataset_version=ensure_non_empty_string(
                object_data["dataset_version"], _DATASET_CONTRACT_NAME, "dataset_version"
            ),
            target_type=ensure_enum_value(
                object_data["target_type"],
                EvolutionTargetType,
                _DATASET_CONTRACT_NAME,
                "target_type",
            ),
            target_id=ensure_non_empty_string(
                object_data["target_id"], _DATASET_CONTRACT_NAME, "target_id"
            ),
            target_display_name=ensure_non_empty_string(
                object_data["target_display_name"],
                _DATASET_CONTRACT_NAME,
                "target_display_name",
            ),
            source=ensure_enum_value(
                object_data["source"], DatasetSource, _DATASET_CONTRACT_NAME, "source"
            ),
            random_seed=ensure_int(
                object_data["random_seed"], _DATASET_CONTRACT_NAME, "random_seed"
            ),
            train_examples=decode_split("train_examples"),
            val_examples=decode_split("val_examples"),
            holdout_examples=decode_split("holdout_examples"),
            created_at=ensure_timezone_datetime(
                object_data["created_at"], _DATASET_CONTRACT_NAME, "created_at"
            ),
        )
