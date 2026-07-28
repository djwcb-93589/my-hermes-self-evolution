"""供后续受控应用的不可变候选 Skill 版本。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    EvolutionTargetType,
    ensure_contract_header_values,
    ensure_governance_revision,
    ensure_non_empty_string,
    ensure_optional_non_empty_string,
    ensure_sha256,
    ensure_string,
    ensure_string_tuple,
    ensure_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    sha256_text,
    ensure_json_object,
)
from evolution.errors import ContentHashMismatchError, InvalidContractFieldError
from evolution.contracts.target import EvolutionTargetRef

_CONTRACT_NAME = "skill_candidate"
_FIELDS = (
    "contract_type",
    "schema_version",
    "candidate_id",
    "skill_id",
    "skill_name",
    "body",
    "body_sha256",
    "baseline_revision",
    "baseline_governance_revision",
    "baseline_body_sha256",
    "parent_candidate_id",
    "change_summary",
    "mutation_reason",
    "feedback_ids",
    "created_at",
)


@dataclass(frozen=True, slots=True)
class SkillCandidate:
    """包含足够来源信息、可供后续治理的候选 Skill 正文。"""

    contract_type: str
    schema_version: str

    candidate_id: str
    skill_id: str
    skill_name: str

    body: str
    body_sha256: str

    baseline_revision: str
    baseline_governance_revision: str
    baseline_body_sha256: str

    parent_candidate_id: str | None
    change_summary: str
    mutation_reason: str
    feedback_ids: tuple[str, ...]

    created_at: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.SKILL_CANDIDATE,
        )
        ensure_non_empty_string(self.candidate_id, _CONTRACT_NAME, "candidate_id")
        ensure_non_empty_string(self.skill_id, _CONTRACT_NAME, "skill_id")
        ensure_non_empty_string(self.skill_name, _CONTRACT_NAME, "skill_name")
        ensure_non_empty_string(self.body, _CONTRACT_NAME, "body")
        body_sha256 = ensure_sha256(self.body_sha256, _CONTRACT_NAME, "body_sha256")
        expected_hash = sha256_text(self.body)
        if body_sha256 != expected_hash:
            raise ContentHashMismatchError(
                f"{_CONTRACT_NAME}.body_sha256: expected SHA-256 {expected_hash}; "
                f"actual {body_sha256!r}, which does not match body"
            )
        ensure_sha256(self.baseline_revision, _CONTRACT_NAME, "baseline_revision")
        ensure_governance_revision(
            self.baseline_governance_revision,
            _CONTRACT_NAME,
            "baseline_governance_revision",
        )
        ensure_sha256(
            self.baseline_body_sha256, _CONTRACT_NAME, "baseline_body_sha256"
        )
        parent_id = ensure_optional_non_empty_string(
            self.parent_candidate_id, _CONTRACT_NAME, "parent_candidate_id"
        )
        if parent_id is not None and parent_id == self.candidate_id:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.parent_candidate_id: expected an id different from "
                f"candidate_id; actual {parent_id!r}"
            )
        ensure_non_empty_string(self.change_summary, _CONTRACT_NAME, "change_summary")
        ensure_non_empty_string(self.mutation_reason, _CONTRACT_NAME, "mutation_reason")
        ensure_string_tuple(self.feedback_ids, _CONTRACT_NAME, "feedback_ids")
        ensure_timezone_datetime(self.created_at, _CONTRACT_NAME, "created_at")

    def to_dict(self) -> dict[str, object]:
        """将候选版本转换为 JSON 兼容的基础值。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "candidate_id": self.candidate_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill_name,
            "body": self.body,
            "body_sha256": self.body_sha256,
            "baseline_revision": self.baseline_revision,
            "baseline_governance_revision": self.baseline_governance_revision,
            "baseline_body_sha256": self.baseline_body_sha256,
            "parent_candidate_id": self.parent_candidate_id,
            "change_summary": self.change_summary,
            "mutation_reason": self.mutation_reason,
            "feedback_ids": list(self.feedback_ids),
            "created_at": self.created_at,
        }

    def baseline_target_ref(self) -> EvolutionTargetRef:
        """将候选版本的基线转换为通用目标引用。"""

        self._validate()
        return EvolutionTargetRef(
            target_type=EvolutionTargetType.SKILL.value,
            target_id=self.skill_id,
            display_name=self.skill_name,
            revision=self.baseline_revision,
            content_sha256=self.baseline_body_sha256,
        )

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "SkillCandidate":
        """从解码后的 JSON 对象严格恢复候选版本。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.SKILL_CANDIDATE,
        )
        raw_feedback_ids = object_data["feedback_ids"]
        if not isinstance(raw_feedback_ids, list):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.feedback_ids: expected a JSON array; actual "
                f"{type(raw_feedback_ids).__name__} {raw_feedback_ids!r}"
            )
        feedback_ids = tuple(raw_feedback_ids)
        ensure_string_tuple(feedback_ids, _CONTRACT_NAME, "feedback_ids")
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            candidate_id=ensure_non_empty_string(
                object_data["candidate_id"], _CONTRACT_NAME, "candidate_id"
            ),
            skill_id=ensure_non_empty_string(object_data["skill_id"], _CONTRACT_NAME, "skill_id"),
            skill_name=ensure_non_empty_string(
                object_data["skill_name"], _CONTRACT_NAME, "skill_name"
            ),
            body=ensure_non_empty_string(object_data["body"], _CONTRACT_NAME, "body"),
            body_sha256=ensure_sha256(object_data["body_sha256"], _CONTRACT_NAME, "body_sha256"),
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
            parent_candidate_id=ensure_optional_non_empty_string(
                object_data["parent_candidate_id"], _CONTRACT_NAME, "parent_candidate_id"
            ),
            change_summary=ensure_non_empty_string(
                object_data["change_summary"], _CONTRACT_NAME, "change_summary"
            ),
            mutation_reason=ensure_non_empty_string(
                object_data["mutation_reason"], _CONTRACT_NAME, "mutation_reason"
            ),
            feedback_ids=feedback_ids,
            created_at=ensure_timezone_datetime(
                object_data["created_at"], _CONTRACT_NAME, "created_at"
            ),
        )
