"""通用数据集分割评估与 Trace/Score 一致性检查。"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from evolution.contracts import EvalDataset, EvaluationScore, EvaluationTrace
from evolution.contracts.common import DatasetSplit, ensure_enum_value
from evolution.contracts.optimization import CaseEvaluationRef, SplitEvaluation
from evolution.core.run_store import EvolutionArtifactStore
from evolution.core.variant import EvaluationVariant
from evolution.errors import EvolutionPipelineError
from evolution.protocols import EvaluationRunner
from evolution.core.fitness import FitnessEvaluator


VariantT = TypeVar("VariantT", bound=EvaluationVariant)


def evaluate_variant_split(
    *,
    variant: VariantT,
    dataset: EvalDataset,
    split: str,
    runner: EvaluationRunner[VariantT],
    evaluator: FitnessEvaluator,
    run_id: str,
    score_id_factory: Callable[[str, str, str, str], str],
    scored_at_factory: Callable[[], str],
    artifact_store: EvolutionArtifactStore | None = None,
) -> SplitEvaluation:
    """评估指定 variant 的一个 split，并保存可选 Trace/Score 产物。"""

    if not isinstance(dataset, EvalDataset):
        raise EvolutionPipelineError("dataset: expected EvalDataset")
    ensure_enum_value(split, DatasetSplit, "evaluate_variant_split", "split")
    if not isinstance(run_id, str) or not run_id.strip():
        raise EvolutionPipelineError("run_id: expected a non-blank string")
    if not all(
        hasattr(variant, field)
        for field in ("variant_id", "kind", "candidate_id", "parent_candidate_id", "content_size_bytes")
    ) or not callable(getattr(variant, "to_target_ref", None)):
        raise EvolutionPipelineError("variant: expected an EvaluationVariant-compatible object")
    examples = {
        DatasetSplit.TRAIN.value: dataset.train_examples,
        DatasetSplit.VAL.value: dataset.val_examples,
        DatasetSplit.HOLDOUT.value: dataset.holdout_examples,
    }[split]
    cases: list[CaseEvaluationRef] = []
    target = variant.to_target_ref()
    for example in examples:
        try:
            trace = runner.run_case(variant, example)
        except Exception as exc:
            raise EvolutionPipelineError(
                f"runner failed for example {example.example_id!r}"
            ) from exc
        if not isinstance(trace, EvaluationTrace):
            raise EvolutionPipelineError("runner: expected EvaluationTrace")
        if trace.example_id != example.example_id:
            raise EvolutionPipelineError(
                f"trace.example_id: expected {example.example_id!r}; actual {trace.example_id!r}"
            )
        if trace.run_id != run_id:
            raise EvolutionPipelineError(
                f"trace.run_id: expected {run_id!r}; actual {trace.run_id!r}"
            )
        if trace.status not in {"completed", "failed", "cancelled"}:
            raise EvolutionPipelineError(
                f"trace.status: expected a terminal status; actual {trace.status!r}"
            )
        if trace.target != target:
            raise EvolutionPipelineError(
                f"trace.target: expected variant target {target!r}; actual {trace.target!r}"
            )
        try:
            score_id = score_id_factory(variant.variant_id, split, example.example_id, trace.trace_id)
            score = evaluator.score(
                example=example,
                trace=trace,
                dataset_id=dataset.dataset_id,
                dataset_version=dataset.dataset_version,
                split=split,
                score_id=score_id,
                scored_at=scored_at_factory(),
            )
        except Exception as exc:
            raise EvolutionPipelineError(
                f"evaluator failed for example {example.example_id!r}"
            ) from exc
        if not isinstance(score, EvaluationScore):
            raise EvolutionPipelineError("evaluator: expected EvaluationScore")
        if (
            score.score_id != score_id
            or score.run_id != run_id
            or score.example_id != example.example_id
            or score.trace_id != trace.trace_id
            or score.target != trace.target
            or score.dataset_id != dataset.dataset_id
            or score.dataset_version != dataset.dataset_version
            or score.split != split
        ):
            raise EvolutionPipelineError(
                f"score/trace/dataset relationship mismatch for example {example.example_id!r}"
            )
        if artifact_store is not None:
            artifact_store.save_trace(run_id, variant.variant_id, split, trace)
            artifact_store.save_score(run_id, variant.variant_id, split, score)
        cases.append(
            CaseEvaluationRef(
                example_id=example.example_id,
                trace_id=trace.trace_id,
                score_id=score.score_id,
                trace_status=trace.status,
                overall_score=score.overall_score,
                category=example.category,
                difficulty=example.difficulty,
                critical=example.critical,
                feedback=score.feedback,
            )
        )
    return SplitEvaluation.from_cases(split=split, cases=tuple(cases))
