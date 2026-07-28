"""EvaluationTrace 合同（evolution/contracts/trace.py）的测试。"""

from __future__ import annotations

import pytest

from conftest import make_evaluation_trace, make_trace_event
from evolution.contracts import EvaluationTrace
from evolution.contracts.trace import _FIELDS as TRACE_FIELDS
from evolution.errors import (
    ContractTypeMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

ID_FIELDS = ["trace_id", "run_id", "example_id"]


def _events(*specs) -> tuple:
    """根据（sequence，event_type）规格构造 TraceEvent tuple。"""

    return tuple(
        make_trace_event(sequence=seq, event_type=etype, payload={})
        for seq, etype in specs
    )


# --------------------------------------------------------------------------- #
# 构造和往返转换。
# --------------------------------------------------------------------------- #

def test_valid_completed_trace_constructs():
    trace = make_evaluation_trace()
    assert trace.status == "completed"
    assert trace.error is None
    assert trace.final_output


def test_round_trip_completed():
    original = make_evaluation_trace()
    loaded = EvaluationTrace.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


def test_round_trip_failed():
    original = make_evaluation_trace(status="failed", error={"reason": "timeout"})
    loaded = EvaluationTrace.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


def test_round_trip_cancelled():
    original = make_evaluation_trace(status="cancelled", error={"note": "aborted"})
    loaded = EvaluationTrace.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


# --------------------------------------------------------------------------- #
# status。
# --------------------------------------------------------------------------- #

def test_status_completed_allowed():
    make_evaluation_trace(status="completed")


def test_status_failed_allowed():
    make_evaluation_trace(status="failed", error={"reason": "timeout"})


def test_status_failed_allows_empty_final_output():
    trace = make_evaluation_trace(
        status="failed", error={"reason": "timeout"}, final_output=""
    )
    assert trace.final_output == ""


def test_status_cancelled_allowed():
    make_evaluation_trace(status="cancelled")


def test_status_cancelled_allows_non_empty_error():
    make_evaluation_trace(status="cancelled", error={"reason": "aborted"})


def test_status_cancelled_allows_empty_final_output():
    make_evaluation_trace(status="cancelled", final_output="")


@pytest.mark.parametrize("status", ["created", "running", "bogus", ""])
def test_status_invalid_rejected(status):
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(status=status)


# --------------------------------------------------------------------------- #
# completed 规则。
# --------------------------------------------------------------------------- #

def test_completed_rejects_empty_final_output():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(final_output="")


def test_completed_rejects_whitespace_final_output():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(final_output="   ")


def test_completed_rejects_non_none_error():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(error={"reason": "x"})


# --------------------------------------------------------------------------- #
# failed 规则。
# --------------------------------------------------------------------------- #

def test_failed_rejects_none_error():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(status="failed", error=None)


def test_failed_rejects_empty_error_object():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(status="failed", error={})


@pytest.mark.parametrize("bad", ["a string", [1, 2], 123])
def test_failed_rejects_non_object_error(bad):
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(status="failed", error=bad)


def test_cancelled_rejects_empty_error_object():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(status="cancelled", error={})


# --------------------------------------------------------------------------- #
# events。
# --------------------------------------------------------------------------- #

def test_events_must_be_tuple():
    events = _default_event_objects_as_list()
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


def _default_event_objects_as_list():
    return list(
        _events(
            (0, "run_start"),
            (1, "assistant_output"),
            (2, "run_end"),
        )
    )


def test_events_cannot_be_empty():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=())


def test_first_event_must_be_run_start():
    events = _events((0, "model_call"), (1, "run_end"))
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


def test_last_event_must_be_run_end():
    events = _events((0, "run_start"), (1, "model_call"))
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


def test_events_accept_sequences_starting_from_non_zero():
    events = _events((5, "run_start"), (6, "model_call"), (7, "run_end"))
    trace = make_evaluation_trace(events=events)
    assert [e.sequence for e in trace.events] == [5, 6, 7]


def test_events_reject_duplicate_sequence():
    events = _events((0, "run_start"), (1, "model_call"), (1, "run_end"))
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


def test_events_reject_decreasing_sequence():
    events = _events((0, "run_start"), (5, "model_call"), (2, "run_end"))
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


def test_events_reject_non_trace_event_member():
    events = (
        make_trace_event(sequence=0, event_type="run_start", payload={}),
        "not-an-event",
        make_trace_event(sequence=2, event_type="run_end", payload={}),
    )
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(events=events)


# --------------------------------------------------------------------------- #
# token_usage。
# --------------------------------------------------------------------------- #

def test_token_usage_accepts_non_negative_ints():
    trace = make_evaluation_trace(token_usage={"a": 0, "b": 5})
    assert trace.token_usage["a"] == 0
    assert trace.token_usage["b"] == 5


def test_token_usage_rejects_negative():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(token_usage={"input_tokens": -1})


