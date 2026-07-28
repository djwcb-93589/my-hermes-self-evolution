"""目标无关的离线优化编排、择优和停止规则。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

from evolution.contracts import (
    ConstraintReport,
    EvalDataset,
    EvolutionIteration,
    EvolutionReport,
    EvolutionRunManifest,
    EvolutionTargetRef,
    RunStatus,
    SplitEvaluation,
)
from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    DatasetSplit,
    EvolutionIterationStatus,
    EvolutionRecommendation,
    ensure_finite_float,
    ensure_int,
    ensure_non_empty_string,
)
from evolution.contracts.optimization import OptimizationFeedbackItem
from evolution.core.evaluation import evaluate_variant_split
from evolution.core.run_store import EvolutionArtifactStore
from evolution.core.variant import CandidateIdentity, EvaluationVariant, VariantFactory
from evolution.errors import EvolutionError, EvolutionPipelineError, MutationContractError
from evolution.protocols import ConstraintValidator, EvaluationRunner, MutationEngine
from evolution.core.fitness import FitnessEvaluator


SnapshotT = TypeVar("SnapshotT")
CandidateT = TypeVar("CandidateT", bound=CandidateIdentity)
VariantT = TypeVar("VariantT", bound=EvaluationVariant)


@dataclass(frozen=True, slots=True)
class EvolutionPolicy:
    """控制迭代次数、反馈数量、停止和比较精度。"""

    iterations: int = 5
    max_feedback_items: int = 20
    stop_after_no_improvement: int = 3
    score_epsilon: float = 1e-9
    minimum_holdout_improvement: float = 0.0

    def __post_init__(self) -> None:
        ensure_int(self.iterations, "evolution_policy", "iterations", minimum=1)
        if self.iterations > 100:
            raise EvolutionPipelineError("evolution_policy.iterations: expected <= 100")
        ensure_int(self.max_feedback_items, "evolution_policy", "max_feedback_items", minimum=1)
        ensure_int(self.stop_after_no_improvement, "evolution_policy", "stop_after_no_improvement", minimum=1)
        ensure_finite_float(self.score_epsilon, "evolution_policy", "score_epsilon")
        ensure_finite_float(
            self.minimum_holdout_improvement,
            "evolution_policy",
            "minimum_holdout_improvement",
        )
        if self.score_epsilon < 0 or self.minimum_holdout_improvement < 0:
            raise EvolutionPipelineError("evolution_policy: score thresholds cannot be negative")


def build_optimization_feedback(
    evaluation: SplitEvaluation,
    *,
    limit: int,
) -> tuple[OptimizationFeedbackItem, ...]:
    """从 train 汇总中按低分优先构造有限反馈。"""

    if not isinstance(evaluation, SplitEvaluation):
        raise EvolutionPipelineError("evaluation: expected SplitEvaluation")
    if evaluation.split != DatasetSplit.TRAIN.value:
        raise EvolutionPipelineError("evaluation.split: expected 'train'")
    ensure_int(limit, "optimization_feedback", "limit", minimum=1)
    ordered = sorted(
        evaluation.cases,
        key=lambda case: (case.overall_score, case.example_id),
    )
    return tuple(
        OptimizationFeedbackItem(
            example_id=case.example_id,
            split=DatasetSplit.TRAIN.value,
            trace_id=case.trace_id,
            score_id=case.score_id,
            overall_score=case.overall_score,
            critical=case.critical,
            feedback=case.feedback,
        )
        for case in ordered[:limit]
    )


def _stable_artifact_id(prefix: str, *parts: str) -> str:
    """生成不依赖随机数的内部制品 ID。"""

    from evolution.contracts.common import sha256_text

    ensure_non_empty_string(prefix, "stable_artifact_id", "prefix")
    digest = sha256_text("|".join(parts))[:24]
    return f"{prefix}-{digest}"


def _is_better_variant(
    *,
    candidate: EvaluationVariant,
    candidate_train: SplitEvaluation,
    candidate_val: SplitEvaluation,
    current: EvaluationVariant | None,
    current_train: SplitEvaluation | None,
    current_val: SplitEvaluation | None,
    policy: EvolutionPolicy,
) -> bool:
    """按 val、train、内容长度和 variant_id 的稳定顺序比较。"""

    if current is None or current_train is None or current_val is None:
        return True
    val_delta = candidate_val.mean_score - current_val.mean_score
    if val_delta > policy.score_epsilon:
        return True
    if val_delta < -policy.score_epsilon:
        return False
    train_delta = candidate_train.mean_score - current_train.mean_score
    if train_delta > policy.score_epsilon:
        return True
    if train_delta < -policy.score_epsilon:
        return False
    if candidate.content_size_bytes != current.content_size_bytes:
        return candidate.content_size_bytes < current.content_size_bytes
    return candidate.variant_id < current.variant_id


def _ensure_candidate_identity(
    candidate: object,
    *,
    expected_parent_id: str | None,
    seen_ids: set[str],
) -> tuple[str, str | None]:
    """只读取通用 CandidateIdentity 字段，不窥视目标专用内容。"""

    candidate_id = getattr(candidate, "candidate_id", None)
    parent_id = getattr(candidate, "parent_candidate_id", None)
    if not isinstance(candidate_id, str) or not candidate_id.strip():
        raise MutationContractError("candidate.candidate_id: expected a non-blank string")
    if candidate_id in seen_ids:
        raise MutationContractError(f"candidate.candidate_id: duplicate ID {candidate_id!r}")
    if parent_id is not None and (not isinstance(parent_id, str) or not parent_id.strip()):
        raise MutationContractError("candidate.parent_candidate_id: expected None or non-blank string")
    if parent_id != expected_parent_id:
        raise MutationContractError(
            f"candidate.parent_candidate_id: expected {expected_parent_id!r}; actual {parent_id!r}"
        )
    seen_ids.add(candidate_id)
    return candidate_id, parent_id


def _validate_baseline_variant_identity(variant: EvaluationVariant) -> None:
    """校验 VariantFactory 返回的 baseline 是否具有通用身份。"""

    kind = getattr(variant, "kind", None)
    if kind != "baseline":
        raise MutationContractError(
            "VariantFactory returned invalid baseline: "
            f"variant.kind expected 'baseline'; actual {kind!r}"
        )
    variant_id = getattr(variant, "variant_id", None)
    if variant_id != "baseline":
        raise MutationContractError(
            "VariantFactory returned invalid baseline: "
            f"variant.variant_id expected 'baseline'; actual {variant_id!r}"
        )
    candidate_id = getattr(variant, "candidate_id", None)
    if candidate_id is not None:
        raise MutationContractError(
            "VariantFactory returned invalid baseline: "
            f"variant.candidate_id expected None; actual {candidate_id!r}"
        )
    parent_candidate_id = getattr(variant, "parent_candidate_id", None)
    if parent_candidate_id is not None:
        raise MutationContractError(
            "VariantFactory returned invalid baseline: "
            "variant.parent_candidate_id expected None; "
            f"actual {parent_candidate_id!r}"
        )
    _validate_variant_content_size(variant, context="baseline")
    _validate_variant_target(variant, context="baseline")


def _validate_candidate_variant_identity(
    *,
    variant: EvaluationVariant,
    candidate_id: str,
    parent_candidate_id: str | None,
) -> None:
    """校验 Candidate Variant 与通用 CandidateIdentity 的对应关系。"""

    kind = getattr(variant, "kind", None)
    if kind != "candidate":
        raise MutationContractError(
            f"candidate {candidate_id!r}: variant.kind expected 'candidate'; actual {kind!r}"
        )
    variant_id = getattr(variant, "variant_id", None)
    if variant_id != candidate_id:
        raise MutationContractError(
            f"candidate {candidate_id!r}: variant.variant_id expected {candidate_id!r}; "
            f"actual {variant_id!r}"
        )
    actual_candidate_id = getattr(variant, "candidate_id", None)
    if actual_candidate_id != candidate_id:
        raise MutationContractError(
            f"candidate {candidate_id!r}: variant.candidate_id expected {candidate_id!r}; "
            f"actual {actual_candidate_id!r}"
        )
    actual_parent_id = getattr(variant, "parent_candidate_id", None)
    if actual_parent_id != parent_candidate_id:
        raise MutationContractError(
            f"candidate {candidate_id!r}: variant.parent_candidate_id expected "
            f"{parent_candidate_id!r}; actual {actual_parent_id!r}"
        )
    _validate_variant_content_size(variant, context=f"candidate {candidate_id!r}")
    _validate_variant_target(variant, context=f"candidate {candidate_id!r}")


def _validate_variant_content_size(variant: EvaluationVariant, *, context: str) -> None:
    """校验通用 Variant 的 UTF-8 内容长度字段类型。"""

    content_size_bytes = getattr(variant, "content_size_bytes", None)
    if (
        isinstance(content_size_bytes, bool)
        or not isinstance(content_size_bytes, int)
        or content_size_bytes < 0
    ):
        raise MutationContractError(
            f"{context} variant.content_size_bytes expected a non-negative integer; "
            f"actual {content_size_bytes!r}"
        )


def _validate_variant_target(variant: EvaluationVariant, *, context: str) -> None:
    """校验 Variant 能提供合法的通用目标引用。"""

    try:
        target = variant.to_target_ref()
    except Exception as exc:
        raise MutationContractError(
            f"{context} variant.to_target_ref() returned an invalid target"
        ) from exc
    if not isinstance(target, EvolutionTargetRef):
        raise MutationContractError(
            f"{context} variant.to_target_ref() expected EvolutionTargetRef; "
            f"actual {type(target).__name__}"
        )
    try:
        target.to_dict()
    except Exception as exc:
        raise MutationContractError(
            f"{context} variant.to_target_ref() returned an invalid target"
        ) from exc


def _validate_baseline_constraint_report(
    *,
    report: ConstraintReport,
    expected_report_id: str,
    baseline_target: EvolutionTargetRef,
) -> None:
    """校验 baseline 约束报告属于当前运行和正式目标。"""

    if not isinstance(report, ConstraintReport):
        raise EvolutionPipelineError(
            "baseline constraint validator returned an invalid ConstraintReport"
        )
    if report.report_id != expected_report_id:
        raise EvolutionPipelineError(
            "baseline constraint report.report_id expected "
            f"{expected_report_id!r}; actual {report.report_id!r}"
        )
    if report.target != baseline_target:
        raise EvolutionPipelineError(
            "baseline constraint report.target expected the baseline target; "
            f"actual {report.target!r}"
        )
    if report.candidate_id is not None:
        raise EvolutionPipelineError(
            "baseline constraint report.candidate_id expected None; "
            f"actual {report.candidate_id!r}"
        )


def _validate_candidate_constraint_report(
    *,
    report: ConstraintReport,
    expected_report_id: str,
    baseline_target: EvolutionTargetRef,
    candidate_id: str,
) -> None:
    """校验 Candidate 约束报告属于当前目标和 Candidate。"""

    if not isinstance(report, ConstraintReport):
        raise EvolutionPipelineError(
            f"candidate {candidate_id!r} constraint validator returned an invalid ConstraintReport"
        )
    if report.report_id != expected_report_id:
        raise EvolutionPipelineError(
            f"candidate {candidate_id!r} constraint report.report_id expected "
            f"{expected_report_id!r}; actual {report.report_id!r}"
        )
    if report.target != baseline_target:
        raise EvolutionPipelineError(
            f"candidate {candidate_id!r} constraint report.target expected the baseline target; "
            f"actual {report.target!r}"
        )
    if report.candidate_id != candidate_id:
        raise EvolutionPipelineError(
            f"candidate {candidate_id!r} constraint report.candidate_id expected "
            f"{candidate_id!r}; actual {report.candidate_id!r}"
        )


class EvolutionPipeline(Generic[SnapshotT, CandidateT, VariantT]):
    """运行目标无关优化流程，并通过 VariantFactory 连接目标适配层。"""

    def __init__(
        self,
        *,
        variant_factory: VariantFactory[SnapshotT, CandidateT, VariantT],
        mutation_engine: MutationEngine[SnapshotT, CandidateT],
        runner: EvaluationRunner[VariantT],
        evaluator: FitnessEvaluator,
        constraint_validator: ConstraintValidator[SnapshotT, CandidateT],
        artifact_store: EvolutionArtifactStore | None,
        policy: EvolutionPolicy,
        clock: Callable[[], str],
    ) -> None:
        self.variant_factory = variant_factory
        self.mutation_engine = mutation_engine
        self.runner = runner
        self.evaluator = evaluator
        self.constraint_validator = constraint_validator
        self.artifact_store = artifact_store
        self.policy = policy
        self.clock = clock

    def run(
        self,
        *,
        snapshot: SnapshotT,
        dataset: EvalDataset,
        run_id: str,
        report_id: str,
    ) -> EvolutionReport:
        """执行一次完整离线优化，并在异常时尽力保存 failed Manifest。"""

        if not isinstance(dataset, EvalDataset):
            raise EvolutionPipelineError("dataset: expected EvalDataset")
        ensure_non_empty_string(run_id, "evolution_pipeline", "run_id")
        ensure_non_empty_string(report_id, "evolution_pipeline", "report_id")
        try:
            baseline_variant = self.variant_factory.from_snapshot(snapshot)
            baseline_target = baseline_variant.to_target_ref()
            _validate_baseline_variant_identity(baseline_variant)
            self._validate_dataset_target(dataset, baseline_target)
            created_at = self.clock()
            running_manifest = self._manifest(
                run_id=run_id,
                target=baseline_target,
                dataset=dataset,
                status=RunStatus.RUNNING.value,
                created_at=created_at,
                completed_at=None,
            )
            if self.artifact_store is not None:
                self.artifact_store.save_manifest(running_manifest)
            return self._run_after_manifest(
                snapshot=snapshot,
                dataset=dataset,
                baseline_variant=baseline_variant,
                baseline_target=baseline_target,
                run_id=run_id,
                report_id=report_id,
                created_at=created_at,
            )
        except Exception as exc:
            if "baseline_target" in locals() and "created_at" in locals() and self.artifact_store is not None:
                try:
                    self.artifact_store.save_manifest(
                        self._manifest(
                            run_id=run_id,
                            target=baseline_target,
                            dataset=dataset,
                            status=RunStatus.FAILED.value,
                            created_at=created_at,
                            completed_at=self.clock(),
                        )
                    )
                except Exception as save_exc:
                    exc.add_note(f"failed to save failed manifest: {save_exc}")
            if isinstance(exc, EvolutionPipelineError):
                raise
            if isinstance(exc, EvolutionError):
                raise
            raise EvolutionPipelineError("evolution pipeline failed") from exc

    def _manifest(
        self,
        *,
        run_id: str,
        target: EvolutionTargetRef,
        dataset: EvalDataset,
        status: str,
        created_at: str,
        completed_at: str | None,
    ) -> EvolutionRunManifest:
        return EvolutionRunManifest(
            contract_type="evolution_run_manifest",
            schema_version=CONTRACT_SCHEMA_VERSION,
            run_id=run_id,
            status=status,
            target=target,
            dataset_id=dataset.dataset_id,
            dataset_version=dataset.dataset_version,
            random_seed=dataset.random_seed,
            optimizer_name=self.mutation_engine.optimizer_name,
            optimizer_model=None,
            judge_model=None,
            created_at=created_at,
            completed_at=completed_at,
        )

    @staticmethod
    def _validate_dataset_target(dataset: EvalDataset, target: EvolutionTargetRef) -> None:
        if dataset.target_type != target.target_type or dataset.target_id != target.target_id:
            raise EvolutionPipelineError(
                "dataset target does not match baseline variant target"
            )

    def _evaluate(
        self,
        *,
        variant: VariantT,
        dataset: EvalDataset,
        split: str,
        run_id: str,
        artifact_store: EvolutionArtifactStore | None,
    ) -> SplitEvaluation:
        return evaluate_variant_split(
            variant=variant,
            dataset=dataset,
            split=split,
            runner=self.runner,
            evaluator=self.evaluator,
            run_id=run_id,
            score_id_factory=lambda variant_id, selected_split, example_id, trace_id: _stable_artifact_id(
                "score", run_id, variant_id, selected_split, example_id, trace_id
            ),
            scored_at_factory=self.clock,
            artifact_store=artifact_store,
        )

    def _run_after_manifest(
        self,
        *,
        snapshot: SnapshotT,
        dataset: EvalDataset,
        baseline_variant: VariantT,
        baseline_target: EvolutionTargetRef,
        run_id: str,
        report_id: str,
        created_at: str,
    ) -> EvolutionReport:
        baseline_constraint_id = _stable_artifact_id("constraint", run_id, "baseline")
        baseline_constraint = self.constraint_validator.validate_baseline(
            snapshot,
            report_id=baseline_constraint_id,
            created_at=self.clock(),
        )
        _validate_baseline_constraint_report(
            report=baseline_constraint,
            expected_report_id=baseline_constraint_id,
            baseline_target=baseline_target,
        )
        if self.artifact_store is not None:
            self.artifact_store.save_constraint_report(run_id, baseline_variant.variant_id, baseline_constraint)
        if not baseline_constraint.passed:
            return self._finish_report(
                dataset=dataset,
                report=EvolutionReport(
                    contract_type="evolution_report",
                    schema_version=CONTRACT_SCHEMA_VERSION,
                    report_id=report_id,
                    run_id=run_id,
                    baseline_target=baseline_target,
                    dataset_id=dataset.dataset_id,
                    dataset_version=dataset.dataset_version,
                    optimizer_name=self.mutation_engine.optimizer_name,
                    optimizer_version=self.mutation_engine.optimizer_version,
                    iterations_requested=self.policy.iterations,
                    iterations_completed=0,
                    baseline_constraint_report_id=baseline_constraint_id,
                    baseline_train=None,
                    baseline_val=None,
                    baseline_holdout=None,
                    iterations=(),
                    best_candidate_id=None,
                    best_candidate_target=None,
                    best_constraint_report_id=None,
                    best_train=None,
                    best_val=None,
                    best_holdout=None,
                    recommended_candidate_id=None,
                    recommendation=EvolutionRecommendation.BASELINE_INVALID.value,
                    val_improvement=None,
                    holdout_improvement=None,
                    created_at=created_at,
                    completed_at=self.clock(),
                )
            )
        baseline_train = self._evaluate(variant=baseline_variant, dataset=dataset, split="train", run_id=run_id, artifact_store=self.artifact_store)
        baseline_val = self._evaluate(variant=baseline_variant, dataset=dataset, split="val", run_id=run_id, artifact_store=self.artifact_store)
        current_variant: VariantT = baseline_variant
        current_train = baseline_train
        current_val = baseline_val
        parent_candidate: CandidateT | None = None
        best_variant: VariantT | None = None
        best_train: SplitEvaluation | None = None
        best_val: SplitEvaluation | None = None
        best_constraint_id: str | None = None
        iterations: list[EvolutionIteration] = []
        seen_candidate_ids: set[str] = set()
        no_improvement_rounds = 0
        for iteration_number in range(1, self.policy.iterations + 1):
            feedback = build_optimization_feedback(
                current_train,
                limit=self.policy.max_feedback_items,
            )
            try:
                candidate = self.mutation_engine.propose_candidate(
                    snapshot=snapshot,
                    parent_candidate=parent_candidate,
                    feedback=feedback,
                    iteration=iteration_number,
                    run_id=run_id,
                    created_at=self.clock(),
                )
                candidate_id, parent_id = _ensure_candidate_identity(
                    candidate,
                    expected_parent_id=None if parent_candidate is None else parent_candidate.candidate_id,
                    seen_ids=seen_candidate_ids,
                )
                candidate_variant = self.variant_factory.from_candidate(snapshot, candidate)
                _validate_candidate_variant_identity(
                    variant=candidate_variant,
                    candidate_id=candidate_id,
                    parent_candidate_id=parent_id,
                )
            except Exception as exc:
                if isinstance(exc, MutationContractError):
                    raise
                raise EvolutionPipelineError(f"mutation failed at iteration {iteration_number}") from exc
            candidate_target = candidate_variant.to_target_ref()
            if (
                candidate_target.target_type != baseline_target.target_type
                or candidate_target.target_id != baseline_target.target_id
            ):
                raise MutationContractError(
                    f"candidate {candidate_id!r}: variant target identity expected "
                    f"{baseline_target.target_type!r}/{baseline_target.target_id!r}; "
                    f"actual {candidate_target.target_type!r}/{candidate_target.target_id!r}"
                )
            constraint_id = _stable_artifact_id("constraint", run_id, candidate_id)
            constraint_report = self.constraint_validator.validate_candidate(
                snapshot,
                candidate,
                report_id=constraint_id,
                created_at=self.clock(),
            )
            _validate_candidate_constraint_report(
                report=constraint_report,
                expected_report_id=constraint_id,
                baseline_target=baseline_target,
                candidate_id=candidate_id,
            )
            if self.artifact_store is not None:
                self.artifact_store.save_target_contract(run_id, candidate_variant.variant_id, candidate)
                self.artifact_store.save_constraint_report(run_id, candidate_variant.variant_id, constraint_report)
            if not constraint_report.passed:
                iterations.append(
                    EvolutionIteration(
                        iteration=iteration_number,
                        candidate_id=candidate_id,
                        parent_candidate_id=parent_id,
                        candidate_target=candidate_target,
                        constraint_report_id=constraint_id,
                        status=EvolutionIterationStatus.CONSTRAINT_REJECTED.value,
                        train_evaluation=None,
                        val_evaluation=None,
                        promoted=False,
                        reason="candidate constraints failed",
                    )
                )
                no_improvement_rounds += 1
            else:
                candidate_train = self._evaluate(variant=candidate_variant, dataset=dataset, split="train", run_id=run_id, artifact_store=self.artifact_store)
                candidate_val = self._evaluate(variant=candidate_variant, dataset=dataset, split="val", run_id=run_id, artifact_store=self.artifact_store)
                if _is_better_variant(
                    candidate=candidate_variant,
                    candidate_train=candidate_train,
                    candidate_val=candidate_val,
                    current=best_variant,
                    current_train=best_train,
                    current_val=best_val,
                    policy=self.policy,
                ):
                    best_variant, best_train, best_val, best_constraint_id = (
                        candidate_variant, candidate_train, candidate_val, constraint_id
                    )
                promoted = _is_better_variant(
                    candidate=candidate_variant,
                    candidate_train=candidate_train,
                    candidate_val=candidate_val,
                    current=current_variant,
                    current_train=current_train,
                    current_val=current_val,
                    policy=self.policy,
                )
                if promoted:
                    current_variant, current_train, current_val = candidate_variant, candidate_train, candidate_val
                    parent_candidate = candidate
                    no_improvement_rounds = 0
                    status = EvolutionIterationStatus.PROMOTED.value
                    reason = "candidate selected by deterministic train/val ordering"
                else:
                    no_improvement_rounds += 1
                    status = EvolutionIterationStatus.NOT_PROMOTED.value
                    reason = "candidate did not outrank current promoted version"
                iterations.append(
                    EvolutionIteration(
                        iteration=iteration_number,
                        candidate_id=candidate_id,
                        parent_candidate_id=parent_id,
                        candidate_target=candidate_target,
                        constraint_report_id=constraint_id,
                        status=status,
                        train_evaluation=candidate_train,
                        val_evaluation=candidate_val,
                        promoted=promoted,
                        reason=reason,
                    )
                )
            if no_improvement_rounds >= self.policy.stop_after_no_improvement:
                break
        baseline_holdout = self._evaluate(variant=baseline_variant, dataset=dataset, split="holdout", run_id=run_id, artifact_store=self.artifact_store)
        best_holdout = None
        if best_variant is not None:
            best_holdout = self._evaluate(variant=best_variant, dataset=dataset, split="holdout", run_id=run_id, artifact_store=self.artifact_store)
        if best_variant is None:
            recommendation = EvolutionRecommendation.NO_VALID_CANDIDATE.value
            val_improvement = None
            holdout_improvement = None
            recommended_id = None
        else:
            val_improvement = round(best_val.mean_score - baseline_val.mean_score, 6)
            holdout_improvement = round(best_holdout.mean_score - baseline_holdout.mean_score, 6)
            critical_safe = self._critical_holdout_safe(
                baseline_holdout, best_holdout, self.policy.score_epsilon
            )
            if (
                val_improvement > self.policy.score_epsilon
                and holdout_improvement > self.policy.minimum_holdout_improvement
                and critical_safe
            ):
                recommendation = EvolutionRecommendation.IMPROVED.value
                recommended_id = best_variant.candidate_id
            else:
                recommendation = EvolutionRecommendation.NO_IMPROVEMENT.value
                recommended_id = None
        report = EvolutionReport(
            contract_type="evolution_report",
            schema_version=CONTRACT_SCHEMA_VERSION,
            report_id=report_id,
            run_id=run_id,
            baseline_target=baseline_target,
            dataset_id=dataset.dataset_id,
            dataset_version=dataset.dataset_version,
            optimizer_name=self.mutation_engine.optimizer_name,
            optimizer_version=self.mutation_engine.optimizer_version,
            iterations_requested=self.policy.iterations,
            iterations_completed=len(iterations),
            baseline_constraint_report_id=baseline_constraint_id,
            baseline_train=baseline_train,
            baseline_val=baseline_val,
            baseline_holdout=baseline_holdout,
            iterations=tuple(iterations),
            best_candidate_id=None if best_variant is None else best_variant.candidate_id,
            best_candidate_target=None if best_variant is None else best_variant.to_target_ref(),
            best_constraint_report_id=best_constraint_id,
            best_train=best_train,
            best_val=best_val,
            best_holdout=best_holdout,
            recommended_candidate_id=recommended_id,
            recommendation=recommendation,
            val_improvement=val_improvement,
            holdout_improvement=holdout_improvement,
            created_at=created_at,
            completed_at=self.clock(),
        )
        return self._finish_report(dataset=dataset, report=report)

    def _finish_report(self, *, dataset: EvalDataset, report: EvolutionReport) -> EvolutionReport:
        if self.artifact_store is not None:
            self.artifact_store.save_evolution_report(report)
            self.artifact_store.save_manifest(
                self._manifest(
                    run_id=report.run_id,
                    target=report.baseline_target,
                    dataset=dataset,
                    status=RunStatus.COMPLETED.value,
                    created_at=report.created_at,
                    completed_at=report.completed_at,
                )
            )
        return report

    @staticmethod
    def _critical_holdout_safe(
        baseline: SplitEvaluation,
        candidate: SplitEvaluation,
        score_epsilon: float,
    ) -> bool:
        baseline_cases = {case.example_id: case for case in baseline.cases}
        candidate_cases = {case.example_id: case for case in candidate.cases}
        for example_id, base_case in baseline_cases.items():
            if base_case.critical:
                candidate_case = candidate_cases.get(example_id)
                if candidate_case is None or candidate_case.overall_score < base_case.overall_score - score_epsilon:
                    return False
        return True
