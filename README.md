# MyHermes Self-Evolution

This is an independent P1 foundation repository for offline, governed evolution of MyHermes targets. The public run, trace, dataset, score, and constraint-report pipeline is generic, while each target keeps its own snapshot, candidate, governance, and application semantics.

## P0-C implemented

- Exact contract schema version `2.0`.
- Generic `EvolutionTargetType` and `EvolutionTargetRef` for target identity and two version hashes.
- Generic `EvolutionRunManifest` and `EvaluationTrace` that carry an embedded target reference.
- Generic `SnapshotSource`, `EvaluationRunner`, and `CandidateApplier` Protocol boundaries with Skill-specific subprotocols.
- Skill-specific `SkillSnapshot` and `SkillCandidate` remain responsible for Skill text, governance revisions, and Skill application data.
- Explicit `to_dict()` / `from_dict()` conversion with strict nested-object validation.
- Deeply immutable JSON payloads, errors, and token usage.
- UTF-8 JSON persistence with stable formatting and same-directory atomic replacement.
- Eight schema `2.0` JSON examples in `examples/`, plus four P1 golden examples in `examples/p1/`.
- A standard-library-only contract validation CLI.

The currently implemented evolution target is `skill`. `tool_description`, `system_prompt_section`, and `tool_implementation` are reserved target types only; their optimization behavior and target-specific contracts are not implemented.

Model calls, real AgentLoop execution, LLM judging, synthetic/session dataset generation, concrete mutation engines, background-review import, database access, candidate application, and production Skill changes are intentionally not implemented.

## P1 implemented

- `EvalDataset` with strict nested `EvalExample` validation and deterministic train/val/holdout splitting.
- Explicit golden-example loaders; synthetic and session data generation remain out of scope.
- `EvaluationScore` and a standard-library-only `HeuristicFitnessEvaluator` based on keyword coverage.
- `ConstraintCheck`, `ConstraintReport`, `SkillConstraintPolicy`, and `SkillConstraintValidator`.
- Codec and CLI support for `eval_dataset`, `evaluation_score`, and `constraint_report`.
- P1 golden examples and generated dataset, score, and constraint-report examples.
- P1.1 keeps Candidate body checks separate from Snapshot frontmatter checks and links the Score example to a real dataset example and P1 Trace.

The heuristic evaluator is a transparent proxy. It does not judge semantic correctness, call a model, or approve a candidate. A constraint report records deterministic checks and is not human approval or production authorization.

## P2 implemented

- Generic `EvaluationVariant`, `CandidateIdentity`, and `VariantFactory` boundaries.
- Generic train/val evaluation, deterministic feedback ordering, candidate selection, stop-after-no-improvement, and holdout evaluation.
- Generic `EvolutionPolicy`, `EvolutionPipeline`, `EvolutionReport`, and optimization contracts.
- Hash-addressed, non-overwriting, atomically published `FileSystemEvolutionArtifactStore`.
- P2.1 verifies Variant hashes and baseline/Candidate/ConstraintReport/EvolutionReport relationships before evaluation or storage.
- Skill-only `SkillEvaluationVariant`, `SkillVariantFactory`, Skill text assembly, and `SkillMutationEngine` Protocol.
- A deterministic `no_valid_candidate` P2 report example; no concrete mutation engine is included.

## Layout

```text
my-hermes-self-evolution/
├── pyproject.toml
├── README.md
├── evolution/
│   ├── cli.py
│   ├── codec.py
│   ├── protocols.py
│   ├── core/
│   │   ├── constraints.py
│   │   ├── dataset_builder.py
│   │   ├── evaluation.py
│   │   ├── fitness.py
│   │   ├── optimization.py
│   │   ├── run_store.py
│   │   └── variant.py
│   ├── contracts/
│   │   └── optimization.py
│   └── skills/
│       ├── protocols.py
│       └── variant.py
├── docs/
│   ├── architecture-boundary.md
│   ├── contract-versioning.md
│   └── target-model.md
└── examples/
```

## Installation

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```

The project has no runtime third-party dependencies. It requires Python 3.13 or newer.

## CLI

Validate any one contract file:

```bash
uv run myhermes-evolve validate examples/skill_snapshot.json
uv run python -m evolution validate examples/evaluation_trace.json
```

For a Trace, Run Manifest, Score, Constraint Report, or Evolution Report, the summary includes `target_type` and `target_id` when the contract has a target reference. Invalid JSON or contract data prints `INVALID` and returns a non-zero exit code. The CLI only validates; it does not run, evolve, apply, or migrate anything.

## Repository relationship

The neighboring `my-hermes` repository is the production application repository. This repository is its independent offline evolution companion. Data crosses the boundary through versioned JSON contracts and future explicit target-specific integration protocols. Nothing here automatically modifies the neighboring repository or `<HERMES_HOME>/skills`.

See [docs/architecture-boundary.md](docs/architecture-boundary.md) and [docs/target-model.md](docs/target-model.md).

The P1 evaluation model is described in [docs/evaluation-system.md](docs/evaluation-system.md).

The P2 orchestration model is described in [docs/optimization-pipeline.md](docs/optimization-pipeline.md).

## Version boundary

Schema `2.0` is intentionally incompatible with the earlier Skill-specific `1.0` Run Manifest and EvaluationTrace. There is no migration layer and no dual-version reader. See [docs/contract-versioning.md](docs/contract-versioning.md).
