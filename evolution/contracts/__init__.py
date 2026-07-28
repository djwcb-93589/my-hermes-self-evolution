"""MyHermes 自进化边界的公共合同类型。"""

from evolution.contracts.artifact import SkillSnapshot
from evolution.contracts.candidate import SkillCandidate
from evolution.contracts.constraint import ConstraintCheck, ConstraintReport
from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    ContractType,
    DatasetSource,
    DatasetSplit,
    Difficulty,
    EvolutionIterationStatus,
    EvolutionRecommendation,
    EvolutionTargetType,
    FrozenJSONValue,
    RunStatus,
    SkillManagedBy,
    SkillSource,
    TraceEventType,
    VariantKind,
)
from evolution.contracts.dataset import EvalExample
from evolution.contracts.dataset import EvalDataset
from evolution.contracts.run import EvolutionRunManifest
from evolution.contracts.score import EvaluationScore
from evolution.contracts.optimization import (
    CaseEvaluationRef,
    EvolutionIteration,
    EvolutionReport,
    OptimizationFeedbackItem,
    SplitEvaluation,
)
from evolution.contracts.target import EvolutionTargetRef
from evolution.contracts.trace import EvaluationTrace, TraceEvent

__all__ = [
    "CONTRACT_SCHEMA_VERSION",
    "ContractType",
    "DatasetSource",
    "DatasetSplit",
    "Difficulty",
    "VariantKind",
    "EvolutionIterationStatus",
    "EvolutionRecommendation",
    "EvolutionTargetType",
    "EvolutionTargetRef",
    "SkillSource",
    "SkillManagedBy",
    "FrozenJSONValue",
    "RunStatus",
    "TraceEventType",
    "SkillSnapshot",
    "EvalExample",
    "EvalDataset",
    "EvaluationScore",
    "ConstraintCheck",
    "ConstraintReport",
    "OptimizationFeedbackItem",
    "CaseEvaluationRef",
    "SplitEvaluation",
    "EvolutionIteration",
    "EvolutionReport",
    "TraceEvent",
    "EvaluationTrace",
    "SkillCandidate",
    "EvolutionRunManifest",
]
