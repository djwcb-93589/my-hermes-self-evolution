"""Skill 目标的离线约束策略和检查器。"""

from __future__ import annotations

from dataclasses import dataclass
import math

from evolution.contracts import (
    ConstraintCheck,
    ConstraintReport,
    EvolutionTargetRef,
    SkillCandidate,
    SkillSnapshot,
)
from evolution.errors import ConstraintValidationError


@dataclass(frozen=True, slots=True)
class SkillConstraintPolicy:
    """定义 Skill 正文大小和增长比例的离线限制。"""

    max_body_bytes: int = 15 * 1024
    max_growth_ratio: float = 1.20

    def __post_init__(self) -> None:
        if (
            not isinstance(self.max_body_bytes, int)
            or isinstance(self.max_body_bytes, bool)
            or self.max_body_bytes < 1
        ):
            raise ConstraintValidationError(
                f"max_body_bytes: expected an integer >= 1; actual {self.max_body_bytes!r}"
            )
        if (
            isinstance(self.max_growth_ratio, bool)
            or not isinstance(self.max_growth_ratio, (int, float))
            or not math.isfinite(float(self.max_growth_ratio))
            or self.max_growth_ratio < 1.0
        ):
            raise ConstraintValidationError(
                f"max_growth_ratio: expected a finite number >= 1.0; "
                f"actual {self.max_growth_ratio!r}"
            )


def _body_bytes(body: str) -> int:
    """返回 Skill 正文的 UTF-8 字节数。"""

    return len(body.encode("utf-8"))


def _has_skill_structure(text: str) -> bool:
    """检查 Skill 文档是否保留 frontmatter 或 Markdown 标题起点。"""

    return text.lstrip().startswith(("---", "#"))


def _body_starts_with_markdown_heading(body: str) -> bool:
    """检查 Skill 正文去除前导空白后是否以 Markdown 标题开头。"""

    return body.lstrip().startswith("#")


