"""Small Protocol boundaries between this repository and MyHermes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from evolution.contracts import (
    EvalExample,
    EvaluationTrace,
    SkillCandidate,
    SkillSnapshot,
)
from evolution.contracts.common import ensure_bool, ensure_non_empty_string, ensure_optional_non_empty_string


class SkillSnapshotSource(Protocol):
    """Source of a versioned Skill snapshot supplied by an integration layer."""

    def get_skill_snapshot(self, skill_name: str) -> SkillSnapshot:
        """Return the named Skill as a versioned snapshot."""
        ...


class EvaluationRunner(Protocol):
    """Runner boundary for a future integration with a real AgentLoop."""

    def run_case(self, skill: SkillSnapshot, example: EvalExample) -> EvaluationTrace:
        """Run one example and return its captured trace."""
        ...


@dataclass(frozen=True, slots=True)
class CandidateApplyResult:
    """Result returned by a future controlled candidate-application boundary."""

    applied: bool
    skill_name: str
    previous_revision: str
    new_revision: str | None
    message: str

    def __post_init__(self) -> None:
        ensure_bool(self.applied, "candidate_apply_result", "applied")
        ensure_non_empty_string(self.skill_name, "candidate_apply_result", "skill_name")
        ensure_non_empty_string(
            self.previous_revision, "candidate_apply_result", "previous_revision"
        )
        ensure_optional_non_empty_string(
            self.new_revision, "candidate_apply_result", "new_revision"
        )
        ensure_non_empty_string(self.message, "candidate_apply_result", "message")


class CandidateApplier(Protocol):
    """Controlled boundary for a future review-approved candidate application."""

    def apply_candidate(self, candidate: SkillCandidate) -> CandidateApplyResult:
        """Apply a candidate through an external governance-aware integration."""
        ...
