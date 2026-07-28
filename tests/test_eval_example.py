"""Tests for the EvalExample contract (evolution/contracts/dataset.py)."""

from __future__ import annotations

import pytest

from conftest import make_eval_example
from evolution.contracts import DatasetSource, Difficulty, EvalExample
from evolution.contracts.dataset import _FIELDS
from evolution.errors import (
    ContractTypeMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

NON_EMPTY_FIELDS = ["example_id", "task_input", "expected_behavior", "category"]


# --------------------------------------------------------------------------- #
# Construction and round-trip.
# --------------------------------------------------------------------------- #

def test_valid_example_constructs():
    example = make_eval_example()
    assert example.example_id == "file-maintenance-basic-001"
    assert example.required_toolsets == ("file",)
    assert example.tags == ("deterministic", "documentation")


def test_round_trip_to_dict_from_dict():
    original = make_eval_example()
    loaded = EvalExample.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


def test_to_dict_emits_lists_for_tuples():
    data = make_eval_example().to_dict()
    assert data["required_toolsets"] == ["file"]
    assert isinstance(data["required_toolsets"], list)
    assert data["tags"] == ["deterministic", "documentation"]
    assert isinstance(data["tags"], list)


def test_from_dict_restores_lists_as_tuples():
    data = make_eval_example().to_dict()
    loaded = EvalExample.from_dict(data)
    assert loaded.required_toolsets == ("file",)
    assert isinstance(loaded.required_toolsets, tuple)
    assert loaded.tags == ("deterministic", "documentation")
    assert isinstance(loaded.tags, tuple)


# --------------------------------------------------------------------------- #
# Non-empty string fields.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", NON_EMPTY_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_non_empty_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(**{field: blank})


# --------------------------------------------------------------------------- #
# source / difficulty enums.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("value", [member.value for member in DatasetSource])
def test_source_accepts_all_enum_values(value):
    assert make_eval_example(source=value).source == value


@pytest.mark.parametrize("value", [member.value for member in Difficulty])
def test_difficulty_accepts_all_enum_values(value):
    assert make_eval_example(difficulty=value).difficulty == value


@pytest.mark.parametrize("field", ["source", "difficulty"])
@pytest.mark.parametrize("bad", ["bogus", "", 123, None])
def test_enum_field_rejects_invalid(field, bad):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(**{field: bad})


# --------------------------------------------------------------------------- #
# required_toolsets / tags tuple rules.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", ["required_toolsets", "tags"])
def test_tuple_field_rejects_list_at_construction(field):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(**{field: ["a", "b"]})


@pytest.mark.parametrize("field", ["required_toolsets", "tags"])
def test_tuple_field_rejects_duplicates(field):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(**{field: ("a", "a")})


@pytest.mark.parametrize("field", ["required_toolsets", "tags"])
def test_tuple_field_rejects_whitespace_member(field):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(**{field: ("a", "   ")})


def test_from_dict_rejects_required_toolsets_as_tuple():
    data = make_eval_example().to_dict()
    data["required_toolsets"] = ("file",)
    with pytest.raises(InvalidContractFieldError):
        EvalExample.from_dict(data)


def test_from_dict_rejects_tags_as_tuple():
    data = make_eval_example().to_dict()
    data["tags"] = ("deterministic",)
    with pytest.raises(InvalidContractFieldError):
        EvalExample.from_dict(data)


# --------------------------------------------------------------------------- #
# fixture_id.
# --------------------------------------------------------------------------- #

def test_fixture_id_can_be_none():
    assert make_eval_example(fixture_id=None).fixture_id is None


@pytest.mark.parametrize("blank", ["", "   "])
def test_fixture_id_rejects_blank(blank):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(fixture_id=blank)


def test_fixture_id_non_empty_string_accepted():
    assert make_eval_example(fixture_id="fixture-001").fixture_id == "fixture-001"


# --------------------------------------------------------------------------- #
# critical.
# --------------------------------------------------------------------------- #

def test_critical_accepts_bool():
    assert make_eval_example(critical=True).critical is True
    assert make_eval_example(critical=False).critical is False


@pytest.mark.parametrize("bad", [0, 1, "true", None, 1.0])
def test_critical_rejects_non_bool(bad):
    with pytest.raises(InvalidContractFieldError):
        make_eval_example(critical=bad)


# --------------------------------------------------------------------------- #
# Strict fields (from_dict).
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_eval_example().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        EvalExample.from_dict(data)


def test_unknown_field_rejected():
    data = make_eval_example().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        EvalExample.from_dict(data)


def test_wrong_contract_type_rejected():
    data = make_eval_example().to_dict()
    data["contract_type"] = "bogus"
    with pytest.raises(ContractTypeMismatchError):
        EvalExample.from_dict(data)


def test_wrong_schema_version_rejected():
    data = make_eval_example().to_dict()
    data["schema_version"] = "1.1"
    with pytest.raises(UnsupportedSchemaVersionError):
        EvalExample.from_dict(data)
