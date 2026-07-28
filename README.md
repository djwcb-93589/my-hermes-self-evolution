# MyHermes Self-Evolution

This is an independent P0 foundation repository for offline, governed evolution of MyHermes Skills. It defines versioned data contracts and the integration boundary; it does not optimize or apply Skills.

## P0 implemented

- Five frozen, slot-based contracts: `SkillSnapshot`, `EvalExample`, `EvaluationTrace`, `SkillCandidate`, and `EvolutionRunManifest`.
- Explicit `to_dict()` / `from_dict()` conversion with required-field, unknown-field, type, enum, timestamp, lifecycle, and content-hash validation.
- UTF-8 JSON persistence with stable formatting and same-directory atomic replacement.
- Small `typing.Protocol` interfaces for future integration layers.
- Five corresponding JSON examples in `examples/`.
- A standard-library-only contract validation CLI.

Model calls, real AgentLoop execution, LLM judging, dataset generation, optimization loops, background-review import, database access, candidate application, and production Skill changes are intentionally not implemented in P0.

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
│   └── contract-versioning.md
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
python -m evolution validate examples/evaluation_trace.json
```

Successful validation prints the contract type, schema version, and its identifier. Invalid JSON or contract data prints `INVALID` and returns a non-zero exit code. The CLI does not call models, access the network, read the neighboring repository, or write real Skills.

## Repository relationship

`D:\my-hermes` is the production application repository. This repository is its independent offline evolution companion. Data crosses the boundary through versioned JSON contracts and future explicit integration protocols. Nothing here automatically modifies `my-hermes` or `<HERMES_HOME>/skills`.

See [docs/architecture-boundary.md](docs/architecture-boundary.md) for ownership rules.

## Later phases

Later work may add trusted snapshot export, real AgentLoop evaluation, trace collection and redaction, candidate comparison, and a governance-controlled application path. Those integrations must preserve revision checks, approval, auditability, and atomic writes. They are not part of P0.
