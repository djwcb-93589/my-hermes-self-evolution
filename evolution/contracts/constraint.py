"""离线候选约束检查和报告合同。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    FrozenJSONValue,
    ensure_bool,
    ensure_contract_header_values,
    ensure_json_object,
    ensure_non_empty_string,
    ensure_string,
    ensure_timezone_datetime,
    freeze_json_object,
    reject_unknown_fields,
    require_fields,
    thaw_json_object,
)
from evolution.contracts.target import EvolutionTargetRef
from evolution.errors import InvalidContractFieldError

_CHECK_NAME = "constraint_check"
_CHECK_FIELDS = ("name", "passed", "message", "details")
_CONTRACT_NAME = "constraint_report"
_FIELDS = (
    "contract_type",
    "schema_version",
    "report_id",
    "target",
    "candidate_id",
    "validator_name",
    "validator_version",
    "passed",
    "checks",
    "created_at",
)


@dataclass(frozen=True, slots=True)
class ConstraintCheck:
    """表示一条名称稳定且可审计的约束检查结果。"""

    name: str
    passed: bool
    message: str
    details: Mapping[str, FrozenJSONValue]

    def __post_init__(self) -> None:
        self._validate()
        object.__setattr__(
            self,
            "details",
            freeze_json_object(self.details, _CHECK_NAME, "details"),
        )

    def _validate(self) -> None:
        ensure_non_empty_string(self.name, _CHECK_NAME, "name")
        ensure_bool(self.passed, _CHECK_NAME, "passed")
        ensure_non_empty_string(self.message, _CHECK_NAME, "message")
        freeze_json_object(self.details, _CHECK_NAME, "details")

    def to_dict(self) -> dict[str, object]:
        """将检查结果转换为全新的 JSON 兼容对象。"""

        self._validate()
        return {
            "name": self.name,
            "passed": self.passed,
            "message": self.message,
            "details": thaw_json_object(self.details),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "ConstraintCheck":
        """从 JSON 对象严格恢复单项检查。"""

        object_data = ensure_json_object(data, _CHECK_NAME)
        require_fields(object_data, _CHECK_NAME, _CHECK_FIELDS)
        reject_unknown_fields(object_data, _CHECK_NAME, _CHECK_FIELDS)
        raw_details = object_data["details"]
        if not isinstance(raw_details, dict):
            raise InvalidContractFieldError(
                f"{_CHECK_NAME}.details: expected a JSON object; actual "
                f"{type(raw_details).__name__} {raw_details!r}"
            )
        return cls(
            name=ensure_non_empty_string(object_data["name"], _CHECK_NAME, "name"),
            passed=ensure_bool(object_data["passed"], _CHECK_NAME, "passed"),
            message=ensure_non_empty_string(object_data["message"], _CHECK_NAME, "message"),
            details=freeze_json_object(raw_details, _CHECK_NAME, "details"),
        )


@dataclass(frozen=True, slots=True)
class ConstraintReport:
    """记录一次基线或候选版本的离线约束检查汇总。"""

    contract_type: str
    schema_version: str

    report_id: str
    target: EvolutionTargetRef
    candidate_id: str | None
    validator_name: str
    validator_version: str
    passed: bool
    checks: tuple[ConstraintCheck, ...]
    created_at: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.CONSTRAINT_REPORT,
        )
        ensure_non_empty_string(self.report_id, _CONTRACT_NAME, "report_id")
        if not isinstance(self.target, EvolutionTargetRef):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected EvolutionTargetRef; actual "
                f"{type(self.target).__name__} {self.target!r}"
            )
        self.target.to_dict()
        if self.candidate_id is not None:
            ensure_non_empty_string(self.candidate_id, _CONTRACT_NAME, "candidate_id")
        ensure_non_empty_string(self.validator_name, _CONTRACT_NAME, "validator_name")
        ensure_non_empty_string(
            self.validator_version, _CONTRACT_NAME, "validator_version"
        )
        ensure_bool(self.passed, _CONTRACT_NAME, "passed")
        if not isinstance(self.checks, tuple) or not self.checks:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.checks: expected a non-empty tuple[ConstraintCheck, ...]; "
                f"actual {self.checks!r}"
            )
        for index, check in enumerate(self.checks):
            if not isinstance(check, ConstraintCheck):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.checks[{index}]: expected ConstraintCheck; "
                    f"actual {type(check).__name__} {check!r}"
                )
        names = [check.name for check in self.checks]
        if len(set(names)) != len(names):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.checks: expected unique check names; actual duplicates exist"
            )
        if self.passed != all(check.passed for check in self.checks):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.passed: expected the conjunction of all checks; "
                f"actual {self.passed!r}"
            )
        ensure_timezone_datetime(self.created_at, _CONTRACT_NAME, "created_at")

    def to_dict(self) -> dict[str, object]:
        """将约束报告转换为全新的 JSON 兼容对象。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "report_id": self.report_id,
            "target": self.target.to_dict(),
            "candidate_id": self.candidate_id,
            "validator_name": self.validator_name,
            "validator_version": self.validator_version,
            "passed": self.passed,
            "checks": [check.to_dict() for check in self.checks],
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "ConstraintReport":
        """从 JSON 对象严格恢复约束报告。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.CONSTRAINT_REPORT,
        )
        raw_target = object_data["target"]
        if not isinstance(raw_target, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target: expected a JSON object; actual "
                f"{type(raw_target).__name__} {raw_target!r}"
            )
        raw_checks = object_data["checks"]
        if not isinstance(raw_checks, list):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.checks: expected a JSON array; actual "
                f"{type(raw_checks).__name__} {raw_checks!r}"
            )
        checks: list[ConstraintCheck] = []
        for index, raw_check in enumerate(raw_checks):
            if not isinstance(raw_check, dict):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.checks[{index}]: expected a JSON object; actual "
                    f"{type(raw_check).__name__} {raw_check!r}"
                )
            try:
                checks.append(ConstraintCheck.from_dict(raw_check))
            except InvalidContractFieldError as exc:
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.checks[{index}]: {exc}"
                ) from exc
        candidate_id = object_data["candidate_id"]
        if candidate_id is not None:
            candidate_id = ensure_non_empty_string(
                candidate_id, _CONTRACT_NAME, "candidate_id"
            )
        return cls(
            contract_type=ensure_string(
                object_data["contract_type"], _CONTRACT_NAME, "contract_type"
            ),
            schema_version=ensure_string(
                object_data["schema_version"], _CONTRACT_NAME, "schema_version"
            ),
            report_id=ensure_non_empty_string(
                object_data["report_id"], _CONTRACT_NAME, "report_id"
            ),
            target=EvolutionTargetRef.from_dict(raw_target),
            candidate_id=candidate_id,
            validator_name=ensure_non_empty_string(
                object_data["validator_name"], _CONTRACT_NAME, "validator_name"
            ),
            validator_version=ensure_non_empty_string(
                object_data["validator_version"], _CONTRACT_NAME, "validator_version"
            ),
            passed=ensure_bool(object_data["passed"], _CONTRACT_NAME, "passed"),
            checks=tuple(checks),
            created_at=ensure_timezone_datetime(
                object_data["created_at"], _CONTRACT_NAME, "created_at"
            ),
        )
