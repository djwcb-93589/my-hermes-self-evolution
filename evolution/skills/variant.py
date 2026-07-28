"""Skill Snapshot/Candidate 到通用 EvaluationVariant 的适配。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts import EvolutionTargetRef, SkillCandidate, SkillSnapshot
from evolution.contracts.common import VariantKind, ensure_enum_value, ensure_int, ensure_non_empty_string, ensure_sha256, sha256_text
from evolution.errors import MutationContractError


def assemble_skill_text(*, frontmatter: str, body: str) -> str:
    """按 Skill 文档规则组合 frontmatter 和正文，不解析或重排 YAML。"""

    ensure_non_empty_string(body, "skill_variant", "body")
    if frontmatter.strip():
        return f"---\n{frontmatter.strip()}\n---\n\n{body.rstrip()}\n"
    return f"{body.rstrip()}\n"


@dataclass(frozen=True, slots=True)
class SkillEvaluationVariant:
    """供公共 Pipeline 使用的 Skill 版本视图，不是顶层 JSON 合同。"""

    variant_id: str
    kind: str
    skill_id: str
    skill_name: str
    body: str
    body_sha256: str
    raw_text: str
    revision: str
    candidate_id: str | None
    parent_candidate_id: str | None
    content_size_bytes: int

    def __post_init__(self) -> None:
        name = "skill_evaluation_variant"
        ensure_non_empty_string(self.variant_id, name, "variant_id")
        ensure_enum_value(self.kind, VariantKind, name, "kind")
        ensure_non_empty_string(self.skill_id, name, "skill_id")
        ensure_non_empty_string(self.skill_name, name, "skill_name")
        ensure_non_empty_string(self.body, name, "body")
        ensure_sha256(self.body_sha256, name, "body_sha256")
        ensure_non_empty_string(self.raw_text, name, "raw_text")
        ensure_sha256(self.revision, name, "revision")
        expected_body_sha256 = sha256_text(self.body)
        if self.body_sha256 != expected_body_sha256:
            raise MutationContractError(
                f"{name}.body_sha256: expected SHA-256 of body {expected_body_sha256}; "
                f"actual {self.body_sha256}"
            )
        expected_revision = sha256_text(self.raw_text)
        if self.revision != expected_revision:
            raise MutationContractError(
                f"{name}.revision: expected SHA-256 of raw_text {expected_revision}; "
                f"actual {self.revision}"
            )
        if self.candidate_id is not None:
            ensure_non_empty_string(self.candidate_id, name, "candidate_id")
        if self.parent_candidate_id is not None:
            ensure_non_empty_string(self.parent_candidate_id, name, "parent_candidate_id")
        ensure_int(self.content_size_bytes, name, "content_size_bytes")
        if self.content_size_bytes != len(self.body.encode("utf-8")):
            raise MutationContractError(
                f"{name}.content_size_bytes: expected UTF-8 body length; actual {self.content_size_bytes}"
            )
        if self.kind == VariantKind.BASELINE.value:
            if self.variant_id != "baseline" or self.candidate_id is not None or self.parent_candidate_id is not None:
                raise MutationContractError("baseline variant has invalid identity")
        else:
            if self.variant_id != self.candidate_id or self.candidate_id is None:
                raise MutationContractError("candidate variant must use candidate_id as variant_id")

    def to_target_ref(self) -> EvolutionTargetRef:
        """返回当前 Skill 评估版本的目标引用。"""

        return EvolutionTargetRef(
            target_type="skill",
            target_id=self.skill_id,
            display_name=self.skill_name,
            revision=self.revision,
            content_sha256=self.body_sha256,
        )


class SkillVariantFactory:
    """把 SkillSnapshot 和 SkillCandidate 转换为完整可评估文本。"""

    def from_snapshot(self, snapshot: SkillSnapshot) -> SkillEvaluationVariant:
        """生成代表原始 Skill 文档的 baseline variant。"""

        if not isinstance(snapshot, SkillSnapshot):
            raise MutationContractError("snapshot: expected SkillSnapshot")
        return SkillEvaluationVariant(
            variant_id="baseline",
            kind=VariantKind.BASELINE.value,
            skill_id=snapshot.skill_id,
            skill_name=snapshot.name,
            body=snapshot.body,
            body_sha256=snapshot.body_sha256,
            raw_text=snapshot.raw_text,
            revision=snapshot.revision,
            candidate_id=None,
            parent_candidate_id=None,
            content_size_bytes=len(snapshot.body.encode("utf-8")),
        )

    def from_candidate(
        self,
        snapshot: SkillSnapshot,
        candidate: SkillCandidate,
    ) -> SkillEvaluationVariant:
        """检查 Candidate 的基线绑定后生成完整 Skill 文本。"""

        if not isinstance(snapshot, SkillSnapshot):
            raise MutationContractError("snapshot: expected SkillSnapshot")
        if not isinstance(candidate, SkillCandidate):
            raise MutationContractError("candidate: expected SkillCandidate")
        if candidate.skill_id != snapshot.skill_id or candidate.skill_name != snapshot.name:
            raise MutationContractError("candidate identity does not match snapshot")
        if candidate.baseline_revision != snapshot.revision:
            raise MutationContractError("candidate baseline_revision does not match snapshot")
        if candidate.baseline_body_sha256 != snapshot.body_sha256:
            raise MutationContractError("candidate baseline_body_sha256 does not match snapshot")
        if candidate.baseline_governance_revision != snapshot.governance_revision:
            raise MutationContractError("candidate baseline_governance_revision does not match snapshot")
        raw_text = assemble_skill_text(frontmatter=snapshot.frontmatter, body=candidate.body)
        return SkillEvaluationVariant(
            variant_id=candidate.candidate_id,
            kind=VariantKind.CANDIDATE.value,
            skill_id=candidate.skill_id,
            skill_name=candidate.skill_name,
            body=candidate.body,
            body_sha256=candidate.body_sha256,
            raw_text=raw_text,
            revision=sha256_text(raw_text),
            candidate_id=candidate.candidate_id,
            parent_candidate_id=candidate.parent_candidate_id,
            content_size_bytes=len(candidate.body.encode("utf-8")),
        )
