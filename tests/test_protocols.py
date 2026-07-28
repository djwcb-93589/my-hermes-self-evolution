"""集成 Protocol 和公共合同导出的测试。

覆盖内容：
* CandidateApplyResult 生命周期校验（evolution/protocols.py）。
* 通用与 Skill 专用 Protocol 边界可以导入且保持抽象。
* evolution.contracts 的公共导出和枚举值。
* 仓库不会导入旁边的 hermes 包。
"""

from __future__ import annotations

import inspect
import re
from pathlib import Path
from typing import Protocol

import pytest

import evolution.protocols as proto_module
from conftest import (
    OTHER_SHA256,
    REVISION,
    make_eval_example,
    make_evaluation_trace,
    make_skill_candidate,
    make_skill_snapshot,
)
from evolution.contracts import (
    CONTRACT_SCHEMA_VERSION,
    ContractType,
    DatasetSource,
    Difficulty,
    EvalExample,
    EvaluationTrace,
    EvolutionRunManifest,
    EvolutionTargetRef,
    EvolutionTargetType,
    FrozenJSONValue,
    RunStatus,
    SkillCandidate,
    SkillManagedBy,
    SkillSnapshot,
    SkillSource,
    TraceEvent,
    TraceEventType,
)
from evolution.errors import InvalidContractFieldError
from evolution.protocols import (
    CandidateApplier,
    CandidateApplyResult,
    EvaluationRunner,
    SkillCandidateApplier,
    SkillSnapshotSource,
    SnapshotSource,
)

SKILL_NAME = "file-maintenance"
SKILL_ID = "local:file-maintenance"
MESSAGE = "applied via controlled boundary"

ALL_PROTOCOLS = [
    SnapshotSource,
    EvaluationRunner,
    CandidateApplier,
    SkillSnapshotSource,
    SkillCandidateApplier,
]


# --------------------------------------------------------------------------- #
# CandidateApplyResult。
# --------------------------------------------------------------------------- #

def test_apply_result_applied_true_requires_new_revision():
    result = CandidateApplyResult(
        applied=True,
        skill_name=SKILL_NAME,
        previous_revision=REVISION,
        new_revision=OTHER_SHA256,
        message=MESSAGE,
    )
    assert result.applied is True
    assert result.new_revision == OTHER_SHA256


def test_apply_result_applied_false_requires_none_new_revision():
    result = CandidateApplyResult(
        applied=False,
        skill_name=SKILL_NAME,
        previous_revision=REVISION,
        new_revision=None,
        message="not applied",
    )
    assert result.new_revision is None


def test_apply_result_applied_true_with_none_new_revision_rejected():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=True,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision=None,
            message=MESSAGE,
        )


def test_apply_result_applied_true_with_invalid_new_revision_rejected():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=True,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision="not-a-sha",
            message=MESSAGE,
        )


def test_apply_result_applied_false_with_non_none_new_revision_rejected():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=False,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision=OTHER_SHA256,
            message="not applied",
        )


def test_apply_result_previous_revision_must_be_sha256():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=False,
            skill_name=SKILL_NAME,
            previous_revision="bad",
            new_revision=None,
            message=MESSAGE,
        )


def test_apply_result_skill_name_non_empty():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=False,
            skill_name="",
            previous_revision=REVISION,
            new_revision=None,
            message=MESSAGE,
        )


def test_apply_result_message_non_empty():
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=False,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision=None,
            message="",
        )


@pytest.mark.parametrize("bad", [0, 1, "true", None])
def test_apply_result_applied_must_be_bool(bad):
    # ensure_bool(self.applied, ...) 会先执行，因此非 bool 的 applied
    # 会在检查 new_revision 一致性规则前被拒绝。
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=bad,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision=OTHER_SHA256,
            message=MESSAGE,
        )


# --------------------------------------------------------------------------- #
# Protocol 边界。
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("protocol", ALL_PROTOCOLS)
def test_protocols_are_abstract_protocols(protocol):
    assert issubclass(protocol, Protocol)
    with pytest.raises(TypeError):
        protocol()  # Protocol 不能直接实例化。


def test_protocol_methods_present():
    assert callable(getattr(SnapshotSource, "get_snapshot", None))
    assert callable(getattr(EvaluationRunner, "run_case", None))
    assert callable(getattr(CandidateApplier, "apply_candidate", None))
    assert callable(getattr(SkillSnapshotSource, "get_snapshot", None))
    assert callable(getattr(SkillCandidateApplier, "apply_candidate", None))


