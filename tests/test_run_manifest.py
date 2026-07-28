"""Tests for the EvolutionRunManifest contract (evolution/contracts/run.py)."""

from __future__ import annotations

import pytest

from conftest import (
    MANIFEST_COMPLETED_AT,
    MANIFEST_CREATED_AT,
    OTHER_SHA256,
    make_run_manifest,
)
from evolution.contracts import EvolutionRunManifest
from evolution.contracts.run import _FIELDS as MANIFEST_FIELDS
from evolution.errors import (
    ContractTypeMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

NON_EMPTY_FIELDS = ["skill_id", "skill_name", "dataset_id", "dataset_version"]
OPTIONAL_STRING_FIELDS = ["optimizer_name", "optimizer_model", "judge_model"]


# --------------------------------------------------------------------------- #
# Construction and round-trip.
# --------------------------------------------------------------------------- #

def test_valid_completed_manifest_constructs():
    manifest = make_run_manifest()
    assert manifest.status == "completed"
    assert manifest.completed_at is not None


def test_round_trip_to_dict_from_dict():
    original = make_run_manifest()
    loaded = EvolutionRunManifest.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


@pytest.mark.parametrize("status", ["created", "running"])
def test_non_terminal_status_constructs_without_completed_at(status):
    manifest = make_run_manifest(status=status, completed_at=None)
    assert manifest.completed_at is None


@pytest.mark.parametrize("status", ["completed", "failed", "cancelled"])
def test_terminal_status_constructs_with_completed_at(status):
    manifest = make_run_manifest(status=status, completed_at=MANIFEST_COMPLETED_AT)
    assert manifest.status == status


# --------------------------------------------------------------------------- #
# Lifecycle rules.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("status", ["completed", "failed", "cancelled"])
def test_terminal_status_without_completed_at_rejected(status):
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(status=status, completed_at=None)


@pytest.mark.parametrize("status", ["created", "running"])
def test_non_terminal_status_with_completed_at_rejected(status):
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(status=status, completed_at=MANIFEST_COMPLETED_AT)


def test_completed_at_earlier_than_created_at_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(
            status="completed",
            created_at="2026-01-15T10:00:00+08:00",
            completed_at="2026-01-15T09:59:00+08:00",
        )


def test_completed_at_equal_to_created_at_allowed():
    same = "2026-01-15T10:00:00+08:00"
    manifest = make_run_manifest(status="completed", created_at=same, completed_at=same)
    assert manifest.created_at == manifest.completed_at


def test_completed_at_correctly_ordered_across_timezones():
    # 2026-01-15T10:00:00+08:00 == 02:00Z; 03:00Z is one hour later.
    manifest = make_run_manifest(
        status="completed",
        created_at="2026-01-15T10:00:00+08:00",
        completed_at="2026-01-15T03:00:00+00:00",
    )
    assert manifest.completed_at is not None


def test_completed_at_earlier_across_timezones_rejected():
    # 2026-01-15T10:00:00+08:00 == 02:00Z; 01:00Z is one hour earlier.
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(
            status="completed",
            created_at="2026-01-15T10:00:00+08:00",
            completed_at="2026-01-15T01:00:00+00:00",
        )


def test_created_at_without_timezone_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(status="created", completed_at=None, created_at="2026-01-15T10:00:00")


def test_completed_at_without_timezone_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(status="completed", completed_at="2026-01-15T10:03:00")


# --------------------------------------------------------------------------- #
# Other fields.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", NON_EMPTY_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_non_empty_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(**{field: blank})


def test_baseline_revision_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(baseline_revision="bad")


def test_baseline_governance_revision_accepts_legacy():
    assert make_run_manifest(baseline_governance_revision="legacy").baseline_governance_revision == "legacy"


def test_baseline_governance_revision_accepts_sha256():
    assert make_run_manifest(baseline_governance_revision=OTHER_SHA256).baseline_governance_revision == OTHER_SHA256


def test_baseline_governance_revision_rejects_other():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(baseline_governance_revision="bogus")


def test_baseline_body_sha256_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(baseline_body_sha256="bad")


def test_random_seed_rejects_negative():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(random_seed=-1)


def test_random_seed_rejects_bool():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(random_seed=True)


@pytest.mark.parametrize("field", OPTIONAL_STRING_FIELDS)
def test_optional_string_field_accepts_none(field):
    assert getattr(make_run_manifest(**{field: None}), field) is None


@pytest.mark.parametrize("field", OPTIONAL_STRING_FIELDS)
def test_optional_string_field_accepts_non_empty(field):
    assert getattr(make_run_manifest(**{field: "model-x"}), field) == "model-x"


@pytest.mark.parametrize("field", OPTIONAL_STRING_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_optional_string_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(**{field: blank})


# --------------------------------------------------------------------------- #
# Strict fields (from_dict).
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(MANIFEST_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_run_manifest().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        EvolutionRunManifest.from_dict(data)


def test_unknown_field_rejected():
    data = make_run_manifest().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        EvolutionRunManifest.from_dict(data)


def test_wrong_contract_type_rejected():
    data = make_run_manifest().to_dict()
    data["contract_type"] = "bogus"
    with pytest.raises(ContractTypeMismatchError):
        EvolutionRunManifest.from_dict(data)


def test_wrong_schema_version_rejected():
    data = make_run_manifest().to_dict()
    data["schema_version"] = "1.1"
    with pytest.raises(UnsupportedSchemaVersionError):
        EvolutionRunManifest.from_dict(data)
