"""离线评估和约束校验的生产无关基础能力。"""

from evolution.core.constraints import SkillConstraintPolicy, SkillConstraintValidator
from evolution.core.dataset_builder import (
    build_eval_dataset,
    load_golden_examples,
    load_golden_examples_from_directory,
)
from evolution.core.evaluation import evaluate_variant_split
from evolution.core.fitness import FitnessEvaluator, HeuristicFitnessEvaluator
from evolution.core.optimization import (
    EvolutionPipeline,
    EvolutionPolicy,
    build_optimization_feedback,
)
from evolution.core.run_store import EvolutionArtifactStore, FileSystemEvolutionArtifactStore
from evolution.core.variant import CandidateIdentity, EvaluationVariant, VariantFactory
from evolution.protocols import EvaluationRunner, MutationEngine

__all__ = [
    "build_eval_dataset",
    "load_golden_examples",
    "load_golden_examples_from_directory",
    "FitnessEvaluator",
    "HeuristicFitnessEvaluator",
    "SkillConstraintPolicy",
    "SkillConstraintValidator",
    "EvaluationVariant",
    "CandidateIdentity",
    "VariantFactory",
    "EvolutionPolicy",
    "EvolutionPipeline",
    "build_optimization_feedback",
    "evaluate_variant_split",
    "EvolutionArtifactStore",
    "FileSystemEvolutionArtifactStore",
    "EvaluationRunner",
    "MutationEngine",
]
