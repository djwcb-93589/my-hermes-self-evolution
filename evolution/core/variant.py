"""通用可评估版本与目标专用转换工厂的类型边界。"""

from __future__ import annotations

from typing import Protocol, TypeVar

from evolution.contracts import EvolutionTargetRef


class EvaluationVariant(Protocol):
    """公共 Pipeline 唯一需要读取的版本视图。"""

    variant_id: str
    kind: str
    candidate_id: str | None
    parent_candidate_id: str | None
    content_size_bytes: int

    def to_target_ref(self) -> EvolutionTargetRef:
        """返回该离线评估版本的目标引用。"""
        ...


class CandidateIdentity(Protocol):
    """公共 Pipeline 读取候选身份的最小结构化接口。"""

    candidate_id: str
    parent_candidate_id: str | None


SnapshotT = TypeVar("SnapshotT")
CandidateT = TypeVar("CandidateT", bound=CandidateIdentity)
VariantT = TypeVar("VariantT", bound=EvaluationVariant)


class VariantFactory(Protocol[SnapshotT, CandidateT, VariantT]):
    """把目标专用 Snapshot/Candidate 转换为公共评估版本。"""

    def from_snapshot(self, snapshot: SnapshotT) -> VariantT:
        """生成 baseline 评估版本。"""
        ...

    def from_candidate(self, snapshot: SnapshotT, candidate: CandidateT) -> VariantT:
        """生成 candidate 评估版本。"""
        ...
