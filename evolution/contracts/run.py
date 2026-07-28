"""一次离线自进化运行的通用元数据。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    RunStatus,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_int,
    ensure_non_empty_string,
    ensure_optional_non_empty_string,
    ensure_string,
    ensure_timezone_datetime,
    parse_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    ensure_json_object,
)
from evolution.contracts.target import EvolutionTargetRef
from evolution.errors import InvalidContractFieldError

_CONTRACT_NAME = "evolution_run_manifest"
_FIELDS = (
    "contract_type",
    "schema_version",
    "run_id",
    "status",
    "target",
    "dataset_id",
    "dataset_version",
    "random_seed",
    "optimizer_name",
    "optimizer_model",
    "judge_model",
    "created_at",
    "completed_at",
)


@dataclass(frozen=True, slots=True)
class EvolutionRunManifest:
    """记录通用进化目标、可复现输入和运行生命周期。"""

    contract_type: str
    schema_version: str

    run_id: str
    status: str

    target: EvolutionTargetRef

    dataset_id: str
    dataset_version: str
    random_seed: int

    optimizer_name: str | None
    optimizer_model: str | None
    judge_model: str | None

    created_at: str
    completed_at: str | None

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.EVOLUTION_RUN_MANIFEST,
        )
        ensure_non_empty_string(self.run_id, _CONTRACT_NAME, "run_id")
        status = ensure_enum_value(self.status, RunStatus, _CONTRACT_NAME, "status")
        if not isinstance(self.target, EvolutionTargetRef):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected EvolutionTargetRef; actual "
                f"{type(self.target).__name__} {self.target!r}"
            )
        self.target.to_dict()
        ensure_non_empty_string(self.dataset_id, _CONTRACT_NAME, "dataset_id")
        ensure_non_empty_string(self.dataset_version, _CONTRACT_NAME, "dataset_version")
        ensure_int(self.random_seed, _CONTRACT_NAME, "random_seed")
        ensure_optional_non_empty_string(self.optimizer_name, _CONTRACT_NAME, "optimizer_name")
        ensure_optional_non_empty_string(self.optimizer_model, _CONTRACT_NAME, "optimizer_model")
        ensure_optional_non_empty_string(self.judge_model, _CONTRACT_NAME, "judge_model")
        ensure_timezone_datetime(self.created_at, _CONTRACT_NAME, "created_at")
        if status in {RunStatus.CREATED.value, RunStatus.RUNNING.value}:
            if self.completed_at is not None:
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.completed_at: expected None for non-terminal status "
                    f"{status!r}; actual {self.completed_at!r}"
                )
            return
        if self.completed_at is None:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.completed_at: expected a timestamp for terminal status "
                f"{status!r}; actual None"
            )
        ensure_timezone_datetime(self.completed_at, _CONTRACT_NAME, "completed_at")
        created_at = parse_timezone_datetime(self.created_at, _CONTRACT_NAME, "created_at")
        completed_at = parse_timezone_datetime(
            self.completed_at, _CONTRACT_NAME, "completed_at"
        )
        if completed_at < created_at:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.completed_at: expected a timestamp not earlier than "
                f"created_at {self.created_at!r}; actual {self.completed_at!r}"
            )

    def to_dict(self) -> dict[str, object]:
        """将运行清单转换为全新的 JSON 兼容普通对象。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "status": self.status,
            "target": self.target.to_dict(),
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "random_seed": self.random_seed,
            "optimizer_name": self.optimizer_name,
            "optimizer_model": self.optimizer_model,
            "judge_model": self.judge_model,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvolutionRunManifest":
        """从 JSON 对象严格恢复通用运行清单。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVOLUTION_RUN_MANIFEST,
        )
        raw_target = object_data["target"]
        if not isinstance(raw_target, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected a JSON object; actual "
                f"{type(raw_target).__name__} {raw_target!r}"
            )
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            run_id=ensure_non_empty_string(object_data["run_id"], _CONTRACT_NAME, "run_id"),
            status=ensure_enum_value(object_data["status"], RunStatus, _CONTRACT_NAME, "status"),
            target=EvolutionTargetRef.from_dict(raw_target),
            dataset_id=ensure_non_empty_string(object_data["dataset_id"], _CONTRACT_NAME, "dataset_id"),
            dataset_version=ensure_non_empty_string(
                object_data["dataset_version"], _CONTRACT_NAME, "dataset_version"
            ),
            random_seed=ensure_int(object_data["random_seed"], _CONTRACT_NAME, "random_seed"),
            optimizer_name=ensure_optional_non_empty_string(
                object_data["optimizer_name"], _CONTRACT_NAME, "optimizer_name"
            ),
            optimizer_model=ensure_optional_non_empty_string(
                object_data["optimizer_model"], _CONTRACT_NAME, "optimizer_model"
            ),
            judge_model=ensure_optional_non_empty_string(
                object_data["judge_model"], _CONTRACT_NAME, "judge_model"
            ),
            created_at=ensure_timezone_datetime(
                object_data["created_at"], _CONTRACT_NAME, "created_at"
            ),
            completed_at=(
                None
                if object_data["completed_at"] is None
                else ensure_timezone_datetime(
                    object_data["completed_at"], _CONTRACT_NAME, "completed_at"
                )
            ),
        )
