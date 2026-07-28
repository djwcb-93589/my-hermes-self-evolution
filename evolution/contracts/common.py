"""Shared enums and deliberately small validation helpers for contracts."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
import hashlib
import json
import re
from typing import Iterable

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


_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")


def describe_value(value: object) -> str:
    """Return a compact, useful description for validation messages."""

    return f"{type(value).__name__} {value!r}"


def ensure_json_object(value: object, contract_name: str, field_name: str = "document") -> dict[str, object]:
    """Require a JSON object represented by a string-keyed dictionary."""

    if not isinstance(value, dict):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a JSON object; actual {describe_value(value)}"
        )
    for key in value:
        if not isinstance(key, str):
            raise InvalidContractFieldError(
                f"{contract_name}.{field_name}: expected string object keys; actual key {describe_value(key)}"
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
    """Accept the current major schema and reject malformed or unknown majors."""

    if not isinstance(value, str):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a dotted schema version string; "
            f"actual {describe_value(value)}"
        )
    parts = value.split(".")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise UnsupportedSchemaVersionError(
            f"{contract_name}.{field_name}: expected a dotted schema version compatible with "
            f"{CONTRACT_SCHEMA_VERSION}; actual {value!r}"
        )
    current_major = int(CONTRACT_SCHEMA_VERSION.split(".", maxsplit=1)[0])
    if int(parts[0]) != current_major:
        raise UnsupportedSchemaVersionError(
            f"{contract_name}.{field_name}: expected major version {current_major}; actual {value!r}"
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


def ensure_json_value(value: object, contract_name: str, field_name: str) -> None:
    """Recursively require only JSON values, rejecting arbitrary Python objects."""

    if value is None or isinstance(value, (str, int, float, bool)):
        if isinstance(value, float):
            # JSON permits neither NaN nor infinities in a portable contract.
            try:
                json.dumps(value, allow_nan=False)
            except ValueError as exc:
                raise InvalidContractFieldError(
                    f"{contract_name}.{field_name}: expected a finite JSON number; actual {value!r}"
                ) from exc
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            ensure_json_value(item, contract_name, f"{field_name}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise InvalidContractFieldError(
                    f"{contract_name}.{field_name}: expected string JSON object keys; "
                    f"actual key {describe_value(key)}"
                )
            ensure_json_value(item, contract_name, f"{field_name}.{key}")
        return
    raise InvalidContractFieldError(
        f"{contract_name}.{field_name}: expected a JSON value; actual {describe_value(value)}"
    )


def ensure_json_object_value(
    value: object, contract_name: str, field_name: str
) -> dict[str, object]:
    """Require a dictionary containing only JSON values."""

    result = ensure_json_object(value, contract_name, field_name)
    ensure_json_value(result, contract_name, field_name)
    return result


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
