"""离线评估分数合同。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from evolution.contracts.common import (
    ContractType,
    DatasetSplit,
    FrozenJSONValue,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_json_object,
    ensure_non_empty_string,
    ensure_score,
    ensure_string,
    ensure_timezone_datetime,
    freeze_json_object,
    reject_unknown_fields,
    require_fields,
    thaw_json_object,
)
from evolution.contracts.target import EvolutionTargetRef
from evolution.errors import InvalidContractFieldError

_CONTRACT_NAME = "evaluation_score"
_FIELDS = (
    "contract_type",
    "schema_version",
    "score_id",
    "run_id",
    "trace_id",
    "example_id",
    "target",
    "dataset_id",
    "dataset_version",
    "split",
    "evaluator_name",
    "evaluator_version",
    "overall_score",
    "metrics",
    "feedback",
    "details",
    "scored_at",
)


@dataclass(frozen=True, slots=True)
class EvaluationScore:
    """记录一个 Trace 在一个评估用例上的确定性分数。"""

    contract_type: str
    schema_version: str

    score_id: str
    run_id: str
    trace_id: str
    example_id: str
    target: EvolutionTargetRef
    dataset_id: str
    dataset_version: str
    split: str

    evaluator_name: str
    evaluator_version: str
    overall_score: float
    metrics: Mapping[str, float]
    feedback: str
    details: Mapping[str, FrozenJSONValue]
    scored_at: str

    def __post_init__(self) -> None:
        self._validate()
        object.__setattr__(self, "overall_score", float(self.overall_score))
        object.__setattr__(
            self,
            "metrics",
            MappingProxyType({key: float(value) for key, value in self.metrics.items()}),
        )
        object.__setattr__(
            self,
            "details",
            freeze_json_object(self.details, _CONTRACT_NAME, "details"),
        )

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.EVALUATION_SCORE,
        )
        for field_name in (
            "score_id",
            "run_id",
            "trace_id",
            "example_id",
            "dataset_id",
            "dataset_version",
            "evaluator_name",
            "evaluator_version",
            "feedback",
        ):
            ensure_non_empty_string(getattr(self, field_name), _CONTRACT_NAME, field_name)
        if not isinstance(self.target, EvolutionTargetRef):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected EvolutionTargetRef; actual "
                f"{type(self.target).__name__} {self.target!r}"
            )
        self.target.to_dict()
        ensure_enum_value(self.split, DatasetSplit, _CONTRACT_NAME, "split")
        ensure_score(self.overall_score, _CONTRACT_NAME, "overall_score")
        if not isinstance(self.metrics, Mapping):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.metrics: expected a JSON object; actual "
                f"{type(self.metrics).__name__} {self.metrics!r}"
            )
        for key, value in self.metrics.items():
            ensure_non_empty_string(key, _CONTRACT_NAME, "metrics key")
            ensure_score(value, _CONTRACT_NAME, f"metrics.{key}")
        freeze_json_object(self.details, _CONTRACT_NAME, "details")
        ensure_timezone_datetime(self.scored_at, _CONTRACT_NAME, "scored_at")

    def to_dict(self) -> dict[str, object]:
        """将分数转换为全新的 JSON 兼容对象。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "score_id": self.score_id,
            "run_id": self.run_id,
            "trace_id": self.trace_id,
            "example_id": self.example_id,
            "target": self.target.to_dict(),
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "split": self.split,
            "evaluator_name": self.evaluator_name,
            "evaluator_version": self.evaluator_version,
            "overall_score": self.overall_score,
            "metrics": dict(self.metrics),
            "feedback": self.feedback,
            "details": thaw_json_object(self.details),
            "scored_at": self.scored_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvaluationScore":
        """从 JSON 对象严格恢复评估分数。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVALUATION_SCORE,
        )
        raw_target = object_data["target"]
        if not isinstance(raw_target, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected a JSON object; actual "
                f"{type(raw_target).__name__} {raw_target!r}"
            )
        raw_metrics = object_data["metrics"]
        if not isinstance(raw_metrics, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.metrics: expected a JSON object; actual "
                f"{type(raw_metrics).__name__} {raw_metrics!r}"
            )
        metrics: dict[str, float] = {}
        for key, value in raw_metrics.items():
            if not isinstance(key, str):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.metrics: expected string keys; actual {key!r}"
                )
            metrics[ensure_non_empty_string(key, _CONTRACT_NAME, "metrics key")] = ensure_score(
                value, _CONTRACT_NAME, f"metrics.{key}"
            )
        raw_details = object_data["details"]
        if not isinstance(raw_details, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.details: expected a JSON object; actual "
                f"{type(raw_details).__name__} {raw_details!r}"
            )
        return cls(
            contract_type=ensure_string(
                object_data["contract_type"], _CONTRACT_NAME, "contract_type"
            ),
            schema_version=ensure_string(
                object_data["schema_version"], _CONTRACT_NAME, "schema_version"
            ),
            score_id=ensure_non_empty_string(
                object_data["score_id"], _CONTRACT_NAME, "score_id"
            ),
            run_id=ensure_non_empty_string(object_data["run_id"], _CONTRACT_NAME, "run_id"),
            trace_id=ensure_non_empty_string(
                object_data["trace_id"], _CONTRACT_NAME, "trace_id"
            ),
            example_id=ensure_non_empty_string(
                object_data["example_id"], _CONTRACT_NAME, "example_id"
            ),
            target=EvolutionTargetRef.from_dict(raw_target),
            dataset_id=ensure_non_empty_string(
                object_data["dataset_id"], _CONTRACT_NAME, "dataset_id"
            ),
            dataset_version=ensure_non_empty_string(
                object_data["dataset_version"], _CONTRACT_NAME, "dataset_version"
            ),
            split=ensure_enum_value(
                object_data["split"], DatasetSplit, _CONTRACT_NAME, "split"
            ),
            evaluator_name=ensure_non_empty_string(
                object_data["evaluator_name"], _CONTRACT_NAME, "evaluator_name"
            ),
            evaluator_version=ensure_non_empty_string(
                object_data["evaluator_version"], _CONTRACT_NAME, "evaluator_version"
            ),
            overall_score=ensure_score(
                object_data["overall_score"], _CONTRACT_NAME, "overall_score"
            ),
            metrics=metrics,
            feedback=ensure_non_empty_string(
                object_data["feedback"], _CONTRACT_NAME, "feedback"
            ),
            details=freeze_json_object(raw_details, _CONTRACT_NAME, "details"),
            scored_at=ensure_timezone_datetime(
                object_data["scored_at"], _CONTRACT_NAME, "scored_at"
            ),
        )
