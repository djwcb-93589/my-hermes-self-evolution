"""Tests for the integration protocols and public contract exports.

Covers:
* CandidateApplyResult lifecycle validation (evolution/protocols.py).
* The Protocol boundaries are importable and remain abstract.
* The public evolution.contracts exports and enum values.
* The repository does not import the neighboring hermes package.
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
    ArtifactType,
    ContractType,
    DatasetSource,
    Difficulty,
    EvalExample,
    EvaluationTrace,
    EvolutionRunManifest,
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
    SkillSnapshotSource,
)

SKILL_NAME = "file-maintenance"
MESSAGE = "applied via controlled boundary"


# --------------------------------------------------------------------------- #
# CandidateApplyResult.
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
    # ensure_bool(self.applied, ...) runs first, so a non-bool applied is
    # rejected before the new_revision coherency rule is even consulted.
    with pytest.raises(InvalidContractFieldError):
        CandidateApplyResult(
            applied=bad,
            skill_name=SKILL_NAME,
            previous_revision=REVISION,
            new_revision=OTHER_SHA256,
            message=MESSAGE,
        )


# --------------------------------------------------------------------------- #
# Protocol boundaries.
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "protocol",
    [SkillSnapshotSource, EvaluationRunner, CandidateApplier],
)
def test_protocols_are_abstract_protocols(protocol):
    assert issubclass(protocol, Protocol)
    with pytest.raises(TypeError):
        protocol()  # Protocols cannot be instantiated directly.


def test_protocol_methods_present():
    assert callable(getattr(SkillSnapshotSource, "get_skill_snapshot", None))
    assert callable(getattr(EvaluationRunner, "run_case", None))
    assert callable(getattr(CandidateApplier, "apply_candidate", None))


def test_minimal_fakes_are_structurally_compatible():
    """A hand-written fake satisfies each protocol's method signature."""

    class FakeSource:
        def get_skill_snapshot(self, skill_name: str) -> SkillSnapshot:
            return make_skill_snapshot()

    class FakeRunner:
        def run_case(self, skill: SkillSnapshot, example: EvalExample) -> EvaluationTrace:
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
    assert isinstance(source.get_skill_snapshot(SKILL_NAME), SkillSnapshot)
    assert isinstance(
        runner.run_case(make_skill_snapshot(), make_eval_example()), EvaluationTrace
    )
    assert isinstance(applier.apply_candidate(make_skill_candidate()), CandidateApplyResult)


def test_protocols_module_defines_no_concrete_adapter():
    """Only the dataclass result and the three abstract Protocols live here."""

    own_classes = [
        obj
        for obj in vars(proto_module).values()
        if inspect.isclass(obj) and getattr(obj, "__module__", "") == "evolution.protocols"
    ]
    names = {obj.__name__ for obj in own_classes}
    assert names == {
        "CandidateApplyResult",
        "CandidateApplier",
        "EvaluationRunner",
        "SkillSnapshotSource",
    }
    for obj in own_classes:
        if obj is CandidateApplyResult:
            continue
        assert issubclass(obj, Protocol)


# --------------------------------------------------------------------------- #
# Public exports.
# --------------------------------------------------------------------------- #

def test_public_contract_symbols_importable():
    for symbol in (
        SkillSnapshot,
        SkillCandidate,
        EvalExample,
        TraceEvent,
        EvaluationTrace,
        EvolutionRunManifest,
        SkillSource,
        SkillManagedBy,
        FrozenJSONValue,
    ):
        assert symbol is not None


def test_contract_schema_version_is_1_0():
    assert CONTRACT_SCHEMA_VERSION == "1.0"


@pytest.mark.parametrize(
    "enum_type,expected",
    [
        (
            ContractType,
            ["skill_snapshot", "eval_example", "evaluation_trace", "skill_candidate", "evolution_run_manifest"],
        ),
        (ArtifactType, ["skill"]),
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
    """No module under evolution/ may import the neighboring hermes package."""

    pattern = re.compile(r"^\s*(import\s+hermes(?![\w])|from\s+hermes(?![\w]))", re.MULTILINE)
    evolution_root = Path(__file__).resolve().parent.parent / "evolution"
    offenders = []
    for py_file in evolution_root.rglob("*.py"):
        text = py_file.read_text(encoding="utf-8")
        if pattern.search(text):
            offenders.append(str(py_file.relative_to(evolution_root)))
    assert offenders == [], f"evolution imports hermes in: {offenders}"
