"""共享枚举、JSON 冻结工具和精简校验辅助函数。"""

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

CONTRACT_SCHEMA_VERSION = "2.0"


class ContractType(StrEnum):
    SKILL_SNAPSHOT = "skill_snapshot"
    EVAL_EXAMPLE = "eval_example"
    EVALUATION_TRACE = "evaluation_trace"
    SKILL_CANDIDATE = "skill_candidate"
    EVOLUTION_RUN_MANIFEST = "evolution_run_manifest"
    EVAL_DATASET = "eval_dataset"
    EVALUATION_SCORE = "evaluation_score"
    CONSTRAINT_REPORT = "constraint_report"
    EVOLUTION_REPORT = "evolution_report"


class EvolutionTargetType(StrEnum):
    SKILL = "skill"
    TOOL_DESCRIPTION = "tool_description"
    SYSTEM_PROMPT_SECTION = "system_prompt_section"
    TOOL_IMPLEMENTATION = "tool_implementation"


class DatasetSource(StrEnum):
    GOLDEN = "golden"
    SYNTHETIC = "synthetic"
    SESSION = "session"


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class DatasetSplit(StrEnum):
    TRAIN = "train"
    VAL = "val"
    HOLDOUT = "holdout"


class VariantKind(StrEnum):
    BASELINE = "baseline"
    CANDIDATE = "candidate"


class EvolutionIterationStatus(StrEnum):
    CONSTRAINT_REJECTED = "constraint_rejected"
    PROMOTED = "promoted"
    NOT_PROMOTED = "not_promoted"


class EvolutionRecommendation(StrEnum):
    BASELINE_INVALID = "baseline_invalid"
    NO_VALID_CANDIDATE = "no_valid_candidate"
    NO_IMPROVEMENT = "no_improvement"
    IMPROVED = "improved"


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
    """为校验错误返回紧凑且有用的值描述。"""

    return f"{type(value).__name__} {value!r}"


def ensure_json_object(
    value: object, contract_name: str, field_name: str = "document"
) -> dict[str, object]:
    """要求解码后的 JSON 对象使用字符串键的字典表示。"""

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
    """拒绝缺少任一必填字段的映射。"""

    for field_name in fields:
        if field_name not in data:
            raise MissingContractFieldError(
                f"{contract_name}.{field_name}: expected a required field; actual field is missing"
            )


def reject_unknown_fields(
    data: dict[str, object], contract_name: str, fields: Iterable[str]
) -> None:
    """拒绝不属于显式合同 schema 的字段。"""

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
    """校验所有顶层合同共有的两个字段。"""

    if not isinstance(contract_type, str) or contract_type != expected_type.value:
        raise ContractTypeMismatchError(
            f"{contract_name}.contract_type: expected {expected_type.value!r}; "
            f"actual {describe_value(contract_type)}"
        )
    ensure_schema_version(schema_version, contract_name, "schema_version")


def ensure_schema_version(value: object, contract_name: str, field_name: str) -> str:
    """要求使用当前 reader 显式支持的唯一 schema 版本。"""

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
    """要求字段为字符串；字段规则允许时可以为空。"""

    if not isinstance(value, str):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a string; actual {describe_value(value)}"
        )
    return value


def ensure_non_empty_string(value: object, contract_name: str, field_name: str) -> str:
    """要求字段为非空白字符串。"""

    result = ensure_string(value, contract_name, field_name)
    if not result.strip():
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a non-blank string; actual {value!r}"
        )
    return result


def ensure_optional_non_empty_string(
    value: object, contract_name: str, field_name: str
) -> str | None:
    """要求字段为 None 或非空白字符串。"""

    if value is None:
        return None
    return ensure_non_empty_string(value, contract_name, field_name)


def parse_timezone_datetime(value: object, contract_name: str, field_name: str) -> datetime:
    """解析 ISO 8601 时间，并要求显式时区偏移。"""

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
    """校验并返回带时区的 ISO 8601 时间字符串。"""

    text = ensure_string(value, contract_name, field_name)
    parse_timezone_datetime(text, contract_name, field_name)
    return text


def ensure_sha256(value: object, contract_name: str, field_name: str) -> str:
    """要求使用小写十六进制 SHA-256 摘要。"""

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
    """要求使用 legacy 标记或 sidecar 内容的 SHA-256 摘要。"""

    text = ensure_string(value, contract_name, field_name)
    if text == "legacy" or _SHA256_PATTERN.fullmatch(text) is not None:
        return text
    raise InvalidContractFieldError(
        f"{contract_name}.{field_name}: expected 'legacy' or a 64-character lowercase "
        f"SHA-256; actual {value!r}"
    )


def sha256_text(text: str) -> str:
    """返回文本 UTF-8 编码后的 SHA-256 摘要。"""

    if not isinstance(text, str):
        raise TypeError(f"sha256_text expected str; actual {describe_value(text)}")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def ensure_enum_value(
    value: object, enum_type: type[StrEnum], contract_name: str, field_name: str
) -> str:
    """要求字符串属于指定的 StrEnum。"""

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
    """要求 Python 合同中的字符串 tuple 成员唯一且非空白。"""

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
    """递归复制 JSON 数据，并转换为不可变 tuple 和映射代理。"""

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
    """递归复制 JSON 对象，并转换为不可变映射。"""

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
    """将不可变 JSON 数据转换为全新的 JSON 兼容容器。"""

    if isinstance(value, Mapping):
        return {key: thaw_json_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [thaw_json_value(item) for item in value]
    return value


def thaw_json_object(value: Mapping[str, FrozenJSONValue]) -> dict[str, object]:
    """将不可变 JSON 对象转换为全新的普通字典。"""

    return cast(dict[str, object], thaw_json_value(value))


def ensure_json_value(value: object, contract_name: str, field_name: str) -> None:
    """校验 JSON 值，但不保留或修改输入对象。"""

    freeze_json_value(value, contract_name, field_name)


def ensure_json_object_value(
    value: object, contract_name: str, field_name: str
) -> dict[str, object]:
    """校验 JSON 对象并返回普通容器副本。"""

    frozen = freeze_json_object(value, contract_name, field_name)
    return thaw_json_object(frozen)


def ensure_int(value: object, contract_name: str, field_name: str, minimum: int = 0) -> int:
    """要求整数，且不能把 bool 当作整数接受。"""

    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected an integer >= {minimum}; "
            f"actual {describe_value(value)}"
        )
    return value


def ensure_bool(value: object, contract_name: str, field_name: str) -> bool:
    """要求真正的 bool，而不是其他真值对象。"""

    if not isinstance(value, bool):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected bool; actual {describe_value(value)}"
        )
    return value


def ensure_score(value: object, contract_name: str, field_name: str) -> float:
    """要求 0.0 到 1.0 之间的有限浮点分数。"""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a finite number in [0.0, 1.0]; "
            f"actual {describe_value(value)}"
        )
    score = float(value)
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a finite number in [0.0, 1.0]; "
            f"actual {value!r}"
        )
    return score


def ensure_finite_float(value: object, contract_name: str, field_name: str) -> float:
    """要求一个不接受布尔值的有限数值。"""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a finite number; "
            f"actual {describe_value(value)}"
        )
    result = float(value)
    if not math.isfinite(result):
        raise InvalidContractFieldError(
            f"{contract_name}.{field_name}: expected a finite number; actual {value!r}"
        )
    return result