def test_token_usage_rejects_bool_value():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(token_usage={"input_tokens": True})


def test_token_usage_rejects_whitespace_key():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(token_usage={"   ": 1})


def test_token_usage_rejects_non_string_key():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(token_usage={1: 2})


def test_token_usage_input_mutation_does_not_affect_trace():
    tu = {"input_tokens": 18, "output_tokens": 12}
    trace = make_evaluation_trace(token_usage=tu)
    tu["input_tokens"] = 999
    tu["new_key"] = 5
    assert trace.token_usage["input_tokens"] == 18
    assert "new_key" not in trace.token_usage


def test_token_usage_not_modifiable():
    trace = make_evaluation_trace()
    with pytest.raises(TypeError):
        trace.token_usage["new_key"] = 1


def test_to_dict_token_usage_mutation_does_not_affect_trace():
    trace = make_evaluation_trace()
    data = trace.to_dict()
    data["token_usage"]["input_tokens"] = 999
    data["token_usage"]["new_key"] = 5
    assert trace.token_usage["input_tokens"] == 18
    assert "new_key" not in trace.token_usage


# --------------------------------------------------------------------------- #
# error 深层冻结。
# --------------------------------------------------------------------------- #

def test_error_input_mutation_does_not_affect_trace():
    error = {"reason": "timeout", "details": {"step": "tool"}}
    trace = make_evaluation_trace(status="failed", error=error)
    error["reason"] = "changed"
    error["details"]["step"] = "mutated"
    error["new"] = 1
    assert trace.error["reason"] == "timeout"
    assert trace.error["details"]["step"] == "tool"
    assert "new" not in trace.error


def test_error_not_modifiable():
    trace = make_evaluation_trace(
        status="failed", error={"reason": "timeout", "details": {"step": "tool"}}
    )
    with pytest.raises(TypeError):
        trace.error["x"] = 1
    with pytest.raises(TypeError):
        trace.error["details"]["x"] = 1


def test_to_dict_error_mutation_does_not_affect_trace():
    trace = make_evaluation_trace(
        status="failed", error={"reason": "timeout", "details": {"step": "tool"}}
    )
    data = trace.to_dict()
    data["error"]["reason"] = "changed"
    data["error"]["details"]["step"] = "mutated"
    assert trace.error["reason"] == "timeout"
    assert trace.error["details"]["step"] == "tool"


# --------------------------------------------------------------------------- #
# target 字段。
# --------------------------------------------------------------------------- #

def test_target_is_evolution_target_ref():
    from evolution.contracts import EvolutionTargetRef

    trace = make_evaluation_trace()
    assert isinstance(trace.target, EvolutionTargetRef)
    assert trace.target.target_type == "skill"
    assert trace.target.target_id == "local:file-maintenance"


def test_target_must_be_evolution_target_ref():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(target={"target_type": "skill", "target_id": "x"})


def test_target_validation_propagates_via_from_dict():
    # 解码时嵌套 target 必须被校验：破坏 target 的 content_sha256 后应被拒绝。
    data = make_evaluation_trace().to_dict()
    data["target"]["content_sha256"] = "bad"
    with pytest.raises(InvalidContractFieldError):
        EvaluationTrace.from_dict(data)


def test_target_round_trips_through_to_dict():
    trace = make_evaluation_trace()
    data = trace.to_dict()
    assert isinstance(data["target"], dict)
    assert data["target"]["target_type"] == "skill"
    loaded = EvaluationTrace.from_dict(data)
    assert loaded.target.to_dict() == trace.target.to_dict()


# --------------------------------------------------------------------------- #
# 其他字段。
# --------------------------------------------------------------------------- #

def test_duration_ms_rejects_negative():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(duration_ms=-1)


def test_duration_ms_rejects_bool():
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(duration_ms=True)


@pytest.mark.parametrize("bad", [0, 1, "true", None])
def test_redaction_applied_rejects_non_bool(bad):
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(redaction_applied=bad)


@pytest.mark.parametrize("field", ID_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_id_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_evaluation_trace(**{field: blank})


# --------------------------------------------------------------------------- #
# 严格字段（from_dict）。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(TRACE_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_evaluation_trace().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        EvaluationTrace.from_dict(data)


def test_unknown_field_rejected():
    data = make_evaluation_trace().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        EvaluationTrace.from_dict(data)


def test_wrong_contract_type_rejected():
    data = make_evaluation_trace().to_dict()
    data["contract_type"] = "bogus"
    with pytest.raises(ContractTypeMismatchError):
        EvaluationTrace.from_dict(data)


def test_wrong_schema_version_rejected():
    data = make_evaluation_trace().to_dict()
    data["schema_version"] = "1.0"  # 旧 schema 1.0 必须被 2.0 reader 拒绝。
    with pytest.raises(UnsupportedSchemaVersionError):
        EvaluationTrace.from_dict(data)
