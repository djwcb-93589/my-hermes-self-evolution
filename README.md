# MyHermes Self-Evolution

This is an independent P0-C foundation repository for offline, governed evolution of MyHermes targets. The public run and trace pipeline is generic, while each target keeps its own snapshot, candidate, governance, and application semantics.

## P0-C implemented

- Exact contract schema version `2.0`.
- Generic `EvolutionTargetType` and `EvolutionTargetRef` for target identity and two version hashes.
- Generic `EvolutionRunManifest` and `EvaluationTrace` that carry an embedded target reference.
- Generic `SnapshotSource`, `EvaluationRunner`, and `CandidateApplier` Protocol boundaries with Skill-specific subprotocols.
- Skill-specific `SkillSnapshot` and `SkillCandidate` remain responsible for Skill text, governance revisions, and Skill application data.
- Explicit `to_dict()` / `from_dict()` conversion with strict nested-object validation.
- Deeply immutable JSON payloads, errors, and token usage.
- UTF-8 JSON persistence with stable formatting and same-directory atomic replacement.
- Five corresponding schema `2.0` JSON examples in `examples/`.
- A standard-library-only contract validation CLI.

The currently implemented evolution target is `skill`. `tool_description`, `system_prompt_section`, and `tool_implementation` are reserved target types only; their optimization behavior and target-specific contracts are not implemented.

Model calls, real AgentLoop execution, LLM judging, dataset generation, optimization loops, background-review import, database access, candidate application, and production Skill changes are intentionally not implemented.

## Layout

```text
my-hermes-self-evolution/
├── pyproject.toml
├── README.md
├── evolution/
│   ├── cli.py
│   ├── codec.py
│   ├── protocols.py
│   └── contracts/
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

For a Trace or Run Manifest, the summary includes `target_type` and `target_id`. Invalid JSON or contract data prints `INVALID` and returns a non-zero exit code. The CLI only validates; it does not run, evolve, apply, or migrate anything.

## Repository relationship

The neighboring `my-hermes` repository is the production application repository. This repository is its independent offline evolution companion. Data crosses the boundary through versioned JSON contracts and future explicit target-specific integration protocols. Nothing here automatically modifies the neighboring repository or `<HERMES_HOME>/skills`.

See [docs/architecture-boundary.md](docs/architecture-boundary.md) and [docs/target-model.md](docs/target-model.md).

## Version boundary

Schema `2.0` is intentionally incompatible with the earlier Skill-specific `1.0` Run Manifest and EvaluationTrace. There is no migration layer and no dual-version reader. See [docs/contract-versioning.md](docs/contract-versioning.md).
