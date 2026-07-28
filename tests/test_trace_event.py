"""TraceEvent 合同（evolution/contracts/trace.py）的测试。"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import make_trace_event
from evolution.contracts import TraceEvent, TraceEventType
from evolution.errors import InvalidContractFieldError

ALL_EVENT_TYPES = [member.value for member in TraceEventType]


# --------------------------------------------------------------------------- #
# 构造和往返转换。
# --------------------------------------------------------------------------- #

def test_valid_event_constructs():
    event = make_trace_event()
    assert event.sequence == 0
    assert event.event_type == "run_start"
    assert event.payload == {"run_id": "run-file-maintenance-001"}


def test_round_trip_to_dict_from_dict():
    original = make_trace_event(
        sequence=3,
        event_type="tool_call",
        payload={"name": "edit", "args": {"path": "a/b"}},
    )
    loaded = TraceEvent.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


# --------------------------------------------------------------------------- #
# sequence。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("value", [0, 1, 5, 42])
def test_sequence_accepts_non_negative_int(value):
    assert make_trace_event(sequence=value).sequence == value


def test_sequence_rejects_bool():
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(sequence=True)
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(sequence=False)


def test_sequence_rejects_negative():
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(sequence=-1)


# --------------------------------------------------------------------------- #
# event_type。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("value", ALL_EVENT_TYPES)
def test_event_type_accepts_all_enum_values(value):
    assert make_trace_event(event_type=value).event_type == value


@pytest.mark.parametrize("bad", ["bogus", "", 123, None])
def test_event_type_rejects_invalid(bad):
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(event_type=bad)


# --------------------------------------------------------------------------- #
# timestamp。
# --------------------------------------------------------------------------- #

def test_timestamp_accepts_timezone_aware():
    text = "2026-01-15T10:00:01+08:00"
    assert make_trace_event(timestamp=text).timestamp == text


@pytest.mark.parametrize(
    "bad",
    [
        "2026-01-15T10:00:01",  # 没有时区
        "2026-01-15",  # 只有日期
        "not-a-date",
        123,
        None,
    ],
)
def test_timestamp_rejects_invalid(bad):
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(timestamp=bad)


# --------------------------------------------------------------------------- #
# payload 必须是 JSON 对象。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("bad", [[1, 2], "string", 123, True, None])
def test_payload_must_be_json_object(bad):
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(payload=bad)


@pytest.mark.parametrize(
    "bad_value",
    [b"bytes", Path("x"), Exception("boom"), float("nan"), float("inf"), float("-inf")],
)
def test_payload_rejects_non_json_nested(bad_value):
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(payload={"a": bad_value})


def test_payload_rejects_non_string_key():
    with pytest.raises(InvalidContractFieldError):
        make_trace_event(payload={1: 2})


# --------------------------------------------------------------------------- #
# 深层不可变性。
# --------------------------------------------------------------------------- #

def test_payload_input_mutation_does_not_affect_event():
    original = {"a": {"b": [1, 2]}}
    event = make_trace_event(payload=original)
    original["a"]["b"].append(3)
    original["a"]["c"] = 9
    original["x"] = 1
    assert event.payload["a"]["b"] == (1, 2)
    assert "c" not in event.payload["a"]
    assert "x" not in event.payload


def test_payload_itself_not_modifiable():
    event = make_trace_event(payload={"a": {"b": [1, 2]}})
    with pytest.raises(TypeError):
        event.payload["x"] = 1
    with pytest.raises(TypeError):
        event.payload["a"]["b"] += (3,)


def test_to_dict_mutation_does_not_affect_event():
    event = make_trace_event(payload={"a": {"b": [1, 2]}})
    encoded = event.to_dict()
    encoded["payload"]["a"]["b"].append(3)
    encoded["payload"]["a"]["c"] = 9
    encoded["payload"]["x"] = 1
    assert event.payload["a"]["b"] == (1, 2)
    assert "c" not in event.payload["a"]
    assert "x" not in event.payload
