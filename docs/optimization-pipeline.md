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

The first round sends `parent_candidate=None` to the `MutationEngine`. Later rounds send only the Candidate promoted by the Pipeline. A rejected or not-promoted Candidate cannot become the next parent. Candidate IDs must be unique within a run, and the returned parent ID must match the expected promoted parent.

The Pipeline evaluates train and val for baseline and valid candidates. It builds train feedback by sorting the lowest `overall_score` first and breaking ties by `example_id`, then applies the configured limit. Val is the primary selection score; train breaks val ties, followed by smaller UTF-8 content size and lexical `variant_id`. Holdout is isolated from the optimization loop and is evaluated only after iterations finish.

`EvolutionPolicy` controls iteration count, feedback limit, no-improvement stopping, score epsilon, and minimum holdout improvement. A constraint failure records `constraint_rejected` without invoking the Runner. A valid but non-selected Candidate records `not_promoted`; a selected Candidate records `promoted`.

The final recommendation is one of four offline outcomes:

- `baseline_invalid`: baseline constraints failed, so no evaluations run.
- `no_valid_candidate`: every attempted Candidate failed constraints.
- `no_improvement`: a valid best Candidate exists, but val/holdout or critical-example rules do not support a recommendation.
- `improved`: val and holdout improve strictly and no critical holdout case regresses beyond epsilon.

`best_candidate_id` means the best valid Candidate according to deterministic train/val/size/ID ordering. It may be present even when `recommended_candidate_id` is `None`. Recommendation is not deployment permission.

The filesystem Artifact Store uses SHA-256 path components for run, variant, candidate, constraint, trace, and score identifiers; the report itself uses the fixed `report.json` name inside the hashed run directory. It writes a new file only when the path is absent or its content is byte-for-byte identical; a different existing file raises `ArtifactConflictError`. Manifest states use separate `running.json`, `completed.json`, and `failed.json` files.

P2 includes no concrete `MutationEngine`, model client, AgentLoop runner, database importer, candidate applier, or deployment path.
