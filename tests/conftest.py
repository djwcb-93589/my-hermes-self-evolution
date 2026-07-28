"""Shared canonical data and construction factories for the P0-B test suite.

The factories below build *valid* contract instances using a single canonical
skill (``file-maintenance``). Every factory accepts keyword overrides so a test
can flip exactly one field and observe the resulting validation error. Hashes are
always computed from real text via :func:`sha256_text`; none are hand written.
"""

from __future__ import annotations

from pathlib import Path

from evolution.contracts import (
    CONTRACT_SCHEMA_VERSION,
    EvalExample,
    EvaluationTrace,
    EvolutionRunManifest,
    SkillCandidate,
    SkillSnapshot,
    TraceEvent,
)
from evolution.contracts.common import sha256_text

# --------------------------------------------------------------------------- #
# Canonical, shared test data.
# --------------------------------------------------------------------------- #

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = ROOT / "examples"

SKILL_NAME = "file-maintenance"
SKILL_ID = "local:file-maintenance"
LOGICAL_PATH = "skills/file-maintenance/SKILL.md"
GOVERNANCE_REVISION = "legacy"
SOURCE = "local"
MANAGED_BY = "curator"

RAW_TEXT = "---\nname: file-maintenance\n---\n\nKeep project files organized and document changes.\n"
BODY = "Keep project files organized and document changes.\n"
REVISION = sha256_text(RAW_TEXT)
BODY_SHA256 = sha256_text(BODY)
# A valid SHA-256 that is guaranteed *not* to match the canonical texts above.
OTHER_SHA256 = sha256_text("an unrelated piece of content used only as a stand-in hash")

CAPTURED_AT = "2026-01-15T10:00:00+08:00"

# EvalExample canonical values.
EXAMPLE_ID = "file-maintenance-basic-001"
TASK_INPUT = "Explain how to keep a small project directory organized after a file change."
EXPECTED_BEHAVIOR = (
    "The response gives a concise maintenance plan and mentions recording the change."
)
EXAMPLE_CATEGORY = "file_maintenance"

# Trace canonical values.
TRACE_ID = "trace-file-maintenance-001"
RUN_ID = "run-file-maintenance-001"
EVENT_TS = "2026-01-15T10:00:01+08:00"
FINAL_OUTPUT = "Group related files, remove generated clutter, and record the change."
TOKEN_USAGE = {"input_tokens": 18, "output_tokens": 12}

# SkillCandidate canonical values.
CANDIDATE_ID = "candidate-file-maintenance-002"
CANDIDATE_BODY = (
    "Keep project files organized, document changes, and preserve reversible edits.\n"
)
CANDIDATE_BODY_SHA256 = sha256_text(CANDIDATE_BODY)
CANDIDATE_CREATED_AT = "2026-01-15T10:02:00+08:00"
FEEDBACK_IDS = ("feedback-file-maintenance-001",)

# EvolutionRunManifest canonical values.
DATASET_ID = "golden-file-maintenance"
DATASET_VERSION = "1.0.0"
RANDOM_SEED = 7
MANIFEST_CREATED_AT = "2026-01-15T10:00:00+08:00"
MANIFEST_COMPLETED_AT = "2026-01-15T10:03:00+08:00"


# --------------------------------------------------------------------------- #
# SkillSnapshot.
# --------------------------------------------------------------------------- #

def make_skill_snapshot(**overrides) -> SkillSnapshot:
    """Build a valid SkillSnapshot, applying single-field keyword overrides."""

    fields: dict[str, object] = dict(
        contract_type="skill_snapshot",
        schema_version=CONTRACT_SCHEMA_VERSION,
        skill_id=SKILL_ID,
        name=SKILL_NAME,
        description="Keeps project files organized and records maintenance changes.",
        frontmatter="name: file-maintenance",
        body=BODY,
        raw_text=RAW_TEXT,
        source=SOURCE,
        managed_by=MANAGED_BY,
        pinned=False,
        can_curate=True,
        revision=REVISION,
        governance_revision=GOVERNANCE_REVISION,
        body_sha256=BODY_SHA256,
        logical_path=LOGICAL_PATH,
        captured_at=CAPTURED_AT,
    )
    fields.update(overrides)
    return SkillSnapshot(**fields)


# --------------------------------------------------------------------------- #
# EvalExample.
# --------------------------------------------------------------------------- #