def test_skill_specific_protocols_extend_generic_ones():
    # Skill 专用 Protocol 应继承对应的通用 Protocol。这些 Protocol 未声明
    # runtime_checkable，无法用 issubclass，故通过 MRO 检查继承关系。
    assert SnapshotSource in SkillSnapshotSource.__mro__
    assert CandidateApplier in SkillCandidateApplier.__mro__


def test_minimal_fakes_are_structurally_compatible():
    """手写的 fake 满足每个 Protocol 的方法签名。"""

    class FakeSource:
        def get_snapshot(self, target_id: str) -> SkillSnapshot:
            return make_skill_snapshot()

    class FakeRunner:
        def run_case(self, snapshot: SkillSnapshot, example: EvalExample) -> EvaluationTrace:
            return make_evaluation_trace()

    class FakeApplier:
        def apply_candidate(self, candidate: SkillCandidate) -> CandidateApplyResult:
            return CandidateApplyResult(
                applied=False,
                skill_name=SKILL_NAME,
                previous_revision=REVISION,
                new_revision=None,
                message="fake",
            )

    source = FakeSource()
    runner = FakeRunner()
    applier = FakeApplier()
    assert isinstance(source.get_snapshot(SKILL_ID), SkillSnapshot)
    assert isinstance(
        runner.run_case(make_skill_snapshot(), make_eval_example()), EvaluationTrace
    )
    assert isinstance(applier.apply_candidate(make_skill_candidate()), CandidateApplyResult)


def test_protocols_module_defines_expected_symbols():
    """模块应只包含通用/Skill 专用 Protocol 与 CandidateApplyResult。"""

    own_classes = [
        obj
        for obj in vars(proto_module).values()
        if inspect.isclass(obj) and getattr(obj, "__module__", "") == "evolution.protocols"
    ]
    names = {obj.__name__ for obj in own_classes}
    assert names == {
        "CandidateApplyResult",
        "SnapshotSource",
        "EvaluationRunner",
        "CandidateApplier",
        "SkillSnapshotSource",
        "SkillCandidateApplier",
    }
    for obj in own_classes:
        if obj is CandidateApplyResult:
            continue
        assert issubclass(obj, Protocol)


def test_protocols_module_defines_no_concrete_adapter():
    """除 CandidateApplyResult 外，其余均为抽象 Protocol，不含真实适配器实现。"""

    own_classes = [
        obj
        for obj in vars(proto_module).values()
        if inspect.isclass(obj) and getattr(obj, "__module__", "") == "evolution.protocols"
    ]
    for obj in own_classes:
        if obj is CandidateApplyResult:
            continue
        assert issubclass(obj, Protocol)
        with pytest.raises(TypeError):
            obj()


# --------------------------------------------------------------------------- #
# 公共导出。
# --------------------------------------------------------------------------- #

def test_public_contract_symbols_importable():
    for symbol in (
        SkillSnapshot,
        SkillCandidate,
        EvalExample,
        TraceEvent,
        EvaluationTrace,
        EvolutionRunManifest,
        EvolutionTargetRef,
        EvolutionTargetType,
        SkillSource,
        SkillManagedBy,
        FrozenJSONValue,
    ):
        assert symbol is not None


def test_contract_schema_version_is_2_0():
    assert CONTRACT_SCHEMA_VERSION == "2.0"


@pytest.mark.parametrize(
    "enum_type,expected",
    [
        (
            ContractType,
            ["skill_snapshot", "eval_example", "evaluation_trace", "skill_candidate", "evolution_run_manifest"],
        ),
        (
            EvolutionTargetType,
            ["skill", "tool_description", "system_prompt_section", "tool_implementation"],
        ),
        (DatasetSource, ["golden", "synthetic", "session"]),
        (Difficulty, ["easy", "medium", "hard"]),
        (SkillSource, ["local", "bundled", "installed", "external"]),
        (SkillManagedBy, ["user", "curator", "system", "external"]),
        (
            TraceEventType,
            ["run_start", "model_call", "assistant_output", "tool_call", "tool_result", "error", "run_end"],
        ),
        (RunStatus, ["created", "running", "completed", "failed", "cancelled"]),
    ],
)
def test_enum_values(enum_type, expected):
    assert [member.value for member in enum_type] == expected


def test_evolution_does_not_import_hermes():
    """evolution/ 下的模块不得导入旁边的 hermes 包。"""

    pattern = re.compile(r"^\s*(import\s+hermes(?![\w])|from\s+hermes(?![\w]))", re.MULTILINE)
    evolution_root = Path(__file__).resolve().parent.parent / "evolution"
    offenders = []
    for py_file in evolution_root.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        if pattern.search(text):
            offenders.append(str(py_file.relative_to(evolution_root)))
    assert offenders == [], f"evolution imports hermes in: {offenders}"
