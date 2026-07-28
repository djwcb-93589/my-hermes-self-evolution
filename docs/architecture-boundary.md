# Architecture Boundary

This repository is an independent offline companion to the MyHermes application repository. Its public run and trace layer is target-neutral, while target-specific contracts retain the real meaning of each target.

## Two layers

The common layer contains `EvolutionTargetRef`, `EvalExample`, `EvalDataset`, `EvolutionRunManifest`, `TraceEvent`, `EvaluationTrace`, `EvaluationScore`, `ConstraintReport`, the generic Protocols, the JSON codec, and the validation CLI.

The target-specific layer currently contains `SkillSnapshot`, `SkillCandidate`, Skill governance fields, the Skill `CandidateApplyResult`, and the Skill evaluation-variant adapter. A future target should add its own Snapshot, Candidate, and VariantFactory rather than turning a common contract into a bag of optional fields.

## The self-evolution repository may

- receive versioned contracts;
- save evaluation datasets and execution traces;
- represent or generate candidate target versions in later phases;
- produce offline reports;
- provide stable structures to future optimizers.

These operations work on contract data. They do not imply permission to access production state or apply a candidate.

## P1 offline evaluation boundary

P1 consumes contract data only. The dataset builder splits explicitly supplied golden examples with a local deterministic seed; it does not generate synthetic or session data. The heuristic evaluator is an explainable keyword-coverage proxy, not a semantic judge. Skill constraints produce a `ConstraintReport` for offline inspection; the report is not human approval, production authorization, or permission to apply a candidate.

P1 does not change production targets, the AgentLoop, databases, model integrations, or application protocols. It also does not create a candidate application path.

## P2 orchestration boundary

The P2 Pipeline is target-neutral. It sees only `EvaluationVariant`, `CandidateIdentity`, `VariantFactory`, `EvaluationRunner`, `ConstraintValidator`, `MutationEngine`, datasets, traces, scores, and reports. It does not inspect Skill body, frontmatter, governance, or revision fields. `SkillVariantFactory` and `SkillConstraintValidator` own those semantics.

P2.1 adds relationship checks at the boundary: Variant identity must match the returned Candidate, ConstraintReport identity must match the current run and target, and the report's best Candidate must match its recorded iteration. Skill Variant hashes are checked against their actual body and assembled text.

The Pipeline is an offline coordinator. It does not create a model client, start an AgentLoop, implement a mutation engine, apply a candidate, deploy a Skill, or read a database. The Artifact Store uses hash-separated paths and non-overwriting atomic publication; it does not implement file locks, resume, checkpointing, or remote storage. `recommendation=improved` is an offline recommendation and never production authorization.

## The self-evolution repository may not

- read production SQLite directly;
- import or reimplement the MyHermes database layer;
- write a real production target;
- start evolution during a normal user conversation;
- read real `MEMORY`, `USER`, or `SOUL` data;
- bypass MyHermes revision or governance checks;
- automatically apply a candidate version.

The P0-C code has no import of `hermes.*`, no database client, no model SDK, and no implementation of a real Snapshot adapter, AgentLoop runner, or Candidate applier. The CLI only reads and validates the JSON path supplied by its caller.

## Target-specific state does not belong in EvolutionTargetRef

`EvolutionTargetRef` stores only the common identity and version information: target type, target ID, display name, complete-object revision, and content-unit hash.

- Skill `pinned`, `can_curate`, and `governance_revision` stay in `SkillSnapshot` and `SkillCandidate`.
- Tool-description schema limits belong in a future `ToolDescriptionSnapshot` / Candidate.
- Prompt-section ordering and total-token information belong in a future prompt-section Snapshot / Candidate.
- Code function signatures, commands, and Git information belong in a future tool-implementation Snapshot / Candidate.

When a candidate is actually applied, each target's own adapter must re-read current state. A target reference is evidence, not authorization. Skill governance and revisions can become stale while a run is in progress.

## MyHermes owns later integration work

The production repository and its controlled integration layer will later be responsible for generating trustworthy snapshots, running real evaluations, collecting and redacting traces, checking current target state, applying approved candidates, and performing source writes and audit atomically.

The companion repository cannot turn a target reference or candidate into a production change by itself.

## Background Review relationship

```text
Background Review provides real failure evidence.
Self-Evolution performs offline testing, comparison, and candidate generation.
Background Review does not directly trigger or overwrite a target.
```
