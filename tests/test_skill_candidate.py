"""Tests for the SkillCandidate contract (evolution/contracts/candidate.py)."""

from __future__ import annotations

import pytest

from conftest import CANDIDATE_ID, OTHER_SHA256, make_skill_candidate
from evolution.contracts import SkillCandidate
from evolution.contracts.candidate import _FIELDS as CANDIDATE_FIELDS
from evolution.contracts.common import sha256_text
from evolution.errors import (
    ContractTypeMismatchError,
    ContentHashMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

NON_EMPTY_FIELDS = [
    "candidate_id",
    "skill_id",
    "skill_name",
    "body",
    "change_summary",
    "mutation_reason",
]


# --------------------------------------------------------------------------- #
# Construction and round-trip.
# --------------------------------------------------------------------------- #

def test_valid_candidate_constructs():
    cand = make_skill_candidate()
    assert cand.candidate_id == CANDIDATE_ID
    assert cand.body_sha256 == sha256_text(cand.body)


def test_round_trip_to_dict_from_dict():
    original = make_skill_candidate()
    loaded = SkillCandidate.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


def test_to_dict_emits_list_for_feedback_ids():
    data = make_skill_candidate().to_dict()
    assert data["feedback_ids"] == ["feedback-file-maintenance-001"]
    assert isinstance(data["feedback_ids"], list)


def test_from_dict_restores_feedback_ids_as_tuple():
    loaded = SkillCandidate.from_dict(make_skill_candidate().to_dict())
    assert isinstance(loaded.feedback_ids, tuple)


# --------------------------------------------------------------------------- #
# body / body_sha256.
# --------------------------------------------------------------------------- #

def test_body_sha256_matches_body_when_body_changes():
    new_body = "different candidate body text\n"
    cand = make_skill_candidate(body=new_body, body_sha256=sha256_text(new_body))
    assert cand.body_sha256 == sha256_text(new_body)


@pytest.mark.parametrize("blank", ["", "   "])
def test_body_rejects_blank(blank):
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(body=blank)


def test_body_sha256_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(body_sha256="bad")


def test_body_sha256_mismatch_rejected():
    with pytest.raises(ContentHashMismatchError):
        make_skill_candidate(body_sha256=OTHER_SHA256)


# --------------------------------------------------------------------------- #
# baseline fields.
# --------------------------------------------------------------------------- #

def test_baseline_revision_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(baseline_revision="bad")


def test_baseline_governance_revision_accepts_legacy():
    assert make_skill_candidate(baseline_governance_revision="legacy").baseline_governance_revision == "legacy"


def test_baseline_governance_revision_accepts_sha256():
    assert make_skill_candidate(baseline_governance_revision=OTHER_SHA256).baseline_governance_revision == OTHER_SHA256


def test_baseline_governance_revision_rejects_other():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(baseline_governance_revision="bogus")


def test_baseline_body_sha256_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(baseline_body_sha256="bad")


# --------------------------------------------------------------------------- #
# parent_candidate_id.
# --------------------------------------------------------------------------- #

def test_parent_candidate_id_can_be_none():
    assert make_skill_candidate(parent_candidate_id=None).parent_candidate_id is None


def test_parent_candidate_id_can_be_different_id():
    cand = make_skill_candidate(parent_candidate_id="candidate-file-maintenance-001")
    assert cand.parent_candidate_id == "candidate-file-maintenance-001"


def test_parent_candidate_id_equal_to_candidate_id_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(parent_candidate_id=CANDIDATE_ID)


# --------------------------------------------------------------------------- #
# feedback_ids.
# --------------------------------------------------------------------------- #

def test_feedback_ids_accepts_tuple():
    cand = make_skill_candidate(feedback_ids=("fb-1", "fb-2"))
    assert cand.feedback_ids == ("fb-1", "fb-2")


def test_feedback_ids_rejects_duplicates():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(feedback_ids=("fb-1", "fb-1"))


def test_feedback_ids_rejects_whitespace_member():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(feedback_ids=("fb-1", "   "))


# --------------------------------------------------------------------------- #
# created_at.
# --------------------------------------------------------------------------- #

def test_created_at_requires_timezone():
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(created_at="2026-01-15T10:02:00")


# --------------------------------------------------------------------------- #
# Non-empty string fields.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", NON_EMPTY_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_non_empty_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_skill_candidate(**{field: blank})


# --------------------------------------------------------------------------- #
# Strict fields (from_dict).
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(CANDIDATE_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_skill_candidate().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        SkillCandidate.from_dict(data)


def test_unknown_field_rejected():
    data = make_skill_candidate().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        SkillCandidate.from_dict(data)


def test_wrong_contract_type_rejected():
    data = make_skill_candidate().to_dict()
    data["contract_type"] = "bogus"
    with pytest.raises(ContractTypeMismatchError):
        SkillCandidate.from_dict(data)


def test_wrong_schema_version_rejected():
    data = make_skill_candidate().to_dict()
    data["schema_version"] = "1.1"
    with pytest.raises(UnsupportedSchemaVersionError):
        SkillCandidate.from_dict(data)
