"""EvolutionRunManifest 合同（evolution/contracts/run.py）的测试。"""

from __future__ import annotations

import pytest

from conftest import (
    MANIFEST_COMPLETED_AT,
    MANIFEST_CREATED_AT,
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

NON_EMPTY_FIELDS = ["dataset_id", "dataset_version"]
OPTIONAL_STRING_FIELDS = ["optimizer_name", "optimizer_model", "judge_model"]


# --------------------------------------------------------------------------- #
# 构造和往返转换。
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
# 生命周期规则。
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
    # 2026-01-15T10:00:00+08:00 等于 02:00Z；03:00Z 晚一小时。
    manifest = make_run_manifest(
        status="completed",
        created_at="2026-01-15T10:00:00+08:00",
        completed_at="2026-01-15T03:00:00+00:00",
    )
    assert manifest.completed_at is not None


def test_completed_at_earlier_across_timezones_rejected():
    # 2026-01-15T10:00:00+08:00 等于 02:00Z；01:00Z 早一小时。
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
# 其他字段。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("field", NON_EMPTY_FIELDS)
@pytest.mark.parametrize("blank", ["", "   "])
def test_non_empty_field_rejects_blank(field, blank):
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(**{field: blank})


def test_target_is_evolution_target_ref():
    from evolution.contracts import EvolutionTargetRef

    manifest = make_run_manifest()
    assert isinstance(manifest.target, EvolutionTargetRef)
    assert manifest.target.target_type == "skill"
    assert manifest.target.target_id == "local:file-maintenance"


def test_target_must_be_evolution_target_ref():
    with pytest.raises(InvalidContractFieldError):
        make_run_manifest(target={"target_type": "skill", "target_id": "x"})


def test_target_validation_propagates_via_from_dict():
    # 解码时嵌套 target 必须被校验：破坏 target 的 revision 后应被拒绝。
    data = make_run_manifest().to_dict()
    data["target"]["revision"] = "bad"
    with pytest.raises(InvalidContractFieldError):
        EvolutionRunManifest.from_dict(data)


def test_target_round_trips_through_to_dict():
    manifest = make_run_manifest()
    data = manifest.to_dict()
    assert isinstance(data["target"], dict)
    loaded = EvolutionRunManifest.from_dict(data)
    assert loaded.target.to_dict() == manifest.target.to_dict()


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
# 严格字段（from_dict）。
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
    data["schema_version"] = "1.0"  # 旧 schema 1.0 必须被 2.0 reader 拒绝。
    with pytest.raises(UnsupportedSchemaVersionError):
        EvolutionRunManifest.from_dict(data)