class SkillConstraintValidator:
    """生成不修改输入对象的 Skill 基线和候选约束报告。"""

    def __init__(
        self,
        policy: SkillConstraintPolicy | None = None,
        validator_name: str = "skill_constraints",
        validator_version: str = "1.0",
    ) -> None:
        self.policy = policy or SkillConstraintPolicy()
        if not isinstance(self.policy, SkillConstraintPolicy):
            raise ConstraintValidationError(
                f"policy: expected SkillConstraintPolicy; actual {type(self.policy).__name__}"
            )
        if not isinstance(validator_name, str) or not validator_name.strip():
            raise ConstraintValidationError(
                f"validator_name: expected a non-blank string; actual {validator_name!r}"
            )
        if not isinstance(validator_version, str) or not validator_version.strip():
            raise ConstraintValidationError(
                f"validator_version: expected a non-blank string; actual {validator_version!r}"
            )
        self.validator_name = validator_name
        self.validator_version = validator_version

    def validate_baseline(
        self, snapshot: SkillSnapshot, *, report_id: str, created_at: str
    ) -> ConstraintReport:
        """检查基线 Skill 的非空、大小和文档结构。"""

        if not isinstance(snapshot, SkillSnapshot):
            raise ConstraintValidationError(
                f"snapshot: expected SkillSnapshot; actual {type(snapshot).__name__}"
            )
        body_size = _body_bytes(snapshot.body)
        checks = (
            ConstraintCheck(
                name="non_empty",
                passed=bool(snapshot.body.strip()),
                message="Skill 正文不能为空。",
                details={"body_bytes": body_size},
            ),
            ConstraintCheck(
                name="size_limit",
                passed=body_size <= self.policy.max_body_bytes,
                message="Skill 正文必须不超过配置的字节上限。",
                details={
                    "body_bytes": body_size,
                    "max_body_bytes": self.policy.max_body_bytes,
                },
            ),
            ConstraintCheck(
                name="skill_structure",
                passed=_has_skill_structure(snapshot.raw_text),
                message="Skill 文档应以 frontmatter 或 Markdown 标题开头。",
                details={"structure_detected": _has_skill_structure(snapshot.raw_text)},
            ),
        )
        return self._report(
            report_id=report_id,
            target=snapshot.to_target_ref(),
            candidate_id=None,
            checks=checks,
            created_at=created_at,
        )

    def validate_candidate(
        self,
        snapshot: SkillSnapshot,
        candidate: SkillCandidate,
        *,
        report_id: str,
        created_at: str,
    ) -> ConstraintReport:
        """检查候选版本的身份、基线、正文大小、增长比例和结构。"""

        if not isinstance(snapshot, SkillSnapshot):
            raise ConstraintValidationError(
                f"snapshot: expected SkillSnapshot; actual {type(snapshot).__name__}"
            )
        if not isinstance(candidate, SkillCandidate):
            raise ConstraintValidationError(
                f"candidate: expected SkillCandidate; actual {type(candidate).__name__}"
            )
        candidate_size = _body_bytes(candidate.body)
        baseline_size = _body_bytes(snapshot.body)
        growth_ratio = (
            candidate_size / baseline_size if baseline_size else float("inf")
        )
        baseline_body_has_heading = _body_starts_with_markdown_heading(snapshot.body)
        candidate_body_has_heading = _body_starts_with_markdown_heading(candidate.body)
        heading_required = baseline_body_has_heading
        checks = (
            ConstraintCheck(
                name="target_identity",
                passed=(candidate.skill_id == snapshot.skill_id and candidate.skill_name == snapshot.name),
                message="候选版本必须对应同一个 Skill 身份。",
                details={
                    "expected_skill_id": snapshot.skill_id,
                    "actual_skill_id": candidate.skill_id,
                    "expected_skill_name": snapshot.name,
                    "actual_skill_name": candidate.skill_name,
                },
            ),
            ConstraintCheck(
                name="baseline_revision",
                passed=candidate.baseline_revision == snapshot.revision,
                message="候选版本必须绑定当前完整文档 revision。",
                details={
                    "expected": snapshot.revision,
                    "actual": candidate.baseline_revision,
                },
            ),
            ConstraintCheck(
                name="baseline_content",
                passed=candidate.baseline_body_sha256 == snapshot.body_sha256,
                message="候选版本必须绑定当前 Skill 正文摘要。",
                details={
                    "expected": snapshot.body_sha256,
                    "actual": candidate.baseline_body_sha256,
                },
            ),
            ConstraintCheck(
                name="baseline_governance",
                passed=candidate.baseline_governance_revision == snapshot.governance_revision,
                message="候选版本必须绑定当前治理元数据 revision。",
                details={
                    "expected": snapshot.governance_revision,
                    "actual": candidate.baseline_governance_revision,
                },
            ),
            ConstraintCheck(
                name="non_empty",
                passed=bool(candidate.body.strip()),
                message="候选 Skill 正文不能为空。",
                details={"body_bytes": candidate_size},
            ),
            ConstraintCheck(
                name="size_limit",
                passed=candidate_size <= self.policy.max_body_bytes,
                message="候选 Skill 正文必须不超过配置的字节上限。",
                details={
                    "body_bytes": candidate_size,
                    "max_body_bytes": self.policy.max_body_bytes,
                },
            ),
            ConstraintCheck(
                name="growth_limit",
                passed=baseline_size > 0 and growth_ratio <= self.policy.max_growth_ratio,
                message="候选 Skill 正文增长比例必须不超过配置上限。",
                details={
                    "baseline_body_bytes": baseline_size,
                    "candidate_body_bytes": candidate_size,
                    "growth_ratio": growth_ratio if math.isfinite(growth_ratio) else None,
                    "max_growth_ratio": self.policy.max_growth_ratio,
                },
            ),
            ConstraintCheck(
                name="structure_preserved",
                passed=(not heading_required) or candidate_body_has_heading,
                message="当基线正文以 Markdown 标题开头时，候选正文也必须保留标题结构。",
                details={
                    "baseline_body_has_heading": baseline_body_has_heading,
                    "candidate_body_has_heading": candidate_body_has_heading,
                    "heading_required": heading_required,
                },
            ),
        )
        return self._report(
            report_id=report_id,
            target=snapshot.to_target_ref(),
            candidate_id=candidate.candidate_id,
            checks=checks,
            created_at=created_at,
        )

    def _report(
        self,
        *,
        report_id: str,
        target: EvolutionTargetRef,
        candidate_id: str | None,
        checks: tuple[ConstraintCheck, ...],
        created_at: str,
    ) -> ConstraintReport:
        """由检查集合创建报告并让合同验证最终一致性。"""

        return ConstraintReport(
            contract_type="constraint_report",
            schema_version="2.0",
            report_id=report_id,
            target=target,
            candidate_id=candidate_id,
            validator_name=self.validator_name,
            validator_version=self.validator_version,
            passed=all(check.passed for check in checks),
            checks=checks,
            created_at=created_at,
        )
