"""Skill MutationEngine 的目标专用类型边界。"""

from __future__ import annotations

from typing import Protocol

from evolution.contracts import SkillCandidate, SkillSnapshot
from evolution.contracts.optimization import OptimizationFeedbackItem
from evolution.protocols import MutationEngine


class SkillMutationEngine(
    MutationEngine[SkillSnapshot, SkillCandidate],
    Protocol,
):
    """只声明 Skill 候选生成接口，不实现模型或规则生成器。"""

    optimizer_name: str
    optimizer_version: str

    def propose_candidate(
        self,
        *,
        snapshot: SkillSnapshot,
        parent_candidate: SkillCandidate | None,
        feedback: tuple[OptimizationFeedbackItem, ...],
        iteration: int,
        run_id: str,
        created_at: str,
    ) -> SkillCandidate:
        """根据 train feedback 返回目标专用 Candidate。"""
        ...
