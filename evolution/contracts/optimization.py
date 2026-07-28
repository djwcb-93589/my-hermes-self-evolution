"""通用优化反馈、分割汇总、迭代和报告合同。"""

from __future__ import annotations

from dataclasses import dataclass

from evolution.contracts.common import (
    ContractType,
    DatasetSplit,
    Difficulty,
    EvolutionIterationStatus,
    EvolutionRecommendation,
    ensure_bool,
    ensure_contract_header_values,
    ensure_enum_value,
    ensure_finite_float,
    ensure_int,
    ensure_non_empty_string,
    ensure_optional_non_empty_string,
    parse_timezone_datetime,
    ensure_score,
    ensure_string,
    ensure_timezone_datetime,
    reject_unknown_fields,
    require_fields,
    ensure_json_object,
)
from evolution.contracts.target import EvolutionTargetRef
from evolution.errors import InvalidContractFieldError


def _ensure_id(value: object, name: str, field: str) -> str:
    return ensure_non_empty_string(value, name, field)


@dataclass(frozen=True, slots=True)
class OptimizationFeedbackItem:
    """提供给 MutationEngine 的单条 train 反馈引用。"""

    example_id: str
    split: str
    trace_id: str
    score_id: str
    overall_score: float
    critical: bool
    feedback: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        name = "optimization_feedback_item"
        for field in ("example_id", "trace_id", "score_id", "feedback"):
            _ensure_id(getattr(self, field), name, field)
        ensure_enum_value(self.split, DatasetSplit, name, "split")
        if self.split != DatasetSplit.TRAIN.value:
            raise InvalidContractFieldError(
                f"{name}.split: expected 'train'; actual {self.split!r}"
            )
        ensure_score(self.overall_score, name, "overall_score")
        ensure_bool(self.critical, name, "critical")

    def to_dict(self) -> dict[str, object]:
        self._validate()
        return {
            "example_id": self.example_id,
            "split": self.split,
            "trace_id": self.trace_id,
            "score_id": self.score_id,
            "overall_score": self.overall_score,
            "critical": self.critical,
            "feedback": self.feedback,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "OptimizationFeedbackItem":
        name = "optimization_feedback_item"
        object_data = ensure_json_object(data, name)
        fields = (
            "example_id", "split", "trace_id", "score_id", "overall_score",
            "critical", "feedback",
        )
        require_fields(object_data, name, fields)
        reject_unknown_fields(object_data, name, fields)
        return cls(
            example_id=_ensure_id(object_data["example_id"], name, "example_id"),
            split=ensure_enum_value(object_data["split"], DatasetSplit, name, "split"),
            trace_id=_ensure_id(object_data["trace_id"], name, "trace_id"),
            score_id=_ensure_id(object_data["score_id"], name, "score_id"),
            overall_score=ensure_score(object_data["overall_score"], name, "overall_score"),
            critical=ensure_bool(object_data["critical"], name, "critical"),
            feedback=_ensure_id(object_data["feedback"], name, "feedback"),
        )


@dataclass(frozen=True, slots=True)
class CaseEvaluationRef:
    """将一个用例、Trace 和 Score 关联为通用汇总输入。"""

    example_id: str
    trace_id: str
    score_id: str
    trace_status: str
    overall_score: float
    category: str
    difficulty: str
    critical: bool
    feedback: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        name = "case_evaluation_ref"
        for field in ("example_id", "trace_id", "score_id", "category", "feedback"):
            _ensure_id(getattr(self, field), name, field)
        if self.trace_status not in {"completed", "failed", "cancelled"}:
            raise InvalidContractFieldError(
                f"{name}.trace_status: expected completed, failed, or cancelled; "
                f"actual {self.trace_status!r}"
            )
        ensure_score(self.overall_score, name, "overall_score")
        ensure_enum_value(self.difficulty, Difficulty, name, "difficulty")
        ensure_bool(self.critical, name, "critical")

    def to_dict(self) -> dict[str, object]:
        self._validate()
        return {
            "example_id": self.example_id,
            "trace_id": self.trace_id,
            "score_id": self.score_id,
            "trace_status": self.trace_status,
            "overall_score": self.overall_score,
            "category": self.category,
            "difficulty": self.difficulty,
            "critical": self.critical,
            "feedback": self.feedback,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "CaseEvaluationRef":
        name = "case_evaluation_ref"
        object_data = ensure_json_object(data, name)
        fields = (
            "example_id", "trace_id", "score_id", "trace_status", "overall_score",
            "category", "difficulty", "critical", "feedback",
        )
        require_fields(object_data, name, fields)
        reject_unknown_fields(object_data, name, fields)
        return cls(
            example_id=_ensure_id(object_data["example_id"], name, "example_id"),
            trace_id=_ensure_id(object_data["trace_id"], name, "trace_id"),
            score_id=_ensure_id(object_data["score_id"], name, "score_id"),
            trace_status=_ensure_id(object_data["trace_status"], name, "trace_status"),
            overall_score=ensure_score(object_data["overall_score"], name, "overall_score"),
            category=_ensure_id(object_data["category"], name, "category"),
            difficulty=ensure_enum_value(object_data["difficulty"], Difficulty, name, "difficulty"),
            critical=ensure_bool(object_data["critical"], name, "critical"),
            feedback=_ensure_id(object_data["feedback"], name, "feedback"),
        )


@dataclass(frozen=True, slots=True)
class SplitEvaluation:
    """由用例引用自动计算出的一个数据集分割汇总。"""

    split: str
    cases: tuple[CaseEvaluationRef, ...]
    mean_score: float
    min_score: float
    max_score: float
    completed_count: int
    failed_count: int
    cancelled_count: int

    def __post_init__(self) -> None:
        self._validate()

    @classmethod
    def from_cases(
        cls,
        *,
        split: str,
        cases: tuple[CaseEvaluationRef, ...],
    ) -> "SplitEvaluation":
        name = "split_evaluation"
        ensure_enum_value(split, DatasetSplit, name, "split")
        if not isinstance(cases, tuple) or not cases:
            raise InvalidContractFieldError(
                f"{name}.cases: expected a non-empty tuple; actual {cases!r}"
            )
        for index, case in enumerate(cases):
            if not isinstance(case, CaseEvaluationRef):
                raise InvalidContractFieldError(
                    f"{name}.cases[{index}]: expected CaseEvaluationRef; actual {case!r}"
                )
        scores = [case.overall_score for case in cases]
        return cls(
            split=split,
            cases=cases,
            mean_score=round(sum(scores) / len(scores), 6),
            min_score=round(min(scores), 6),
            max_score=round(max(scores), 6),
            completed_count=sum(case.trace_status == "completed" for case in cases),
            failed_count=sum(case.trace_status == "failed" for case in cases),
            cancelled_count=sum(case.trace_status == "cancelled" for case in cases),
        )

    def _validate(self) -> None:
        name = "split_evaluation"
        ensure_enum_value(self.split, DatasetSplit, name, "split")
        if not isinstance(self.cases, tuple) or not self.cases:
            raise InvalidContractFieldError(
                f"{name}.cases: expected a non-empty tuple; actual {self.cases!r}"
            )
        for index, case in enumerate(self.cases):
            if not isinstance(case, CaseEvaluationRef):
                raise InvalidContractFieldError(
                    f"{name}.cases[{index}]: expected CaseEvaluationRef; actual {case!r}"
                )
        for field in ("example_id", "trace_id", "score_id"):
            values = [getattr(case, field) for case in self.cases]
            if len(set(values)) != len(values):
                raise InvalidContractFieldError(
                    f"{name}.cases: expected unique {field} values; actual duplicates exist"
                )
        for field in ("mean_score", "min_score", "max_score"):
            ensure_score(getattr(self, field), name, field)
        for field in ("completed_count", "failed_count", "cancelled_count"):
            ensure_int(getattr(self, field), name, field, minimum=0)
        scores = [case.overall_score for case in self.cases]
        expected_values = {
            "mean_score": round(sum(scores) / len(scores), 6),
            "min_score": round(min(scores), 6),
            "max_score": round(max(scores), 6),
            "completed_count": sum(case.trace_status == "completed" for case in self.cases),
            "failed_count": sum(case.trace_status == "failed" for case in self.cases),
            "cancelled_count": sum(case.trace_status == "cancelled" for case in self.cases),
        }
        for field, expected in expected_values.items():
            if getattr(self, field) != expected:
                raise InvalidContractFieldError(
                    f"{name}.{field}: expected value calculated from cases; "
                    f"expected {expected!r}; actual {getattr(self, field)!r}"
                )
        if (
            self.completed_count + self.failed_count + self.cancelled_count
            != len(self.cases)
        ):
            raise InvalidContractFieldError(
                f"{name}: status counts must equal the number of cases"
            )
        if not self.min_score <= self.mean_score <= self.max_score:
            raise InvalidContractFieldError(
                f"{name}: expected min_score <= mean_score <= max_score"
            )

    def to_dict(self) -> dict[str, object]:
        self._validate()
        return {
            "split": self.split,
            "cases": [case.to_dict() for case in self.cases],
            "mean_score": self.mean_score,
            "min_score": self.min_score,
            "max_score": self.max_score,
            "completed_count": self.completed_count,
            "failed_count": self.failed_count,
            "cancelled_count": self.cancelled_count,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "SplitEvaluation":
        name = "split_evaluation"
        object_data = ensure_json_object(data, name)
        fields = (
            "split", "cases", "mean_score", "min_score", "max_score",
            "completed_count", "failed_count", "cancelled_count",
        )
        require_fields(object_data, name, fields)
        reject_unknown_fields(object_data, name, fields)
        raw_cases = object_data["cases"]
        if not isinstance(raw_cases, list):
            raise InvalidContractFieldError(f"{name}.cases: expected a JSON array")
        cases: list[CaseEvaluationRef] = []
        for raw_case in raw_cases:
            if not isinstance(raw_case, dict):
                raise InvalidContractFieldError(f"{name}.cases: expected JSON objects")
            cases.append(CaseEvaluationRef.from_dict(raw_case))
        return cls(
            split=ensure_enum_value(object_data["split"], DatasetSplit, name, "split"),
            cases=tuple(cases),
            mean_score=ensure_score(object_data["mean_score"], name, "mean_score"),
            min_score=ensure_score(object_data["min_score"], name, "min_score"),
            max_score=ensure_score(object_data["max_score"], name, "max_score"),
            completed_count=ensure_int(object_data["completed_count"], name, "completed_count"),
            failed_count=ensure_int(object_data["failed_count"], name, "failed_count"),
            cancelled_count=ensure_int(object_data["cancelled_count"], name, "cancelled_count"),
        )


@dataclass(frozen=True, slots=True)
class EvolutionIteration:
    """记录一轮候选约束、评估和晋级结果。"""

    iteration: int
    candidate_id: str
    parent_candidate_id: str | None
    candidate_target: EvolutionTargetRef
    constraint_report_id: str
    status: str
    train_evaluation: SplitEvaluation | None
    val_evaluation: SplitEvaluation | None
    promoted: bool
    reason: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        name = "evolution_iteration"
        ensure_int(self.iteration, name, "iteration", minimum=1)
        for field in ("candidate_id", "constraint_report_id", "reason"):
            _ensure_id(getattr(self, field), name, field)
        ensure_optional_non_empty_string(self.parent_candidate_id, name, "parent_candidate_id")
        if not isinstance(self.candidate_target, EvolutionTargetRef):
            raise InvalidContractFieldError(f"{name}.candidate_target: expected EvolutionTargetRef")
        self.candidate_target.to_dict()
        status = ensure_enum_value(self.status, EvolutionIterationStatus, name, "status")
        ensure_bool(self.promoted, name, "promoted")
        if status == EvolutionIterationStatus.CONSTRAINT_REJECTED.value:
            if self.train_evaluation is not None or self.val_evaluation is not None or self.promoted:
                raise InvalidContractFieldError(
                    f"{name}: constraint_rejected requires no evaluations and promoted=False"
                )
        elif status == EvolutionIterationStatus.PROMOTED.value:
            if self.train_evaluation is None or self.val_evaluation is None or not self.promoted:
                raise InvalidContractFieldError(
                    f"{name}: promoted requires train/val evaluations and promoted=True"
                )
        else:
            if self.train_evaluation is None or self.val_evaluation is None or self.promoted:
                raise InvalidContractFieldError(
                    f"{name}: not_promoted requires train/val evaluations and promoted=False"
                )
        for field in ("train_evaluation", "val_evaluation"):
            value = getattr(self, field)
            if value is not None and not isinstance(value, SplitEvaluation):
                raise InvalidContractFieldError(f"{name}.{field}: expected SplitEvaluation or None")
        if self.train_evaluation is not None and self.train_evaluation.split != DatasetSplit.TRAIN.value:
            raise InvalidContractFieldError(f"{name}.train_evaluation.split: expected 'train'")
        if self.val_evaluation is not None and self.val_evaluation.split != DatasetSplit.VAL.value:
            raise InvalidContractFieldError(f"{name}.val_evaluation.split: expected 'val'")

    def to_dict(self) -> dict[str, object]:
        self._validate()
        return {
            "iteration": self.iteration,
            "candidate_id": self.candidate_id,
            "parent_candidate_id": self.parent_candidate_id,
            "candidate_target": self.candidate_target.to_dict(),
            "constraint_report_id": self.constraint_report_id,
            "status": self.status,
            "train_evaluation": None if self.train_evaluation is None else self.train_evaluation.to_dict(),
            "val_evaluation": None if self.val_evaluation is None else self.val_evaluation.to_dict(),
            "promoted": self.promoted,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvolutionIteration":
        name = "evolution_iteration"
        object_data = ensure_json_object(data, name)
        fields = (
            "iteration", "candidate_id", "parent_candidate_id", "candidate_target",
            "constraint_report_id", "status", "train_evaluation", "val_evaluation",
            "promoted", "reason",
        )
        require_fields(object_data, name, fields)
        reject_unknown_fields(object_data, name, fields)
        raw_target = object_data["candidate_target"]
        if not isinstance(raw_target, dict):
            raise InvalidContractFieldError(f"{name}.candidate_target: expected a JSON object")

        def decode_split(field: str) -> SplitEvaluation | None:
            raw = object_data[field]
            if raw is None:
                return None
            if not isinstance(raw, dict):
                raise InvalidContractFieldError(f"{name}.{field}: expected a JSON object or None")
            return SplitEvaluation.from_dict(raw)

        return cls(
            iteration=ensure_int(object_data["iteration"], name, "iteration", minimum=1),
            candidate_id=_ensure_id(object_data["candidate_id"], name, "candidate_id"),
            parent_candidate_id=ensure_optional_non_empty_string(
                object_data["parent_candidate_id"], name, "parent_candidate_id"
            ),
            candidate_target=EvolutionTargetRef.from_dict(raw_target),
            constraint_report_id=_ensure_id(object_data["constraint_report_id"], name, "constraint_report_id"),
            status=ensure_enum_value(object_data["status"], EvolutionIterationStatus, name, "status"),
            train_evaluation=decode_split("train_evaluation"),
            val_evaluation=decode_split("val_evaluation"),
            promoted=ensure_bool(object_data["promoted"], name, "promoted"),
            reason=_ensure_id(object_data["reason"], name, "reason"),
        )


@dataclass(frozen=True, slots=True)
class EvolutionReport:
    """记录一次通用离线优化编排的完整结果。"""

    contract_type: str
    schema_version: str
    report_id: str
    run_id: str
    baseline_target: EvolutionTargetRef
    dataset_id: str
    dataset_version: str
    optimizer_name: str
    optimizer_version: str
    iterations_requested: int
    iterations_completed: int
    baseline_constraint_report_id: str
    baseline_train: SplitEvaluation | None
    baseline_val: SplitEvaluation | None
    baseline_holdout: SplitEvaluation | None
    iterations: tuple[EvolutionIteration, ...]
    best_candidate_id: str | None
    best_candidate_target: EvolutionTargetRef | None
    best_constraint_report_id: str | None
    best_train: SplitEvaluation | None
    best_val: SplitEvaluation | None
    best_holdout: SplitEvaluation | None
    recommended_candidate_id: str | None
    recommendation: str
    val_improvement: float | None
    holdout_improvement: float | None
    created_at: str
    completed_at: str

    def __post_init__(self) -> None:
        self._validate()

    def _validate(self) -> None:
        name = "evolution_report"
        ensure_contract_header_values(name, self.contract_type, self.schema_version, ContractType.EVOLUTION_REPORT)
        for field in (
            "report_id", "run_id", "dataset_id", "dataset_version", "optimizer_name",
            "optimizer_version", "baseline_constraint_report_id",
        ):
            _ensure_id(getattr(self, field), name, field)
        if not isinstance(self.baseline_target, EvolutionTargetRef):
            raise InvalidContractFieldError(f"{name}.baseline_target: expected EvolutionTargetRef")
        self.baseline_target.to_dict()
        ensure_int(self.iterations_requested, name, "iterations_requested", minimum=0)
        ensure_int(self.iterations_completed, name, "iterations_completed", minimum=0)
        if self.iterations_completed != len(self.iterations):
            raise InvalidContractFieldError(f"{name}.iterations_completed: expected len(iterations)")
        if self.iterations_completed > self.iterations_requested:
            raise InvalidContractFieldError(f"{name}.iterations_completed: cannot exceed iterations_requested")
        if not isinstance(self.iterations, tuple):
            raise InvalidContractFieldError(f"{name}.iterations: expected tuple")
        for index, iteration in enumerate(self.iterations, start=1):
            if not isinstance(iteration, EvolutionIteration):
                raise InvalidContractFieldError(f"{name}.iterations[{index - 1}]: expected EvolutionIteration")
            if iteration.iteration != index:
                raise InvalidContractFieldError(f"{name}.iterations[{index - 1}].iteration: expected {index}")
            if (
                iteration.candidate_target.target_type != self.baseline_target.target_type
                or iteration.candidate_target.target_id != self.baseline_target.target_id
            ):
                raise InvalidContractFieldError(
                    f"{name}.iterations[{index - 1}].candidate_target: expected the "
                    "baseline target identity; actual "
                    f"{iteration.candidate_target.target_type!r}/"
                    f"{iteration.candidate_target.target_id!r}"
                )
        candidate_ids = [iteration.candidate_id for iteration in self.iterations]
        if len(set(candidate_ids)) != len(candidate_ids):
            raise InvalidContractFieldError(f"{name}.iterations: candidate IDs must be unique")
        if self.best_candidate_id is not None and self.best_candidate_id not in candidate_ids:
            raise InvalidContractFieldError(
                f"{name}.best_candidate_id: expected an ID from iterations; "
                f"actual {self.best_candidate_id!r}"
            )
        for field in (
            "baseline_train", "baseline_val", "baseline_holdout", "best_train",
            "best_val", "best_holdout",
        ):
            value = getattr(self, field)
            if value is not None and not isinstance(value, SplitEvaluation):
                raise InvalidContractFieldError(f"{name}.{field}: expected SplitEvaluation or None")
        expected_split_fields = {
            "baseline_train": DatasetSplit.TRAIN.value,
            "baseline_val": DatasetSplit.VAL.value,
            "baseline_holdout": DatasetSplit.HOLDOUT.value,
            "best_train": DatasetSplit.TRAIN.value,
            "best_val": DatasetSplit.VAL.value,
            "best_holdout": DatasetSplit.HOLDOUT.value,
        }
        for field, expected_split in expected_split_fields.items():
            value = getattr(self, field)
            if value is not None and value.split != expected_split:
                raise InvalidContractFieldError(f"{name}.{field}.split: expected {expected_split!r}")
        for field in ("baseline_val", "best_val"):
            value = getattr(self, field)
            if value is not None:
                ensure_score(value.mean_score, name, f"{field}.mean_score")
                ensure_score(value.min_score, name, f"{field}.min_score")
                ensure_score(value.max_score, name, f"{field}.max_score")
        for field in ("baseline_holdout", "best_holdout"):
            value = getattr(self, field)
            if value is not None:
                ensure_score(value.mean_score, name, f"{field}.mean_score")
                ensure_score(value.min_score, name, f"{field}.min_score")
                ensure_score(value.max_score, name, f"{field}.max_score")
        if self.best_candidate_target is not None and not isinstance(self.best_candidate_target, EvolutionTargetRef):
            raise InvalidContractFieldError(f"{name}.best_candidate_target: expected EvolutionTargetRef or None")
        if self.best_candidate_target is not None:
            self.best_candidate_target.to_dict()
            if (
                self.best_candidate_target.target_type != self.baseline_target.target_type
                or self.best_candidate_target.target_id != self.baseline_target.target_id
            ):
                raise InvalidContractFieldError(
                    f"{name}.best_candidate_target: expected the baseline target identity; "
                    f"actual {self.best_candidate_target.target_type!r}/"
                    f"{self.best_candidate_target.target_id!r}"
                )
        ensure_optional_non_empty_string(self.best_candidate_id, name, "best_candidate_id")
        ensure_optional_non_empty_string(self.best_constraint_report_id, name, "best_constraint_report_id")
        ensure_optional_non_empty_string(self.recommended_candidate_id, name, "recommended_candidate_id")
        if (
            self.recommended_candidate_id is not None
            and self.recommended_candidate_id not in candidate_ids
        ):
            raise InvalidContractFieldError(
                f"{name}.recommended_candidate_id: expected an ID from iterations; "
                f"actual {self.recommended_candidate_id!r}"
            )
        recommendation = ensure_enum_value(self.recommendation, EvolutionRecommendation, name, "recommendation")
        for field in ("val_improvement", "holdout_improvement"):
            value = getattr(self, field)
            if value is not None:
                ensure_finite_float(value, name, field)
        ensure_timezone_datetime(self.created_at, name, "created_at")
        ensure_timezone_datetime(self.completed_at, name, "completed_at")
        if parse_timezone_datetime(self.completed_at, name, "completed_at") < parse_timezone_datetime(self.created_at, name, "created_at"):
            raise InvalidContractFieldError(f"{name}.completed_at: expected not earlier than created_at")
        if self.baseline_val is not None and self.best_val is not None and self.val_improvement is not None:
            expected_val_improvement = round(
                self.best_val.mean_score - self.baseline_val.mean_score,
                6,
            )
            if self.val_improvement != expected_val_improvement:
                raise InvalidContractFieldError(
                    f"{name}.val_improvement: expected {expected_val_improvement!r}; "
                    f"actual {self.val_improvement!r}"
                )
        if (
            self.baseline_holdout is not None
            and self.best_holdout is not None
            and self.holdout_improvement is not None
        ):
            expected_holdout_improvement = round(
                self.best_holdout.mean_score - self.baseline_holdout.mean_score,
                6,
            )
            if self.holdout_improvement != expected_holdout_improvement:
                raise InvalidContractFieldError(
                    f"{name}.holdout_improvement: expected {expected_holdout_improvement!r}; "
                    f"actual {self.holdout_improvement!r}"
                )
        if recommendation == EvolutionRecommendation.BASELINE_INVALID.value:
            if any(value is not None for value in (self.baseline_train, self.baseline_val, self.baseline_holdout)):
                raise InvalidContractFieldError(f"{name}: baseline_invalid requires empty baseline evaluations")
            if self.iterations != () or self.iterations_completed != 0 or any(
                value is not None
                for value in (
                    self.best_candidate_id,
                    self.best_candidate_target,
                    self.best_constraint_report_id,
                    self.best_train,
                    self.best_val,
                    self.best_holdout,
                    self.recommended_candidate_id,
                )
            ):
                raise InvalidContractFieldError(f"{name}: baseline_invalid requires no iterations or candidates")
            if self.val_improvement is not None or self.holdout_improvement is not None:
                raise InvalidContractFieldError(f"{name}: baseline_invalid requires no improvements")
        elif recommendation == EvolutionRecommendation.NO_VALID_CANDIDATE.value:
            if any(value is None for value in (self.baseline_train, self.baseline_val, self.baseline_holdout)):
                raise InvalidContractFieldError(f"{name}: no_valid_candidate requires all baseline evaluations")
            if any(
                value is not None
                for value in (
                    self.best_candidate_id,
                    self.best_candidate_target,
                    self.best_constraint_report_id,
                    self.best_train,
                    self.best_val,
                    self.best_holdout,
                    self.recommended_candidate_id,
                    self.val_improvement,
                    self.holdout_improvement,
                )
            ):
                raise InvalidContractFieldError(f"{name}: no_valid_candidate cannot select a candidate")
            if any(
                iteration.status != EvolutionIterationStatus.CONSTRAINT_REJECTED.value
                or iteration.promoted
                or iteration.train_evaluation is not None
                or iteration.val_evaluation is not None
                for iteration in self.iterations
            ):
                raise InvalidContractFieldError(
                    f"{name}: no_valid_candidate requires only rejected iterations"
                )
        else:
            if any(value is None for value in (self.baseline_train, self.baseline_val, self.baseline_holdout)):
                raise InvalidContractFieldError(f"{name}: candidate recommendation requires all baseline evaluations")
            if any(value is None for value in (self.best_candidate_id, self.best_candidate_target, self.best_constraint_report_id, self.best_train, self.best_val, self.best_holdout)):
                raise InvalidContractFieldError(f"{name}: selected recommendation requires a complete best candidate")
            if self.val_improvement is None or self.holdout_improvement is None:
                raise InvalidContractFieldError(f"{name}: selected recommendation requires improvements")
            best_iterations = [
                iteration
                for iteration in self.iterations
                if iteration.candidate_id == self.best_candidate_id
            ]
            if len(best_iterations) != 1:
                raise InvalidContractFieldError(
                    f"{name}: best_candidate_id must match exactly one iteration"
                )
            best_iteration = best_iterations[0]
            if best_iteration.status == EvolutionIterationStatus.CONSTRAINT_REJECTED.value:
                raise InvalidContractFieldError(
                    f"{name}: best candidate iteration must have train/val evaluation"
                )
            if (
                best_iteration.candidate_target != self.best_candidate_target
                or best_iteration.constraint_report_id != self.best_constraint_report_id
                or best_iteration.train_evaluation != self.best_train
                or best_iteration.val_evaluation != self.best_val
            ):
                raise InvalidContractFieldError(
                    f"{name}: best candidate fields must match its iteration"
                )
            if recommendation == EvolutionRecommendation.IMPROVED.value:
                if self.recommended_candidate_id != self.best_candidate_id or self.val_improvement <= 0 or self.holdout_improvement <= 0:
                    raise InvalidContractFieldError(f"{name}: improved requires recommended best candidate and positive improvements")
            else:
                if self.recommended_candidate_id is not None:
                    raise InvalidContractFieldError(f"{name}: no_improvement cannot recommend a candidate")

    def to_dict(self) -> dict[str, object]:
        self._validate()
        return {
            "contract_type": self.contract_type,
            "schema_version": self.schema_version,
            "report_id": self.report_id,
            "run_id": self.run_id,
            "baseline_target": self.baseline_target.to_dict(),
            "dataset_id": self.dataset_id,
            "dataset_version": self.dataset_version,
            "optimizer_name": self.optimizer_name,
            "optimizer_version": self.optimizer_version,
            "iterations_requested": self.iterations_requested,
            "iterations_completed": self.iterations_completed,
            "baseline_constraint_report_id": self.baseline_constraint_report_id,
            "baseline_train": None if self.baseline_train is None else self.baseline_train.to_dict(),
            "baseline_val": None if self.baseline_val is None else self.baseline_val.to_dict(),
            "baseline_holdout": None if self.baseline_holdout is None else self.baseline_holdout.to_dict(),
            "iterations": [iteration.to_dict() for iteration in self.iterations],
            "best_candidate_id": self.best_candidate_id,
            "best_candidate_target": None if self.best_candidate_target is None else self.best_candidate_target.to_dict(),
            "best_constraint_report_id": self.best_constraint_report_id,
            "best_train": None if self.best_train is None else self.best_train.to_dict(),
            "best_val": None if self.best_val is None else self.best_val.to_dict(),
            "best_holdout": None if self.best_holdout is None else self.best_holdout.to_dict(),
            "recommended_candidate_id": self.recommended_candidate_id,
            "recommendation": self.recommendation,
            "val_improvement": self.val_improvement,
            "holdout_improvement": self.holdout_improvement,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "EvolutionReport":
        name = "evolution_report"
        fields = (
            "contract_type", "schema_version", "report_id", "run_id", "baseline_target",
            "dataset_id", "dataset_version", "optimizer_name", "optimizer_version",
            "iterations_requested", "iterations_completed", "baseline_constraint_report_id",
            "baseline_train", "baseline_val", "baseline_holdout", "iterations",
            "best_candidate_id", "best_candidate_target", "best_constraint_report_id",
            "best_train", "best_val", "best_holdout", "recommended_candidate_id",
            "recommendation", "val_improvement", "holdout_improvement", "created_at", "completed_at",
        )
        object_data = ensure_json_object(data, name)
        require_fields(object_data, name, fields)
        reject_unknown_fields(object_data, name, fields)
        ensure_contract_header_values(name, object_data["contract_type"], object_data["schema_version"], ContractType.EVOLUTION_REPORT)
        raw_target = object_data["baseline_target"]
        if not isinstance(raw_target, dict):
            raise InvalidContractFieldError(f"{name}.baseline_target: expected a JSON object")
        raw_iterations = object_data["iterations"]
        if not isinstance(raw_iterations, list):
            raise InvalidContractFieldError(f"{name}.iterations: expected a JSON array")

        def decode_optional(field: str) -> SplitEvaluation | None:
            raw = object_data[field]
            if raw is None:
                return None
            if not isinstance(raw, dict):
                raise InvalidContractFieldError(f"{name}.{field}: expected object or None")
            return SplitEvaluation.from_dict(raw)

        def decode_target(field: str) -> EvolutionTargetRef | None:
            raw = object_data[field]
            if raw is None:
                return None
            if not isinstance(raw, dict):
                raise InvalidContractFieldError(f"{name}.{field}: expected object or None")
            return EvolutionTargetRef.from_dict(raw)

        iterations: list[EvolutionIteration] = []
        for raw_iteration in raw_iterations:
            if not isinstance(raw_iteration, dict):
                raise InvalidContractFieldError(f"{name}.iterations: expected JSON objects")
            iterations.append(EvolutionIteration.from_dict(raw_iteration))
        return cls(
            contract_type=ensure_string(object_data["contract_type"], name, "contract_type"),
            schema_version=ensure_string(object_data["schema_version"], name, "schema_version"),
            report_id=_ensure_id(object_data["report_id"], name, "report_id"),
            run_id=_ensure_id(object_data["run_id"], name, "run_id"),
            baseline_target=EvolutionTargetRef.from_dict(raw_target),
            dataset_id=_ensure_id(object_data["dataset_id"], name, "dataset_id"),
            dataset_version=_ensure_id(object_data["dataset_version"], name, "dataset_version"),
            optimizer_name=_ensure_id(object_data["optimizer_name"], name, "optimizer_name"),
            optimizer_version=_ensure_id(object_data["optimizer_version"], name, "optimizer_version"),
            iterations_requested=ensure_int(object_data["iterations_requested"], name, "iterations_requested"),
            iterations_completed=ensure_int(object_data["iterations_completed"], name, "iterations_completed"),
            baseline_constraint_report_id=_ensure_id(object_data["baseline_constraint_report_id"], name, "baseline_constraint_report_id"),
            baseline_train=decode_optional("baseline_train"),
            baseline_val=decode_optional("baseline_val"),
            baseline_holdout=decode_optional("baseline_holdout"),
            iterations=tuple(iterations),
            best_candidate_id=ensure_optional_non_empty_string(object_data["best_candidate_id"], name, "best_candidate_id"),
            best_candidate_target=decode_target("best_candidate_target"),
            best_constraint_report_id=ensure_optional_non_empty_string(object_data["best_constraint_report_id"], name, "best_constraint_report_id"),
            best_train=decode_optional("best_train"),
            best_val=decode_optional("best_val"),
            best_holdout=decode_optional("best_holdout"),
            recommended_candidate_id=ensure_optional_non_empty_string(object_data["recommended_candidate_id"], name, "recommended_candidate_id"),
            recommendation=ensure_enum_value(object_data["recommendation"], EvolutionRecommendation, name, "recommendation"),
            val_improvement=None if object_data["val_improvement"] is None else ensure_finite_float(object_data["val_improvement"], name, "val_improvement"),
            holdout_improvement=None if object_data["holdout_improvement"] is None else ensure_finite_float(object_data["holdout_improvement"], name, "holdout_improvement"),
            created_at=ensure_timezone_datetime(object_data["created_at"], name, "created_at"),
            completed_at=ensure_timezone_datetime(object_data["completed_at"], name, "completed_at"),
        )
