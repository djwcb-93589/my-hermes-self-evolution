"""Tests for the shared enums, validators, and JSON freezing in contracts/common.py."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

import pytest

from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    ensure_bool,
    ensure_governance_revision,
    ensure_int,
    ensure_json_value,
    ensure_schema_version,
    ensure_sha256,
    ensure_string_tuple,
    ensure_timezone_datetime,
    freeze_json_object,
    freeze_json_value,
    parse_timezone_datetime,
    sha256_text,
    thaw_json_value,
)
from evolution.errors import (
    InvalidContractFieldError,
    UnsupportedSchemaVersionError,
)

# A known-valid lowercase SHA-256 used purely as a stand-in hash value.
VALID_HASH = sha256_text("common-test-salt")


# --------------------------------------------------------------------------- #
# Schema version.
# --------------------------------------------------------------------------- #

def test_schema_version_constant_is_1_0():
    assert CONTRACT_SCHEMA_VERSION == "1.0"


def test_schema_version_accepts_1_0():
    assert ensure_schema_version("1.0", "contract", "schema_version") == "1.0"


@pytest.mark.parametrize("version", ["1.1", "1.9", "2.0", "0.9"])
def test_schema_version_rejects_unknown_string_versions(version):
    with pytest.raises(UnsupportedSchemaVersionError):
        ensure_schema_version(version, "contract", "schema_version")


@pytest.mark.parametrize("value", [1.0, 1, None, True, ["1.0"]])
def test_schema_version_rejects_non_string(value):
    with pytest.raises(InvalidContractFieldError):
        ensure_schema_version(value, "contract", "schema_version")


# --------------------------------------------------------------------------- #
# SHA-256.
# --------------------------------------------------------------------------- #

def test_sha256_accepts_valid_lowercase_hex():
    assert ensure_sha256(VALID_HASH, "contract", "field") == VALID_HASH


@pytest.mark.parametrize(
    "bad,reason",
    [
        (VALID_HASH.upper(), "uppercase hex"),
        (VALID_HASH[:-1], "too short"),
        (VALID_HASH[:-1] + "g", "non-hex character"),
        ("", "empty string"),
        ("not-a-hash", "plainly invalid"),
    ],
)
def test_sha256_rejects_invalid_strings(bad, reason):
    with pytest.raises(InvalidContractFieldError):
        ensure_sha256(bad, "contract", "field")


@pytest.mark.parametrize("value", [None, 123, 1.0, True])
def test_sha256_rejects_non_string(value):
    with pytest.raises(InvalidContractFieldError):
        ensure_sha256(value, "contract", "field")


# --------------------------------------------------------------------------- #
# Governance revision.
# --------------------------------------------------------------------------- #

def test_governance_revision_accepts_legacy():
    assert ensure_governance_revision("legacy", "contract", "field") == "legacy"


def test_governance_revision_accepts_sha256():
    assert ensure_governance_revision(VALID_HASH, "contract", "field") == VALID_HASH


@pytest.mark.parametrize("bad", ["LEGACY", "other", "", "legacy ", " legacy", "legacy-"])
def test_governance_revision_rejects_other_strings(bad):
    with pytest.raises(InvalidContractFieldError):
        ensure_governance_revision(bad, "contract", "field")


def test_governance_revision_rejects_non_string():
    with pytest.raises(InvalidContractFieldError):
        ensure_governance_revision(None, "contract", "field")


# --------------------------------------------------------------------------- #
# bool / int.
# --------------------------------------------------------------------------- #

def test_ensure_int_accepts_non_negative():
    assert ensure_int(0, "contract", "field") == 0
    assert ensure_int(5, "contract", "field") == 5


def test_ensure_int_rejects_bool():
    with pytest.raises(InvalidContractFieldError):
        ensure_int(True, "contract", "field")
    with pytest.raises(InvalidContractFieldError):
        ensure_int(False, "contract", "field")


def test_ensure_int_rejects_negative_with_default_minimum():
    with pytest.raises(InvalidContractFieldError):
        ensure_int(-1, "contract", "field")


def test_ensure_bool_accepts_real_bool():
    assert ensure_bool(True, "contract", "field") is True
    assert ensure_bool(False, "contract", "field") is False


@pytest.mark.parametrize("bad", [0, 1, "true", "false", None, 1.0])
def test_ensure_bool_rejects_non_bool(bad):
    with pytest.raises(InvalidContractFieldError):
        ensure_bool(bad, "contract", "field")


# --------------------------------------------------------------------------- #
# Timezone-aware datetime.
# --------------------------------------------------------------------------- #

def test_timezone_datetime_accepts_explicit_offset():
    text = "2026-01-15T10:00:00+08:00"
    assert ensure_timezone_datetime(text, "contract", "field") == text
    parsed = parse_timezone_datetime(text, "contract", "field")
    assert parsed.utcoffset() is not None


def test_timezone_datetime_accepts_z_designator():
    # datetime.fromisoformat accepts the 'Z' UTC designator on Python 3.11+;
    # the project requires Python 3.13 or newer, so this is accepted.
    text = "2026-01-15T10:00:00Z"
    assert ensure_timezone_datetime(text, "contract", "field") == text
    assert parse_timezone_datetime(text, "contract", "field").utcoffset() is not None


@pytest.mark.parametrize(
    "bad",
    [
        "2026-01-15T10:00:00",  # missing timezone
        "2026-01-15",  # date only, no timezone
        "2026-13-40T99:99:99+08:00",  # invalid date/time fields
        "not-a-date",
    ],
)
def test_timezone_datetime_rejects_invalid(bad):
    with pytest.raises(InvalidContractFieldError):
        ensure_timezone_datetime(bad, "contract", "field")


@pytest.mark.parametrize("bad", [None, 123, 1.0])
def test_timezone_datetime_rejects_non_string(bad):
    with pytest.raises(InvalidContractFieldError):
        ensure_timezone_datetime(bad, "contract", "field")


# --------------------------------------------------------------------------- #
# String tuple.
# --------------------------------------------------------------------------- #

def test_string_tuple_accepts_unique_non_empty_strings():
    assert ensure_string_tuple(("a", "b"), "contract", "field") == ("a", "b")


def test_string_tuple_rejects_list_in_place_of_tuple():
    with pytest.raises(InvalidContractFieldError):
        ensure_string_tuple(["a", "b"], "contract", "field")


def test_string_tuple_rejects_duplicates():
    with pytest.raises(InvalidContractFieldError):
        ensure_string_tuple(("a", "a"), "contract", "field")


def test_string_tuple_rejects_whitespace_member():
    with pytest.raises(InvalidContractFieldError):
        ensure_string_tuple(("a", "   "), "contract", "field")


def test_string_tuple_rejects_non_string_member():
    with pytest.raises(InvalidContractFieldError):
        ensure_string_tuple(("a", 1), "contract", "field")


# --------------------------------------------------------------------------- #
# JSON freeze / thaw.
# --------------------------------------------------------------------------- #

def test_freeze_scalar_passes_through():
    assert freeze_json_value("s", "c", "f") == "s"
    assert freeze_json_value(1, "c", "f") == 1
    assert freeze_json_value(True, "c", "f") is True
    assert freeze_json_value(None, "c", "f") is None


def test_freeze_dict_becomes_read_only_mapping():
    frozen = freeze_json_value({"a": 1}, "c", "f")
    assert isinstance(frozen, Mapping)
    with pytest.raises(TypeError):
        frozen["x"] = 1


def test_freeze_list_becomes_tuple():
    frozen = freeze_json_value([1, 2, 3], "c", "f")
    assert isinstance(frozen, tuple)
    assert frozen == (1, 2, 3)


def test_freeze_nested_containers_all_immutable():
    frozen = freeze_json_value({"a": {"b": [1, 2]}}, "c", "f")
    assert isinstance(frozen, Mapping)
    assert isinstance(frozen["a"], Mapping)
    assert isinstance(frozen["a"]["b"], tuple)
    with pytest.raises(TypeError):
        frozen["a"]["x"] = 1
    with pytest.raises(TypeError):
        frozen["a"]["b"] += (3,)


def test_freeze_input_mutation_does_not_affect_frozen_result():
    original = {"a": [1, 2]}
    frozen = freeze_json_value(original, "c", "f")
    original["a"].append(3)
    original["b"] = 9
    assert frozen["a"] == (1, 2)
    assert "b" not in frozen


def test_thaw_returns_mutable_containers():
    frozen = freeze_json_value({"a": [1, {"b": 2}]}, "c", "f")
    thawed = thaw_json_value(frozen)
    assert thawed == {"a": [1, {"b": 2}]}
    assert isinstance(thawed, dict)
    assert isinstance(thawed["a"], list)
    assert isinstance(thawed["a"][1], dict)


def test_thaw_mutation_does_not_affect_frozen_data():
    frozen = freeze_json_value({"a": [1, 2]}, "c", "f")
    thawed = thaw_json_value(frozen)
    thawed["a"].append(3)
    thawed["x"] = 9
    assert frozen["a"] == (1, 2)
    assert "x" not in frozen


@pytest.mark.parametrize(
    "bad",
    [
        b"bytes",
        Path("x"),
        object(),
        Exception("boom"),
        {1: 2},  # non-string object key
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_freeze_rejects_non_json_values(bad):
    with pytest.raises(InvalidContractFieldError):
        freeze_json_value(bad, "c", "f")


def test_freeze_json_object_requires_mapping_root():
    with pytest.raises(InvalidContractFieldError):
        freeze_json_object([1, 2], "c", "f")


def test_freeze_json_object_returns_read_only_mapping():
    frozen = freeze_json_object({"a": {"b": [1]}}, "c", "f")
    assert isinstance(frozen, Mapping)
    with pytest.raises(TypeError):
        frozen["a"]["x"] = 1


def test_ensure_json_value_validates_without_retaining():
    # A valid nested structure passes; the helper validates and returns None.
    assert ensure_json_value({"a": [1, {"b": 2}]}, "c", "f") is None
    with pytest.raises(InvalidContractFieldError):
        ensure_json_value({"a": b"bytes"}, "c", "f")
