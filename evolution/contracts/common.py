"""Shared enums, JSON freezing, and small validation helpers."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from enum import StrEnum
import hashlib
import math
import re
from types import MappingProxyType
from typing import TypeAlias, cast

from evolution.errors import (
    ContractTypeMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

CONTRACT_SCHEMA_VERSION = "1.0"


class ContractType(StrEnum):
    SKILL_SNAPSHOT = "skill_snapshot"
    EVAL_EXAMPLE = "eval_example"
    EVALUATION_TRACE = "evaluation_trace"
    SKILL_CANDIDATE = "skill_candidate"
    EVOLUTION_RUN_MANIFEST = "evolution_run_manifest"


class ArtifactType(StrEnum):
    SKILL = "skill"


class DatasetSource(StrEnum):
    GOLDEN = "golden"
    SYNTHETIC = "synthetic"
    SESSION = "session"


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class SkillSource(StrEnum):
    LOCAL = "local"
    BUNDLED = "bundled"
    INSTALLED = "installed"
    EXTERNAL = "external"


class SkillManagedBy(StrEnum):
    USER = "user"
    CURATOR = "curator"
    SYSTEM = "system"
    EXTERNAL = "external"


class TraceEventType(StrEnum):
    RUN_START = "run_start"
    MODEL_CALL = "model_call"
    ASSISTANT_OUTPUT = "assistant_output"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"
    RUN_END = "run_end"


class RunStatus(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


JSONScalar: TypeAlias = str | int | float | bool | None
FrozenJSONValue: TypeAlias = JSONScalar | tuple["FrozenJSONValue", ...] | Mapping[str, "FrozenJSONValue"]

_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def describe_value(value: object) -> str:
    """Return a compact, useful description for validation messages."""

    return f"{type(value).__name__} {value!r}"


def ensure_json_object(
    value: object, contract_name: str, field_name: str = "document"
) -> dict[str, object]:
    """Require a decoded JSON object represented by a string-keyed dict."""

    if not isinstance(value, dict):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a JSON object; actual {describe_value(value)}"
        )
    for key in value:
        if not isinstance(key, str):
            raise InvalidContractFieldError(
                f"{contract_name}.{field_name}: expected string object keys; "
                f"actual key {describe_value(key)}"
            )
    return value


def require_fields(
    data: dict[str, object], contract_name: str, fields: Iterable[str]
) -> None:
    """Reject a mapping that is missing any required fields."""

    for field_name in fields:
        if field_name not in data:
            raise MissingContractFieldError(
                f"{contract_name}.{field_name}: expected a required field; actual field is missing"
            )


def reject_unknown_fields(
    data: dict[str, object], contract_name: str, fields: Iterable[str]
) -> None:
    """Reject fields that are not part of the explicit contract schema."""

    allowed = set(fields)
    for field_name in data:
        if field_name not in allowed:
            raise UnknownContractFieldError(
                f"{contract_name}.{field_name}: expected a known contract field; actual field is unknown"
            )


def ensure_contract_header_values(
    contract_name: str,
    contract_type: object,
    schema_version: object,
    expected_type: ContractType,
) -> None:
    """Validate the two fields shared by every top-level contract."""

    if not isinstance(contract_type, str) or contract_type != expected_type.value:
        raise ContractTypeMismatchError(
            f"{contract_name}.contract_type: expected {expected_type.value!r}; "
            f"actual {describe_value(contract_type)}"
        )
    ensure_schema_version(schema_version, contract_name, "schema_version")


def ensure_schema_version(value: object, contract_name: str, field_name: str) -> str:
    """Require the one schema version explicitly supported by this reader."""

    if not isinstance(value, str):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected exact schema version "
            f"{CONTRACT_SCHEMA_VERSION!r}; actual {describe_value(value)}"
        )
    if value != CONTRACT_SCHEMA_VERSION:
        raise UnsupportedSchemaVersionError(
            f"{contract_name}.{field_name}: expected exact schema version "
            f"{CONTRACT_SCHEMA_VERSION!r}; actual {value!r}"
        )
    return value


def ensure_string(value: object, contract_name: str, field_name: str) -> str:
    """Require a string, allowing empty strings where the field permits them."""

    if not isinstance(value, str):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a string; actual {describe_value(value)}"
        )
    return value


def ensure_non_empty_string(value: object, contract_name: str, field_name: str) -> str:
    """Require a non-blank string."""

    result = ensure_string(value, contract_name, field_name)
    if not result.strip():
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a non-blank string; actual {value!r}"
        )
    return result


def ensure_optional_non_empty_string(
    value: object, contract_name: str, field_name: str
) -> str | None:
    """Require either None or a non-blank string."""

    if value is None:
        return None
    return ensure_non_empty_string(value, contract_name, field_name)


def parse_timezone_datetime(value: object, contract_name: str, field_name: str) -> datetime:
    """Parse an ISO 8601 datetime and require an explicit timezone offset."""

    text = ensure_string(value, contract_name, field_name)
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected an ISO 8601 datetime with timezone; "
            f"actual {value!r}"
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected an ISO 8601 datetime with timezone; "
            f"actual {value!r}"
        )
    return parsed


def ensure_timezone_datetime(value: object, contract_name: str, field_name: str) -> str:
    """Validate and return a timezone-aware ISO 8601 datetime string."""

    text = ensure_string(value, contract_name, field_name)
    parse_timezone_datetime(text, contract_name, field_name)
    return text


def ensure_sha256(value: object, contract_name: str, field_name: str) -> str:
    """Require a lowercase hexadecimal SHA-256 digest."""

    text = ensure_string(value, contract_name, field_name)
    if _SHA256_PATTERN.fullmatch(text) is None:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected 64 lowercase hexadecimal SHA-256 characters; "
            f"actual {value!r}"
        )
    return text


def ensure_governance_revision(
    value: object, contract_name: str, field_name: str
) -> str:
    """Require the legacy marker or a sidecar-content SHA-256 digest."""

    text = ensure_string(value, contract_name, field_name)
    if text == "legacy" or _SHA256_PATTERN.fullmatch(text) is not None:
        return text
    raise InvalidContractFieldError(
        f"{contract_name}.{field_name}: expected 'legacy' or a 64-character lowercase "
        f"SHA-256; actual {value!r}"
    )


def sha256_text(text: str) -> str:
    """Return the SHA-256 digest of UTF-8 encoded text."""

    if not isinstance(text, str):
        raise TypeError(f"sha256_text expected str; actual {describe_value(text)}")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ensure_enum_value(
    value: object, enum_type: type[StrEnum], contract_name: str, field_name: str
) -> str:
    """Require a string belonging to a specific StrEnum."""

    text = ensure_string(value, contract_name, field_name)
    allowed = tuple(member.value for member in enum_type)
    if text not in allowed:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected one of {allowed!r}; actual {value!r}"
        )
    return text


def ensure_string_tuple(
    value: object, contract_name: str, field_name: str
) -> tuple[str, ...]:
    """Require a tuple of unique, non-blank strings for a Python contract."""

    if not isinstance(value, tuple):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected tuple[str, ...]; actual {describe_value(value)}"
        )
    for index, item in enumerate(value):
        ensure_non_empty_string(item, contract_name, f"{field_name}[{index}]")
    if len(set(value)) != len(value):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected unique string members; actual contains duplicates"
        )
    return value


def freeze_json_value(
    value: object, contract_name: str, field_name: str
) -> FrozenJSONValue:
    """Recursively copy JSON data into immutable tuples and mapping proxies."""

    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise InvalidContractFieldError(
                f"{contract_name}.{field_name}: expected a finite JSON number; actual {value!r}"
            )
        return value
    if isinstance(value, (list, tuple)):
        return tuple(
            freeze_json_value(item, contract_name, f"{field_name}[{index}]")
            for index, item in enumerate(value)
        )
    if isinstance(value, Mapping):
        frozen: dict[str, FrozenJSONValue] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise InvalidContractFieldError(
                    f"{contract_name}.{field_name}: expected string JSON object keys; "
                    f"actual key {describe_value(key)}"
                )
            frozen[key] = freeze_json_value(item, contract_name, f"{field_name}.{key}")
        return cast(Mapping[str, FrozenJSONValue], MappingProxyType(frozen))
    raise InvalidContractFieldError(
        f"{contract_name}.{field_name}: expected a JSON value; actual {describe_value(value)}"
    )


def freeze_json_object(
    value: object, contract_name: str, field_name: str
) -> Mapping[str, FrozenJSONValue]:
    """Recursively copy a JSON object into an immutable mapping."""

    if not isinstance(value, Mapping):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a JSON object; actual {describe_value(value)}"
        )
    frozen = freeze_json_value(value, contract_name, field_name)
    if not isinstance(frozen, Mapping):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a frozen JSON object; actual {describe_value(frozen)}"
        )
    return frozen


def thaw_json_value(value: FrozenJSONValue) -> object:
    """Convert immutable JSON data into fresh JSON-compatible containers."""

    if isinstance(value, Mapping):
        return {key: thaw_json_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw_json_value(item) for item in value]
    return value


def thaw_json_object(value: Mapping[str, FrozenJSONValue]) -> dict[str, object]:
    """Convert an immutable JSON object to a fresh ordinary dictionary."""

    return cast(dict[str, object], thaw_json_value(value))


def ensure_json_value(value: object, contract_name: str, field_name: str) -> None:
    """Validate a JSON value without retaining or mutating the input."""

    freeze_json_value(value, contract_name, field_name)


def ensure_json_object_value(
    value: object, contract_name: str, field_name: str
) -> dict[str, object]:
    """Validate a JSON object and return a shallow ordinary copy."""

    frozen = freeze_json_object(value, contract_name, field_name)
    return thaw_json_object(frozen)


def ensure_int(value: object, contract_name: str, field_name: str, minimum: int = 0) -> int:
    """Require an integer without accepting bool as an integer."""

    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected an integer >= {minimum}; "
            f"actual {describe_value(value)}"
        )
    return value


def ensure_bool(value: object, contract_name: str, field_name: str) -> bool:
    """Require an actual bool rather than a truthy substitute."""

    if not isinstance(value, bool):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected bool; actual {describe_value(value)}"
        )
    return value
