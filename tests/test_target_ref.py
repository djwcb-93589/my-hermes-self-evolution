"""EvolutionTargetRef 合同（evolution/contracts/target.py）的测试。

同时覆盖 SkillSnapshot.to_target_ref() 与 SkillCandidate.baseline_target_ref()
把 Skill 专属合同映射到通用目标引用的关系。
"""

from __future__ import annotations

import pytest

from conftest import OTHER_SHA256, make_skill_candidate, make_skill_snapshot, make_target_ref
from evolution.contracts import EvolutionTargetRef, EvolutionTargetType
from evolution.contracts.target import _FIELDS as TARGET_FIELDS
from evolution.errors import (
    InvalidContractFieldError,
    MissingContractFieldError,
    UnknownContractFieldError,
)

NON_EMPTY_FIELDS = ["target_id", "display_name"]
SHA_FIELDS = ["revision", "content_sha256"]


# --------------------------------------------------------------------------- #
# 构造和往返转换。
# --------------------------------------------------------------------------- #

def test_valid_target_ref_constructs():
    ref = make_target_ref()
    assert ref.target_type == "skill"
    assert ref.target_id == "local:file-maintenance"
    assert ref.display_name == "file-maintenance"


def test_round_trip_to_dict_from_dict():
    original = make_target_ref()
    loaded = EvolutionTargetRef.from_dict(original.to_dict())
    assert loaded.to_dict() == original.to_dict()


# --------------------------------------------------------------------------- #
# target_type 枚举。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("value", [member.value for member in EvolutionTargetType])
def test_target_type_accepts_all_enum_values(value):
    assert make_target_ref(target_type=value).target_type == value


@pytest.mark.parametrize("bad", ["bogus", "", 123, None])
def test_target_type_rejects_invalid(bad):
    with pytest.raises(InvalidContractFieldError):
        make_target_ref(target_type=bad)


def test_target_type_rejects_non_string_in_from_dict():
    data = make_target_ref().to_dict()
    data["target_type"] = 123
    with pytest.raises(InvalidContractFieldError):
        EvolutionTargetRef.from_dict(data)


# --------------------------------------------------------------------------- #
# 非空字符串字段。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", NON_EMPTY_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_non_empty_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_target_ref(**{field: blank})


# --------------------------------------------------------------------------- #
# SHA-256 字段。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", SHA_FIELDS)
def test_sha_field_rejects_invalid_format(field):
    with pytest.raises(InvalidContractFieldError):
        make_target_ref(**{field: "bad"})


@pytest.mark.parametrize("field", SHA_FIELDS)
def test_sha_field_accepts_valid_sha256(field):
    assert getattr(make_target_ref(**{field: OTHER_SHA256}), field) == OTHER_SHA256


# --------------------------------------------------------------------------- #
# 严格字段（from_dict）。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", list(TARGET_FIELDS))
def test_missing_required_field_rejected(field):
    data = make_target_ref().to_dict()
    del data[field]
    with pytest.raises(MissingContractFieldError):
        EvolutionTargetRef.from_dict(data)


def test_unknown_field_rejected():
    data = make_target_ref().to_dict()
    data["unexpected"] = "value"
    with pytest.raises(UnknownContractFieldError):
        EvolutionTargetRef.from_dict(data)


# --------------------------------------------------------------------------- #
# SkillSnapshot.to_target_ref() 映射。
# --------------------------------------------------------------------------- #

def test_snapshot_to_target_ref_maps_skill_fields():
    snap = make_skill_snapshot()
    ref = snap.to_target_ref()
    assert isinstance(ref, EvolutionTargetRef)
    assert ref.target_type == EvolutionTargetType.SKILL.value
    assert ref.target_id == snap.skill_id
    assert ref.display_name == snap.name
    assert ref.revision == snap.revision
    assert ref.content_sha256 == snap.body_sha256


def test_snapshot_to_target_ref_equals_canonical_factory():
    # 规范工厂的 target ref 与 snapshot.to_target_ref() 完全一致。
    assert make_skill_snapshot().to_target_ref().to_dict() == make_target_ref().to_dict()


# --------------------------------------------------------------------------- #
# SkillCandidate.baseline_target_ref() 映射。
# --------------------------------------------------------------------------- #

def test_candidate_baseline_target_ref_maps_skill_fields():
    cand = make_skill_candidate()
    ref = cand.baseline_target_ref()
    assert isinstance(ref, EvolutionTargetRef)
    assert ref.target_type == EvolutionTargetType.SKILL.value
    assert ref.target_id == cand.skill_id
    assert ref.display_name == cand.skill_name
    assert ref.revision == cand.baseline_revision
    assert ref.content_sha256 == cand.baseline_body_sha256


def test_candidate_baseline_target_ref_equals_canonical_factory():
    assert make_skill_candidate().baseline_target_ref().to_dict() == make_target_ref().to_dict()


def test_snapshot_and_candidate_target_refs_agree():
    # 同一个 Skill 的快照引用与候选基线引用应指向同一个目标。
    assert (
        make_skill_snapshot().to_target_ref().to_dict()
        == make_skill_candidate().baseline_target_ref().to_dict()
    )
