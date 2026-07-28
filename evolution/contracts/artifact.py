"""Versioned snapshots of Skill text."""

from __future__ import annotations

from dataclasses import dataclass

from evolution.errors import ContentHashMismatchError
from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    ContractType,
    ensure_contract_header_values,
    ensure_non_empty_string,
    ensure_sha256,
    ensure_string,
    ensure_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    sha256_text,
    ensure_json_object,
)

_CONTRACT_NAME = "skill_snapshot"
_FIELDS = (
    "contract_type",
    "schema_version",
    "name",
    "description",
    "frontmatter",
    "body",
    "raw_text",
    "revision",
    "governance_revision",
    "source",
    "logical_path",
    "content_sha256",
    "captured_at",
)


@dataclass(frozen=True, slots=True)
class SkillSnapshot:
    """An immutable, logical-path reference to a captured Skill document."""

    contract_type: str
    schema_version: str

    name: str
    description: str
    frontmatter: str
    body: str
    raw_text: str

    revision: str
    governance_revision: str
    source: str

    logical_path: str
    content_sha256: str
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
        ensure_non_empty_string(self.name, _CONTRACT_NAME, "name")
        ensure_string(self.description, _CONTRACT_NAME, "description")
        ensure_string(self.frontmatter, _CONTRACT_NAME, "frontmatter")
        ensure_non_empty_string(self.body, _CONTRACT_NAME, "body")
        ensure_non_empty_string(self.raw_text, _CONTRACT_NAME, "raw_text")
        ensure_non_empty_string(self.revision, _CONTRACT_NAME, "revision")
        ensure_non_empty_string(
            self.governance_revision, _CONTRACT_NAME, "governance_revision"
        )
        ensure_string(self.source, _CONTRACT_NAME, "source")
        ensure_non_empty_string(self.logical_path, _CONTRACT_NAME, "logical_path")
        ensure_sha256(self.content_sha256, _CONTRACT_NAME, "content_sha256")
        expected_hash = sha256_text(self.raw_text)
        if self.content_sha256 != expected_hash:
            raise ContentHashMismatchError(
                f"{_CONTRACT_NAME}.content_sha256: expected SHA-256 {expected_hash}; "
                f"actual {self.content_sha256!r}, which does not match raw_text"
            )
        ensure_timezone_datetime(self.captured_at, _CONTRACT_NAME, "captured_at")

    def to_dict(self) -> dict[str, object]:
        """Convert this snapshot to JSON-compatible basic values."""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "name": self.name,
            "description": self.description,
            "frontmatter": self.frontmatter,
            "body": self.body,
            "raw_text": self.raw_text,
            "revision": self.revision,
            "governance_revision": self.governance_revision,
            "source": self.source,
            "logical_path": self.logical_path,
            "content_sha256": self.content_sha256,
            "captured_at": self.captured_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "SkillSnapshot":
        """Strictly restore a snapshot from a decoded JSON object."""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.SKILL_SNAPSHOT,
        )
        return cls(
            contract_type=object_data["contract_type"],  # type: ignore[arg-type]
            schema_version=object_data["schema_version"],  # type: ignore[arg-type]
            name=ensure_non_empty_string(object_data["name"], _CONTRACT_NAME, "name"),
            description=ensure_string(object_data["description"], _CONTRACT_NAME, "description"),
            frontmatter=ensure_string(object_data["frontmatter"], _CONTRACT_NAME, "frontmatter"),
            body=ensure_non_empty_string(object_data["body"], _CONTRACT_NAME, "body"),
            raw_text=ensure_non_empty_string(object_data["raw_text"], _CONTRACT_NAME, "raw_text"),
            revision=ensure_non_empty_string(object_data["revision"], _CONTRACT_NAME, "revision"),
            governance_revision=ensure_non_empty_string(
                object_data["governance_revision"], _CONTRACT_NAME, "governance_revision"
            ),
            source=ensure_string(object_data["source"], _CONTRACT_NAME, "source"),
            logical_path=ensure_non_empty_string(
                object_data["logical_path"], _CONTRACT_NAME, "logical_path"
            ),
            content_sha256=ensure_sha256(
                object_data["content_sha256"], _CONTRACT_NAME, "content_sha256"
            ),
            captured_at=ensure_timezone_datetime(
                object_data["captured_at"], _CONTRACT_NAME, "captured_at"
            ),
        )
