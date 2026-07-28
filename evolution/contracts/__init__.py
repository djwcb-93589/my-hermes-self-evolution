"""Public contract types for the MyHermes self-evolution boundary."""

from evolution.contracts.artifact import SkillSnapshot
from evolution.contracts.candidate import SkillCandidate
from evolution.contracts.common import (
    CONTRACT_SCHEMA_VERSION,
    ArtifactType,
    ContractType,
    DatasetSource,
    Difficulty,
    FrozenJSONValue,
    RunStatus,
    SkillManagedBy,
    SkillSource,
    TraceEventType,
)
from evolution.contracts.dataset import EvalExample
from evolution.contracts.run import EvolutionRunManifest
from evolution.contracts.trace import EvaluationTrace, TraceEvent

__all__ = [
    "CONTRACT_SCHEMA_VERSION",
    "ArtifactType",
    "ContractType",
    "DatasetSource",
    "Difficulty",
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
