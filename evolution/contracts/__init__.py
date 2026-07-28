"""MyHermes 自进化边界的公共合同类型。"""

from evolution.contracts.artifact import SkillSnapshot
from evolution.contracts.candidate import SkillCandidate
from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    ContractType,
    DatasetSource,
    Difficulty,
    EvolutionTargetType,
    FrozenJSONValue,
    RunStatus,
    SkillManagedBy,
    SkillSource,
    TraceEventType,
)
from evolution.contracts.dataset import EvalExample
from evolution.contracts.run import EvolutionRunManifest
from evolution.contracts.target import EvolutionTargetRef
from evolution.contracts.trace import EvaluationTrace, TraceEvent

__all__ = [
    "CONTRACT_SCHEMA_VERSION",
    "ContractType",
    "DatasetSource",
    "Difficulty",
    "EvolutionTargetType",
    "EvolutionTargetRef",
    "SkillSource",
    "SkillManagedBy",
    "FrozenJSONValue",
    "RunStatus",
    "TraceEventType",
    "SkillSnapshot",
    "EvalExample",
    "TraceEvent",
    "EvaluationTrace",
    "SkillCandidate",
    "EvolutionRunManifest",
]
