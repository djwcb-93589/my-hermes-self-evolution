"""通用进化流水线与 Skill 专用集成边界的 Protocol。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, TypeVar

from evolution.contracts import (
    ConstraintReport,
    EvalExample,
    EvalDataset,
    EvaluationTrace,
    SkillCandidate,
    SkillSnapshot,
)
from evolution.contracts.optimization import OptimizationFeedbackItem
from evolution.contracts.common import ensure_bool, ensure_non_empty_string, ensure_sha256
from evolution.errors import InvalidContractFieldError

if TYPE_CHECKING:
    from evolution.core.variant import EvaluationVariant

SnapshotT = TypeVar("SnapshotT")
CandidateT = TypeVar("CandidateT")
ApplyResultT = TypeVar("ApplyResultT")
VariantT = TypeVar("VariantT", bound="EvaluationVariant")


class SnapshotSource(Protocol[SnapshotT]):
    """提供任意进化目标快照的通用数据源边界。"""

    def get_snapshot(self, target_id: str) -> SnapshotT:
        """按目标 ID 返回目标专用快照。"""
        ...


class EvaluationRunner(Protocol[VariantT]):
    """接收任意目标评估版本并运行评估用例的通用边界。"""

    def run_case(self, variant: VariantT, example: EvalExample) -> EvaluationTrace:
        """运行一个评估用例并返回通用 EvaluationTrace。"""
        ...


class EvalExampleGenerator(Protocol):
    """根据目标正文生成一组已通过合同校验的评估用例。"""

    def generate_examples(
        self,
        target_text: str,
        count: int,
    ) -> tuple[EvalExample, ...]:
        """根据目标正文和数量请求返回一组 EvalExample。"""
        ...


class EvalDatasetBuilder(Protocol):
    """将评估用例组织成可复现数据集的边界。"""

    def build(self, examples: tuple[EvalExample, ...]) -> EvalDataset:
        """返回一个已完成固定种子分割的数据集。"""
        ...


class ConstraintValidator(Protocol[SnapshotT, CandidateT]):
    """检查基线或候选版本是否满足目标专用约束的边界。"""

    def validate_baseline(
        self, snapshot: SnapshotT, *, report_id: str, created_at: str
    ) -> ConstraintReport:
        """返回基线版本的约束报告。"""
        ...

    def validate_candidate(
        self,
        snapshot: SnapshotT,
        candidate: CandidateT,
        *,
        report_id: str,
        created_at: str,
    ) -> ConstraintReport:
        """返回候选版本的约束报告。"""
        ...


class MutationEngine(Protocol[SnapshotT, CandidateT]):
    """根据当前 baseline、parent 和 train feedback 生成候选的边界。"""

    optimizer_name: str
    optimizer_version: str

    def propose_candidate(
        self,
        *,
        snapshot: SnapshotT,
        parent_candidate: CandidateT | None,
        feedback: tuple[OptimizationFeedbackItem, ...],
        iteration: int,
        run_id: str,
        created_at: str,
    ) -> CandidateT:
        """返回目标适配层创建的 Candidate。"""
        ...


class CandidateApplier(Protocol[CandidateT, ApplyResultT]):
    """接收目标专用候选并返回目标专用应用结果的边界。"""

    def apply_candidate(self, candidate: CandidateT) -> ApplyResultT:
        """通过外部治理感知集成应用候选版本。"""
        ...


class SkillSnapshotSource(SnapshotSource[SkillSnapshot], Protocol):
    """Skill 专用的快照来源边界，不实现具体适配器。"""

    def get_snapshot(self, target_id: str) -> SkillSnapshot:
        """按 Skill 目标 ID 返回 SkillSnapshot。"""
        ...


class SkillCandidateApplier(
    CandidateApplier[SkillCandidate, "CandidateApplyResult"],
    Protocol,
):
    """Skill 专用的候选应用边界，不实现真实应用逻辑。"""

    def apply_candidate(self, candidate: SkillCandidate) -> "CandidateApplyResult":
        """通过 MyHermes 治理接口应用 Skill 候选。"""
        ...


@dataclass(frozen=True, slots=True)
class CandidateApplyResult:
    """当前 Skill Phase 1 的候选应用结果。

    未来其他进化目标可以定义各自的 ApplyResult，不强行复用 Skill 的版本语义。
    """

    applied: bool
    skill_name: str
    previous_revision: str
    new_revision: str | None
    message: str

    def __post_init__(self) -> None:
        ensure_bool(self.applied, "candidate_apply_result", "applied")
        ensure_non_empty_string(self.skill_name, "candidate_apply_result", "skill_name")
        ensure_sha256(
            self.previous_revision, "candidate_apply_result", "previous_revision"
        )
        if self.applied:
            if self.new_revision is None:
                raise InvalidContractFieldError(
                    "candidate_apply_result.new_revision: expected a SHA-256 when applied "
                    "is True; actual None"
                )
            ensure_sha256(self.new_revision, "candidate_apply_result", "new_revision")
        elif self.new_revision is not None:
            raise InvalidContractFieldError(
                "candidate_apply_result.new_revision: expected None when applied is False; "
                f"actual {self.new_revision!r}"
            )
        ensure_non_empty_string(self.message, "candidate_apply_result", "message")
