# Offline Optimization Pipeline

P2 adds a reusable coordinator for offline experiments. The coordinator does not know whether the target is a Skill, a tool description, a prompt section, or a code implementation.

```text
Snapshot
  -> VariantFactory -> baseline EvaluationVariant
  -> baseline constraints
  -> baseline train / val
  -> train feedback
  -> MutationEngine -> Candidate
  -> VariantFactory -> candidate EvaluationVariant
  -> candidate constraints
  -> candidate train / val
  -> deterministic selection and optional promotion
  -> final baseline / best-candidate holdout
  -> EvolutionReport
```

The common layer only reads the stable fields of `EvaluationVariant`: `variant_id`, `kind`, candidate identity, content size, and `to_target_ref()`. A `VariantFactory` converts a target-specific Snapshot or Candidate into that view. This keeps the common Pipeline from reading `SkillCandidate.body`, frontmatter, or governance fields.

P2.1 verifies that a returned baseline or candidate Variant has the expected kind, IDs, parent ID, non-negative content size, valid target reference, and baseline target identity. The Skill adapter additionally requires `body_sha256` to hash the body and `revision` to hash the complete assembled text.

The first round sends `parent_candidate=None` to the `MutationEngine`. Later rounds send only the Candidate promoted by the Pipeline. A rejected or not-promoted Candidate cannot become the next parent. Candidate IDs must be unique within a run, and the returned parent ID must match the expected promoted parent.

The Pipeline evaluates train and val for baseline and valid candidates. It builds train feedback by sorting the lowest `overall_score` first and breaking ties by `example_id`, then applies the configured limit. Val is the primary selection score; train breaks val ties, followed by smaller UTF-8 content size and lexical `variant_id`. Holdout is isolated from the optimization loop and is evaluated only after iterations finish.

`EvolutionPolicy` controls iteration count, feedback limit, no-improvement stopping, score epsilon, and minimum holdout improvement. A constraint failure records `constraint_rejected` without invoking the Runner. A valid but non-selected Candidate records `not_promoted`; a selected Candidate records `promoted`.

The final recommendation is one of four offline outcomes:

- `baseline_invalid`: baseline constraints failed, so no evaluations run.
- `no_valid_candidate`: every attempted Candidate failed constraints.
- `no_improvement`: a valid best Candidate exists, but val/holdout or critical-example rules do not support a recommendation.
- `improved`: val and holdout improve strictly and no critical holdout case regresses beyond epsilon.

`best_candidate_id` means the best valid Candidate according to deterministic train/val/size/ID ordering. It may be present even when `recommended_candidate_id` is `None`. Recommendation is not deployment permission.

Constraint reports are checked against their requested report ID, baseline target, and Candidate identity before they are saved or used. `EvolutionReport` also checks that every iteration targets the baseline identity, that the best Candidate points to exactly one evaluated iteration, and that improvement values equal the corresponding rounded split-score differences.

The filesystem Artifact Store uses SHA-256 path components for run, variant, contract type, candidate, constraint, trace, and score identifiers; the report itself uses the fixed `report.json` name inside the hashed run directory. It writes a fully flushed and fsynced same-directory temporary file, then publishes it with a non-overwriting hard link. Existing identical content is idempotent; different content raises `ArtifactConflictError`. Manifest states use separate `running.json`, `completed.json`, and `failed.json` files.

P2 includes no concrete `MutationEngine`, model client, AgentLoop runner, database importer, candidate applier, or deployment path.