def make_eval_example(**overrides) -> EvalExample:
    """Build a valid EvalExample, applying single-field keyword overrides."""

    fields: dict[str, object] = dict(
        contract_type="eval_example",
        schema_version=CONTRACT_SCHEMA_VERSION,
        example_id=EXAMPLE_ID,
        task_input=TASK_INPUT,
        expected_behavior=EXPECTED_BEHAVIOR,
        source="golden",
        difficulty="easy",
        category=EXAMPLE_CATEGORY,
        required_toolsets=("file",),
        fixture_id=None,
        critical=True,
        tags=("deterministic", "documentation"),
    )
    fields.update(overrides)
    return EvalExample(**fields)


# --------------------------------------------------------------------------- #
# TraceEvent.
# --------------------------------------------------------------------------- #

def make_trace_event(**overrides) -> TraceEvent:
    """Build a valid TraceEvent, applying single-field keyword overrides."""

    fields: dict[str, object] = dict(
        sequence=0,
        event_type="run_start",
        timestamp=EVENT_TS,
        payload={"run_id": RUN_ID},
    )
    fields.update(overrides)
    return TraceEvent(**fields)


def _default_events() -> tuple[TraceEvent, ...]:
    return (
        make_trace_event(
            sequence=0,
            event_type="run_start",
            payload={"run_id": RUN_ID},
        ),
        make_trace_event(
            sequence=1,
            event_type="assistant_output",
            payload={"text": FINAL_OUTPUT},
        ),
        make_trace_event(
            sequence=2,
            event_type="run_end",
            payload={"status": "completed"},
        ),
    )


# --------------------------------------------------------------------------- #
# EvaluationTrace.
# --------------------------------------------------------------------------- #

def make_evaluation_trace(**overrides) -> EvaluationTrace:
    """Build a valid completed EvaluationTrace, applying keyword overrides."""

    fields: dict[str, object] = dict(
        contract_type="evaluation_trace",
        schema_version=CONTRACT_SCHEMA_VERSION,
        trace_id=TRACE_ID,
        run_id=RUN_ID,
        example_id=EXAMPLE_ID,
        skill_id=SKILL_ID,
        skill_name=SKILL_NAME,
        skill_revision=REVISION,
        skill_body_sha256=BODY_SHA256,
        status="completed",
        final_output=FINAL_OUTPUT,
        events=_default_events(),
        duration_ms=42,
        error=None,
        token_usage=dict(TOKEN_USAGE),
        redaction_applied=False,
    )
    fields.update(overrides)
    return EvaluationTrace(**fields)


# --------------------------------------------------------------------------- #
# SkillCandidate.
# --------------------------------------------------------------------------- #

def make_skill_candidate(**overrides) -> SkillCandidate:
    """Build a valid SkillCandidate, applying single-field keyword overrides."""

    fields: dict[str, object] = dict(
        contract_type="skill_candidate",
        schema_version=CONTRACT_SCHEMA_VERSION,
        candidate_id=CANDIDATE_ID,
        skill_id=SKILL_ID,
        skill_name=SKILL_NAME,
        body=CANDIDATE_BODY,
        body_sha256=CANDIDATE_BODY_SHA256,
        baseline_revision=REVISION,
        baseline_governance_revision=GOVERNANCE_REVISION,
        baseline_body_sha256=BODY_SHA256,
        parent_candidate_id=None,
        change_summary="Adds an explicit reminder to preserve reversible edits.",
        mutation_reason="A review observation asked the Skill to make reversibility explicit.",
        feedback_ids=FEEDBACK_IDS,
        created_at=CANDIDATE_CREATED_AT,
    )
    fields.update(overrides)
    return SkillCandidate(**fields)


# --------------------------------------------------------------------------- #
# EvolutionRunManifest.
# --------------------------------------------------------------------------- #

def make_run_manifest(**overrides) -> EvolutionRunManifest:
    """Build a valid completed EvolutionRunManifest, applying keyword overrides."""

    fields: dict[str, object] = dict(
        contract_type="evolution_run_manifest",
        schema_version=CONTRACT_SCHEMA_VERSION,
        run_id=RUN_ID,
        status="completed",
        skill_id=SKILL_ID,
        skill_name=SKILL_NAME,
        baseline_revision=REVISION,
        baseline_governance_revision=GOVERNANCE_REVISION,
        baseline_body_sha256=BODY_SHA256,
        dataset_id=DATASET_ID,
        dataset_version=DATASET_VERSION,
        random_seed=RANDOM_SEED,
        optimizer_name=None,
        optimizer_model=None,
        judge_model=None,
        created_at=MANIFEST_CREATED_AT,
        completed_at=MANIFEST_COMPLETED_AT,
    )
    fields.update(overrides)
    return EvolutionRunManifest(**fields)
