"""Tests for the SkillSnapshot contract (evolution/contracts/artifact.py)."""

from __future__ import annotations

import pytest

from conftest import (
    BODY,
    BODY_SHA256,
    OTHER_SHA256,
    RAW_TEXT,
    REVISION,
    make_skill_snapshot,
)
from evolution.contracts import SkillSnapshot, SkillSource
from evolution.contracts.artifact import _FIELDS
from evolution.contracts.common import sha256_text
from evolution.errors import (
    ContractTypeMismatchError,
    ContentHashMismatchError,
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
    UnsupportedSchemaVersionError,
)

BLANK_FIELDS = [
    "skill_id",
    "name",
    "body",
    "raw_text",
    "revision",
    "governance_revision",
    "body_sha256",
    "logical_path",
    "captured_at",
]


# --------------------------------------------------------------------------- #
# Construction and round-trip.
# --------------------------------------------------------------------------- #

def test_valid_snapshot_constructs():
    snap = make_skill_snapshot()
    assert snap.skill_id == "local:file-maintenance"
    assert snap.revision == REVISION
    assert snap.body_sha256 == BODY_SHA256


def test_round_trip_to_dict_from_dict():
    original = make_skill_snapshot()
    loaded = SkillSnapshot.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


def test_empty_description_is_allowed():
    snap = make_skill_snapshot(description="")
    assert snap.description == ""


def test_empty_frontmatter_is_allowed():
    snap = make_skill_snapshot(frontmatter="")
    assert snap.frontmatter == ""


# --------------------------------------------------------------------------- #
# Required non-blank fields.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", BLANK_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_blank_required_field_rejected(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(**{field: blank})


# --------------------------------------------------------------------------- #
# revision.
# --------------------------------------------------------------------------- #

def test_revision_matching_raw_text_accepted():
    new_raw = "different complete skill text\n"
    snap = make_skill_snapshot(raw_text=new_raw, revision=sha256_text(new_raw))
    assert snap.revision == sha256_text(new_raw)


def test_revision_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(revision="bad")


def test_revision_valid_format_but_mismatch_rejected():
    with pytest.raises(ContentHashMismatchError):
        make_skill_snapshot(revision=OTHER_SHA256)


def test_raw_text_changed_but_revision_kept_rejected():
    # Keeping the canonical revision while changing raw_text must mismatch.
    with pytest.raises(ContentHashMismatchError):
        make_skill_snapshot(raw_text="completely different raw text\n")


# --------------------------------------------------------------------------- #
# body_sha256.
# --------------------------------------------------------------------------- #

def test_body_sha256_matching_body_accepted():
    new_body = "new body text\n"
    snap = make_skill_snapshot(body=new_body, body_sha256=sha256_text(new_body))
    assert snap.body_sha256 == sha256_text(new_body)


def test_body_sha256_invalid_format_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(body_sha256="bad")


def test_body_sha256_valid_format_but_mismatch_rejected():
    with pytest.raises(ContentHashMismatchError):
        make_skill_snapshot(body_sha256=OTHER_SHA256)


# --------------------------------------------------------------------------- #
# source and managed_by enums.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("value", [member.value for member in SkillSource])
def test_source_accepts_all_enum_values(value):
    assert make_skill_snapshot(source=value).source == value


@pytest.mark.parametrize("value", ["user", "curator", "system", "external"])
def test_managed_by_accepts_all_enum_values(value):
    assert make_skill_snapshot(managed_by=value).managed_by == value


@pytest.mark.parametrize("field", ["source", "managed_by"])
@pytest.mark.parametrize("bad", ["bogus", "", 123, None])
def test_source_or_managed_by_invalid_rejected(field, bad):
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(**{field: bad})


# --------------------------------------------------------------------------- #
# pinned / can_curate.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "pinned,can_curate",
    [(False, True), (False, False), (True, False)],
)
def test_pinned_can_curate_allowed_combinations(pinned, can_curate):
    snap = make_skill_snapshot(pinned=pinned, can_curate=can_curate)
    assert snap.pinned is pinned
    assert snap.can_curate is can_curate


def test_pinned_and_can_curate_both_true_rejected():
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(pinned=True, can_curate=True)


@pytest.mark.parametrize("field", ["pinned", "can_curate"])
@pytest.mark.parametrize("bad", [0, 1, "true", None])
def test_bool_field_rejects_non_bool(field, bad):
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(**{field: bad})


# --------------------------------------------------------------------------- #
# logical_path.
# --------------------------------------------------------------------------- #

def test_logical_path_canonical_accepted():
    snap = make_skill_snapshot()
    assert snap.logical_path == "skills/file-maintenance/SKILL.md"


@pytest.mark.parametrize(
    "bad_path",
    [
        "/file-maintenance/SKILL.md",  # absolute posix
        "C:\\skills\\file-maintenance\\SKILL.md",  # windows drive + backslash
        "skills\\file-maintenance\\SKILL.md",  # backslash separator
        "skills/../file-maintenance/SKILL.md",  # parent segment
        "skills/./file-maintenance/SKILL.md",  # dot segment
        "skills//file-maintenance/SKILL.md",  # empty segment
        "skills/other-skill/SKILL.md",  # wrong skill name
        "skills/file-maintenance/OTHER.md",  # wrong filename
    ],
)
def test_logical_path_invalid_rejected(bad_path):
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(logical_path=bad_path)


# --------------------------------------------------------------------------- #
# Strict fields (from_dict).
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_skill_snapshot().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        SkillSnapshot.from_dict(data)


def test_unknown_field_rejected():
    data = make_skill_snapshot().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        SkillSnapshot.from_dict(data)


def test_wrong_contract_type_rejected():
    data = make_skill_snapshot().to_dict()
    data["contract_type"] = "bogus"
    with pytest.raises(ContractTypeMismatchError):
        SkillSnapshot.from_dict(data)


def test_wrong_schema_version_rejected():
    data = make_skill_snapshot().to_dict()
    data["schema_version"] = "1.1"
    with pytest.raises(UnsupportedSchemaVersionError):
        SkillSnapshot.from_dict(data)


# --------------------------------------------------------------------------- #
# Known missing rule: skill_id is not enforced to equal f"{source}:{name}".
# --------------------------------------------------------------------------- #

@pytest.mark.xfail(
    strict=True,
    reason="SkillSnapshot does not yet enforce skill_id == f'{source}:{name}'",
)
def test_skill_id_must_equal_source_colon_name():
    # Desired behavior: a skill_id inconsistent with source and name should be
    # rejected. The current contract does not validate this relationship, so a
    # mismatched skill_id is accepted and this assertion fails (xfail).
    with pytest.raises(InvalidContractFieldError):
        make_skill_snapshot(skill_id="local:totally-different-skill")
