"""Tests for the five shipped example contracts and their cross-references."""

from __future__ import annotations

import pytest

from conftest import EXAMPLES_DIR
from evolution.codec import load_contract
from evolution.contracts import (
    EvalExample,
    EvaluationTrace,
    EvolutionRunManifest,
    SkillCandidate,
    SkillSnapshot,
)


@pytest.fixture(scope="module")
def examples():
    return {
        "snapshot": load_contract(EXAMPLES_DIR / "skill_snapshot.json"),
        "example": load_contract(EXAMPLES_DIR / "eval_example.json"),
        "trace": load_contract(EXAMPLES_DIR / "evaluation_trace.json"),
        "candidate": load_contract(EXAMPLES_DIR / "skill_candidate.json"),
        "manifest": load_contract(EXAMPLES_DIR / "evolution_run_manifest.json"),
    }


@pytest.mark.parametrize(
    "key,expected_type",
    [
        ("snapshot", SkillSnapshot),
        ("example", EvalExample),
        ("trace", EvaluationTrace),
        ("candidate", SkillCandidate),
        ("manifest", EvolutionRunManifest),
    ],
)
def test_each_example_loads_as_expected_type(examples, key, expected_type):
    assert isinstance(examples[key], expected_type)


def test_skill_id_shared_across_snapshot_candidate_trace_manifest(examples):
    snap = examples["snapshot"]
    assert snap.skill_id == examples["candidate"].skill_id
    assert snap.skill_id == examples["trace"].skill_id
    assert snap.skill_id == examples["manifest"].skill_id


def test_skill_name_shared_across_snapshot_candidate_trace_manifest(examples):
    snap = examples["snapshot"]
    assert snap.name == examples["candidate"].skill_name
    assert snap.name == examples["trace"].skill_name
    assert snap.name == examples["manifest"].skill_name


def test_revision_shared_as_baseline_across_candidate_trace_manifest(examples):
    snap = examples["snapshot"]
    assert snap.revision == examples["candidate"].baseline_revision
    assert snap.revision == examples["trace"].skill_revision
    assert snap.revision == examples["manifest"].baseline_revision


def test_body_sha256_shared_as_baseline_across_candidate_trace_manifest(examples):
    snap = examples["snapshot"]
    assert snap.body_sha256 == examples["candidate"].baseline_body_sha256
    assert snap.body_sha256 == examples["trace"].skill_body_sha256
    assert snap.body_sha256 == examples["manifest"].baseline_body_sha256


def test_governance_revision_shared_across_candidate_and_manifest(examples):
    snap = examples["snapshot"]
    assert snap.governance_revision == examples["candidate"].baseline_governance_revision
    assert snap.governance_revision == examples["manifest"].baseline_governance_revision


def test_example_id_shared_between_eval_example_and_trace(examples):
    assert examples["example"].example_id == examples["trace"].example_id


def test_run_id_shared_between_manifest_and_trace(examples):
    assert examples["manifest"].run_id == examples["trace"].run_id


def test_snapshot_skill_id_equals_source_colon_name(examples):
    snap = examples["snapshot"]
    assert snap.skill_id == f"{snap.source}:{snap.name}"


def test_required_toolsets_uses_file_not_filesystem(examples):
    toolsets = examples["example"].required_toolsets
    assert "file" in toolsets
    assert "filesystem" not in toolsets
