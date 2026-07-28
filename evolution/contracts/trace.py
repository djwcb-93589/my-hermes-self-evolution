"""Agent execution trace contracts used by offline evaluation."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from evolution.contracts.common import (
    ContractType,
    FrozenJSONValue,
    RunStatus,
    TraceEventType,
    ensure_bool,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_int,
    ensure_non_empty_string,
    ensure_sha256,
    ensure_string,
    ensure_timezone_datetime,
    freeze_json_object,
    reject_unknown_fields,
    require_fields,
    thaw_json_object,
    ensure_json_object,
)
from evolution.errors import InvalidContractFieldError

_EVENT_NAME = "trace_event"
_EVENT_FIELDS = ("sequence", "event_type", "timestamp", "payload")
_CONTRACT_NAME = "evaluation_trace"
_FIELDS = (
    "contract_type",
    "schema_version",
    "trace_id",
    "run_id",
    "example_id",
    "skill_id",
    "skill_name",
    "skill_revision",
    "skill_body_sha256",
    "status",
    "final_output",
    "events",
    "duration_ms",
    "error",
    "token_usage",
    "redaction_applied",
)


@dataclass(frozen=True, slots=True)
class TraceEvent:
    """A single ordered, deeply immutable, JSON-safe trace event."""

    sequence: int
    event_type: str
    timestamp: str
    payload: Mapping[str, FrozenJSONValue]

    def __post_init__(self) -> None:
        self._validate()
        object.__setattr__(
            self,
            "payload",
            freeze_json_object(self.payload, _EVENT_NAME, "payload"),
        )

    def _validate(self) -> None:
        ensure_int(self.sequence, _EVENT_NAME, "sequence")
        ensure_enum_value(self.event_type, TraceEventType, _EVENT_NAME, "event_type")
        ensure_timezone_datetime(self.timestamp, _EVENT_NAME, "timestamp")
        freeze_json_object(self.payload, _EVENT_NAME, "payload")

    def to_dict(self) -> dict[str, object]:
        """Convert this event to fresh JSON-compatible basic values."""

        self._validate()
        return {
            "sequence": self.sequence,
            "event_type": self.event_type,
            "timestamp": self.timestamp,
            "payload": thaw_json_object(self.payload),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "TraceEvent":
        """Strictly restore an event from a decoded JSON object."""

        object_data = ensure_json_object(data, _EVENT_NAME)
        require_fields(object_data, _EVENT_NAME, _EVENT_FIELDS)
        reject_unknown_fields(object_data, _EVENT_NAME, _EVENT_FIELDS)
        return cls(
            sequence=ensure_int(object_data["sequence"], _EVENT_NAME, "sequence"),
            event_type=ensure_enum_value(
                object_data["event_type"], TraceEventType, _EVENT_NAME, "event_type"
            ),
            timestamp=ensure_timezone_datetime(object_data["timestamp"], _EVENT_NAME, "timestamp"),
            payload=freeze_json_object(object_data["payload"], _EVENT_NAME, "payload"),
        )


@dataclass(frozen=True, slots=True)
class EvaluationTrace:
    """A finished evaluation result and its ordered event stream."""

    contract_type: str
    schema_version: str

    trace_id: str
    run_id: str
    example_id: str

    skill_id: str
    skill_name: str
    skill_revision: str
    skill_body_sha256: str

    status: str
    final_output: str
    events: tuple[TraceEvent, ...]

    duration_ms: int
    error: Mapping[str, FrozenJSONValue] | None
    token_usage: Mapping[str, int]
    redaction_applied: bool

    def __post_init__(self) -> None:
        self._validate()
        if self.error is not None:
            object.__setattr__(
                self,
                "error",
                freeze_json_object(self.error, _CONTRACT_NAME, "error"),
            )
        object.__setattr__(
            self,
            "token_usage",
            MappingProxyType(dict(self.token_usage)),
        )

    def _validate(self) -> None:
        ensure_contract_header_values(
            _CONTRACT_NAME,
            self.contract_type,
            self.schema_version,
            ContractType.EVALUATION_TRACE,
        )
        ensure_non_empty_string(self.trace_id, _CONTRACT_NAME, "trace_id")
        ensure_non_empty_string(self.run_id, _CONTRACT_NAME, "run_id")
        ensure_non_empty_string(self.example_id, _CONTRACT_NAME, "example_id")
        ensure_non_empty_string(self.skill_id, _CONTRACT_NAME, "skill_id")
        ensure_non_empty_string(self.skill_name, _CONTRACT_NAME, "skill_name")
        ensure_sha256(self.skill_revision, _CONTRACT_NAME, "skill_revision")
        ensure_sha256(self.skill_body_sha256, _CONTRACT_NAME, "skill_body_sha256")
        status = ensure_enum_value(self.status, RunStatus, _CONTRACT_NAME, "status")
        if status not in {
            RunStatus.COMPLETED.value,
            RunStatus.FAILED.value,
            RunStatus.CANCELLED.value,
        }:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.status: expected one of ('completed', 'failed', 'cancelled'); "
                f"actual {status!r}"
            )
        final_output = ensure_string(self.final_output, _CONTRACT_NAME, "final_output")
        if status == RunStatus.COMPLETED.value and not final_output.strip():
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.final_output: expected a non-blank string when status is "
                f"'completed'; actual {self.final_output!r}"
            )
        if not isinstance(self.events, tuple):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.events: expected tuple[TraceEvent, ...]; "
                f"actual {type(self.events).__name__} {self.events!r}"
            )
        if not self.events:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.events: expected a non-empty tuple; actual empty tuple"
            )
        previous_sequence: int | None = None
        for index, event in enumerate(self.events):
            if not isinstance(event, TraceEvent):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.events[{index}]: expected TraceEvent; "
                    f"actual {type(event).__name__} {event!r}"
                )
            if previous_sequence is not None and event.sequence <= previous_sequence:
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.events[{index}].sequence: expected strict increase after "
                    f"{previous_sequence}; actual {event.sequence}"
                )
            previous_sequence = event.sequence
        if self.events[0].event_type != TraceEventType.RUN_START.value:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.events[0].event_type: expected 'run_start'; "
                f"actual {self.events[0].event_type!r}"
            )
        if self.events[-1].event_type != TraceEventType.RUN_END.value:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.events[-1].event_type: expected 'run_end'; "
                f"actual {self.events[-1].event_type!r}"
            )
        ensure_int(self.duration_ms, _CONTRACT_NAME, "duration_ms")
        if self.error is not None:
            if not isinstance(self.error, Mapping):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.error: expected None or a JSON object; "
                    f"actual {type(self.error).__name__} {self.error!r}"
                )
            freeze_json_object(self.error, _CONTRACT_NAME, "error")
            if not self.error:
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.error: expected a non-empty JSON object when provided; "
                    f"actual empty object"
                )
        if status == RunStatus.COMPLETED.value and self.error is not None:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.error: expected None when status is 'completed'; "
                f"actual non-empty JSON object"
            )
        if status == RunStatus.FAILED.value and self.error is None:
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.error: expected a non-empty JSON object when status is 'failed'; "
                f"actual None"
            )
        if not isinstance(self.token_usage, Mapping):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.token_usage: expected a JSON object; actual "
                f"{type(self.token_usage).__name__} {self.token_usage!r}"
            )
        for key, value in self.token_usage.items():
            ensure_non_empty_string(key, _CONTRACT_NAME, "token_usage key")
            ensure_int(value, _CONTRACT_NAME, f"token_usage.{key}")
        ensure_bool(self.redaction_applied, _CONTRACT_NAME, "redaction_applied")

    def to_dict(self) -> dict[str, object]:
        """Convert this trace to fresh ordinary JSON-compatible containers."""

        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "trace_id": self.trace_id,
            "run_id": self.run_id,
            "example_id": self.example_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill_name,
            "skill_revision": self.skill_revision,
            "skill_body_sha256": self.skill_body_sha256,
            "status": self.status,
            "final_output": self.final_output,
            "events": [event.to_dict() for event in self.events],
            "duration_ms": self.duration_ms,
            "error": None if self.error is None else thaw_json_object(self.error),
            "token_usage": dict(self.token_usage),
            "redaction_applied": self.redaction_applied,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvaluationTrace":
        """Strictly restore a trace and every nested event."""

        object_data = ensure_json_object(data, _CONTRACT_NAME)
        require_fields(object_data, _CONTRACT_NAME, _FIELDS)
        reject_unknown_fields(object_data, _CONTRACT_NAME, _FIELDS)
        ensure_contract_header_values(
            _CONTRACT_NAME,
            object_data["contract_type"],
            object_data["schema_version"],
            ContractType.EVALUATION_TRACE,
        )
        raw_events = object_data["events"]
        if not isinstance(raw_events, list):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.events: expected a JSON array; actual "
                f"{type(raw_events).__name__} {raw_events!r}"
            )
        events: list[TraceEvent] = []
        for index, raw_event in enumerate(raw_events):
            if not isinstance(raw_event, dict):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.events[{index}]: expected a JSON object; actual "
                    f"{type(raw_event).__name__} {raw_event!r}"
                )
            try:
                events.append(TraceEvent.from_dict(raw_event))
            except InvalidContractFieldError as exc:
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.events[{index}]: {exc}"
                ) from exc
        raw_error = object_data["error"]
        error: Mapping[str, FrozenJSONValue] | None
        if raw_error is None:
            error = None
        else:
            error = freeze_json_object(raw_error, _CONTRACT_NAME, "error")
        raw_token_usage = object_data["token_usage"]
        if not isinstance(raw_token_usage, dict):
            raise InvalidContractFieldError(
                f"{_CONTRACT_NAME}.token_usage: expected a JSON object; actual "
                f"{type(raw_token_usage).__name__} {raw_token_usage!r}"
            )
        token_usage: dict[str, int] = {}
        for key, value in raw_token_usage.items():
            if not isinstance(key, str):
                raise InvalidContractFieldError(
                    f"{_CONTRACT_NAME}.token_usage: expected string keys; actual {key!r}"
                )
            ensure_non_empty_string(key, _CONTRACT_NAME, "token_usage key")
            ensure_int(value, _CONTRACT_NAME, f"token_usage.{key}")
            token_usage[key] = value
        return cls(
            contract_type=ensure_string(object_data["contract_type"], _CONTRACT_NAME, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], _CONTRACT_NAME, "schema_version"),
            trace_id=ensure_non_empty_string(object_data["trace_id"], _CONTRACT_NAME, "trace_id"),
            run_id=ensure_non_empty_string(object_data["run_id"], _CONTRACT_NAME, "run_id"),
            example_id=ensure_non_empty_string(object_data["example_id"], _CONTRACT_NAME, "example_id"),
            skill_id=ensure_non_empty_string(object_data["skill_id"], _CONTRACT_NAME, "skill_id"),
            skill_name=ensure_non_empty_string(object_data["skill_name"], _CONTRACT_NAME, "skill_name"),
            skill_revision=ensure_sha256(
                object_data["skill_revision"], _CONTRACT_NAME, "skill_revision"
            ),
            skill_body_sha256=ensure_sha256(
                object_data["skill_body_sha256"], _CONTRACT_NAME, "skill_body_sha256"
            ),
            status=ensure_enum_value(object_data["status"], RunStatus, _CONTRACT_NAME, "status"),
            final_output=ensure_string(object_data["final_output"], _CONTRACT_NAME, "final_output"),
            events=tuple(events),
            duration_ms=ensure_int(object_data["duration_ms"], _CONTRACT_NAME, "duration_ms"),
            error=error,
            token_usage=token_usage,
            redaction_applied=ensure_bool(
                object_data["redaction_applied"], _CONTRACT_NAME, "redaction_applied"
            ),
        )
