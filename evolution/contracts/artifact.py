"""完整 Skill 文档及治理元数据的版本化快照。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
import re

from evolution.contracts.common import (
    ContractType,
    EvolutionTargetType,
    SkillManagedBy,
    SkillSource,
    ensure_bool,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_governance_revision,
    ensure_non_empty_string,
    ensure_sha256,
    ensure_string,
    ensure_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    sha256_text,
    ensure_json_object,
)
from evolution.errors import ContentHashMismatchError, InvalidContractFieldError
from evolution.contracts.target import EvolutionTargetRef

_CONTRACT_NAME = "skill_snapshot"
_FIELDS = (
    "contract_type",
    "schema_version",
    "skill_id",
    "name",
    "description",
    "frontmatter",
    "body",
    "raw_text",
    "source",
    "managed_by",
    "pinned",
    "can_curate",
    "revision",
    "governance_revision",
    "body_sha256",
    "logical_path",
    "captured_at",
)
_WINDOWS_ABSOLUTE_PATH = re.compile(r"^[A-Za-z]:")


def _ensure_logical_skill_path(value: object, name: str) -> str:
    """要求指定 Skill 使用可移植的逻辑路径。"""

    path = ensure_non_empty_string(value, _CONTRACT_NAME, "logical_path")
    if "\\" in path:
        raise InvalidContractFieldError(
            f"{_CONTRACT_NAME}.logical_path: expected a '/' separated logical path; "
            f"actual {path!r} contains a backslash"
        )
    if PurePosixPath(path).is_absolute() or _WINDOWS_ABSOLUTE_PATH.match(path):
        raise InvalidContractFieldError(
            f"{_CONTRACT_NAME}.logical_path: expected a relative logical path; actual {path!r}"
        )
    parts = path.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        raise InvalidContractFieldError(
            f"{_CONTRACT_NAME}.logical_path: expected no empty, '.', or '..' path segments; "
            f"actual {path!r}"
        )
    expected = f"skills/{name}/SKILL.md"
    if path != expected:
        raise InvalidContractFieldError(
            f"{_CONTRACT_NAME}.logical_path: expected {expected!r} for skill name {name!r}; "
            f"actual {path!r}"
        )
    return path


@dataclass(frozen=True, slots=True)
class SkillSnapshot:
    """一个完整 Skill 文件及其治理状态的不可变快照。"""

    contract_type: str
    schema_version: str

    skill_id: str
    name: str
    description: str
    frontmatter: str
    body: str
    raw_text: str

    source: str
    managed_by: str
    pinned: bool
    can_curate: bool

    revision: str
    governance_revision: str
    body_sha256: str

    logical_path: str
    captured_at: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.SKILL_SNAPSHOT,
        )
        ensure_non_empty_string(self.skill_id, _CONTRACT_NAME, "skill_id")
        name = ensure_non_empty_string(self.name, _CONTRACT_NAME, "name")
        ensure_string(self.description, _CONTRACT_NAME, "description")
        ensure_string(self.frontmatter, _CONTRACT_NAME, "frontmatter")
        ensure_non_empty_string(self.body, _CONTRACT_NAME, "body")
        ensure_non_empty_string(self.raw_text, _CONTRACT_NAME, "raw_text")
        ensure_enum_value(self.source, SkillSource, _CONTRACT_NAME, "source")
        ensure_enum_value(self.managed_by, SkillManagedBy, _CONTRACT_NAME, "managed_by")
        pinned = ensure_bool(self.pinned, _CONTRACT_NAME, "pinned")
        can_curate = ensure_bool(self.can_curate, _CONTRACT_NAME, "can_curate")
        if pinned and can_curate:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.can_curate: expected False when pinned is True; "
                f"actual {can_curate!r}"
            )
        revision = ensure_sha256(self.revision, _CONTRACT_NAME, "revision")
        expected_revision = sha256_text(self.raw_text)
        if revision != expected_revision:
            raise ContentHashMismatchError(
                f"{_CONTRACT_NAME}.revision: expected SHA-256 {expected_revision}; "
                f"actual {revision!r}, which does not match raw_text"
            )
        ensure_governance_revision(
            self.governance_revision, _CONTRACT_NAME, "governance_revision"
        )
        body_sha256 = ensure_sha256(self.body_sha256, _CONTRACT_NAME, "body_sha256")
        expected_body_sha256 = sha256_text(self.body)
        if body_sha256 != expected_body_sha256:
            raise ContentHashMismatchError(
                f"{_CONTRACT_NAME}.body_sha256: expected SHA-256 {expected_body_sha256}; "
                f"actual {body_sha256!r}, which does not match body"
            )
        _ensure_logical_skill_path(self.logical_path, name)
        ensure_timezone_datetime(self.captured_at, _CONTRACT_NAME, "captured_at")

    def to_dict(self) -> dict[str, object]:
        """将快照转换为 JSON 兼容的基础值。"""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "frontmatter": self.frontmatter,
            "body": self.body,
            "raw_text": self.raw_text,
            "source": self.source,
            "managed_by": self.managed_by,
            "pinned": self.pinned,
            "can_curate": self.can_curate,
            "revision": self.revision,
            "governance_revision": self.governance_revision,
            "body_sha256": self.body_sha256,
            "logical_path": self.logical_path,
            "captured_at": self.captured_at,
        }

    def to_target_ref(self) -> EvolutionTargetRef:
        """将 Skill 快照转换为通用目标引用，不丢失快照本身。"""

        self._validate()
        return EvolutionTargetRef(
            target_type=EvolutionTargetType.SKILL.value,
            target_id=self.skill_id,
            display_name=self.name,
            revision=self.revision,
            content_sha256=self.body_sha256,
        )

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "SkillSnapshot":
        """从解码后的 JSON 对象严格恢复快照。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.SKILL_SNAPSHOT,
        )
        name = ensure_non_empty_string(object_data["name"], _CONTRACT_NAME, "name")
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            skill_id=ensure_non_empty_string(object_data["skill_id"], _CONTRACT_NAME, "skill_id"),
            name=name,
            description=ensure_string(object_data["description"], _CONTRACT_NAME, "description"),
            frontmatter=ensure_string(object_data["frontmatter"], _CONTRACT_NAME, "frontmatter"),
            body=ensure_non_empty_string(object_data["body"], _CONTRACT_NAME, "body"),
            raw_text=ensure_non_empty_string(object_data["raw_text"], _CONTRACT_NAME, "raw_text"),
            source=ensure_enum_value(object_data["source"], SkillSource, _CONTRACT_NAME, "source"),
            managed_by=ensure_enum_value(
                object_data["managed_by"], SkillManagedBy, _CONTRACT_NAME, "managed_by"
            ),
            pinned=ensure_bool(object_data["pinned"], _CONTRACT_NAME, "pinned"),
            can_curate=ensure_bool(object_data["can_curate"], _CONTRACT_NAME, "can_curate"),
            revision=ensure_sha256(object_data["revision"], _CONTRACT_NAME, "revision"),
            governance_revision=ensure_governance_revision(
                object_data["governance_revision"], _CONTRACT_NAME, "governance_revision"
            ),
            body_sha256=ensure_sha256(
                object_data["body_sha256"], _CONTRACT_NAME, "body_sha256"
            ),
            logical_path=_ensure_logical_skill_path(object_data["logical_path"], name),
            captured_at=ensure_timezone_datetime(
                object_data["captured_at"], _CONTRACT_NAME, "captured_at"
            ),
        )
