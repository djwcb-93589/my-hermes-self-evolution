"""通用进化目标的身份和版本引用。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    EvolutionTargetType,
    ensure_enum_value,
    ensure_non_empty_string,
    ensure_sha256,
    reject_unknown_fields,
    require_fields,
    ensure_json_object,
)
from evolution.errors import InvalidContractFieldError

_CONTRACT_NAME = "evolution_target_ref"
_FIELDS = (
    "target_type",
    "target_id",
    "display_name",
    "revision",
    "content_sha256",
)


@dataclass(frozen=True, slots=True)
class EvolutionTargetRef:
    """所有进化目标共有的稳定身份、展示名称和版本摘要。"""

    target_type: str
    target_id: str
    display_name: str
    revision: str
    content_sha256: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        ensure_enum_value(
            self.target_type,
            EvolutionTargetType,
            _CONTRACT_NAME,
            "target_type",
        )
        ensure_non_empty_string(self.target_id, _CONTRACT_NAME, "target_id")
        ensure_non_empty_string(self.display_name, _CONTRACT_NAME, "display_name")
        ensure_sha256(self.revision, _CONTRACT_NAME, "revision")
        ensure_sha256(self.content_sha256, _CONTRACT_NAME, "content_sha256")

    def to_dict(self) -> dict[str, object]:
        """将目标引用转换为全新的普通 JSON 对象。"""

        self._validate()
        return {
            "target_type": self.target_type,
            "target_id": self.target_id,
            "display_name": self.display_name,
            "revision": self.revision,
            "content_sha256": self.content_sha256,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvolutionTargetRef":
        """从 JSON 对象严格恢复目标引用。"""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        target_type = object_data["target_type"]
        if not isinstance(target_type, str):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.target_type: expected a target type string; "
                f"actual {type(target_type).__name__} {target_type!r}"
            )
        return cls(
            target_type=ensure_enum_value(
                target_type,
                EvolutionTargetType,
                _CONTRACT_NAME,
                "target_type",
            ),
            target_id=ensure_non_empty_string(
                object_data["target_id"], _CONTRACT_NAME, "target_id"
            ),
            display_name=ensure_non_empty_string(
                object_data["display_name"], _CONTRACT_NAME, "display_name"
            ),
            revision=ensure_sha256(
                object_data["revision"], _CONTRACT_NAME, "revision"
            ),
            content_sha256=ensure_sha256(
                object_data["content_sha256"], _CONTRACT_NAME, "content_sha256"
            ),
        )
