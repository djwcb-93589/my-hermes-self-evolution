"""Metadata for one offline self-evolution run."""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    RunStatus,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_governance_revision,
    ensure_int,
    ensure_non_empty_string,
    ensure_optional_non_empty_string,
    ensure_sha256,
    ensure_string,
    ensure_timezone_datetime,
    parse_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    ensure_json_object,
)
from evolution.errors import InvalidContractFieldError

_CONTRACT_NAME = "evolution_run_manifest"
_FIELDS = (
    "contract_type",
    "schema_version",
    "run_id",
    "status",
    "skill_id",
    "skill_name",
    "baseline_revision",
    "baseline_governance_revision",
    "baseline_body_sha256",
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
    """The reproducible inputs and lifecycle state of an offline run."""

    contract_type: str
    schema_version: str

    run_id: str
    status: str

    skill_id: str
    skill_name: str
    baseline_revision: str
    baseline_governance_revision: str
    baseline_body_sha256: str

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
        ensure_non_empty_string(self.skill_id, _CONTRACT_NAME, "skill_id")
        ensure_non_empty_string(self.skill_name, _CONTRACT_NAME, "skill_name")
        ensure_sha256(self.baseline_revision, _CONTRACT_NAME, "baseline_revision")
        ensure_governance_revision(
            self.baseline_governance_revision,
            _CONTRACT_NAME,
            "baseline_governance_revision",
        )
        ensure_sha256(
            self.baseline_body_sha256, _CONTRACT_NAME, "baseline_body_sha256"
        )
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
        """Convert this manifest to JSON-compatible basic values."""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "run_id": self.run_id,
            "status": self.status,
            "skill_id": self.skill_id,
            "skill_name": self.skill_name,
            "baseline_revision": self.baseline_revision,
            "baseline_governance_revision": self.baseline_governance_revision,
            "baseline_body_sha256": self.baseline_body_sha256,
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
        """Strictly restore a run manifest from a decoded JSON object."""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVOLUTION_RUN_MANIFEST,
        )
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            run_id=ensure_non_empty_string(object_data["run_id"], _CONTRACT_NAME, "run_id"),
            status=ensure_enum_value(object_data["status"], RunStatus, _CONTRACT_NAME, "status"),
            skill_id=ensure_non_empty_string(object_data["skill_id"], _CONTRACT_NAME, "skill_id"),
            skill_name=ensure_non_empty_string(object_data["skill_name"], _CONTRACT_NAME, "skill_name"),
            baseline_revision=ensure_sha256(
                object_data["baseline_revision"], _CONTRACT_NAME, "baseline_revision"
            ),
            baseline_governance_revision=ensure_governance_revision(
                object_data["baseline_governance_revision"],
                _CONTRACT_NAME,
                "baseline_governance_revision",
            ),
            baseline_body_sha256=ensure_sha256(
                object_data["baseline_body_sha256"],
                _CONTRACT_NAME,
                "baseline_body_sha256",
            ),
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
