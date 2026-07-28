# Offline Evaluation System

This repository evaluates a target without changing the production application. The flow is intentionally small:

```text
EvalExample -> EvalDataset -> EvaluationTrace -> EvaluationScore
                                      \\-> ConstraintReport
```

An `EvalExample` describes one task, its expected behavior, source, difficulty, and fixture metadata. An `EvalDataset` stores explicit examples for one target and version. It validates unique example IDs, matching sources, and non-empty `train`, `val`, and `holdout` splits.

The dataset builder accepts a caller-provided tuple of examples and uses a local `random.Random(random_seed)` instance. The input tuple is not modified. With four examples, half go to train and the remainder is split between validation and holdout. Golden examples are loaded only from an explicit file list or one explicit directory level. Synthetic and session dataset creation are not implemented.

An `EvaluationTrace` is the execution evidence for one example. `EvaluationScore` links the score to the run, trace, example, dataset, split, and target reference. The built-in `HeuristicFitnessEvaluator` tokenizes English, digits, underscores, and Chinese characters, then computes expected-token coverage. Its score is `0.3 + 0.7 * coverage` for a completed trace and `0.0` for a failed or cancelled trace. This is a deterministic proxy only: it does not decide whether the response is semantically correct.

The P1 example score uses the real `file-maintenance-004` example from the dataset's `train_examples` and the matching completed trace in `examples/p1/evaluation_trace.json`. Its `example_id`, `trace_id`, target reference, and `split` are linked rather than hand-filled. Partial coverage feedback lists at most the first 20 sorted missing tokens. Completed full coverage, completed partial coverage, and failed/cancelled traces have distinct feedback; every score also records `final_output_empty`.

`ConstraintReport` contains named `ConstraintCheck` records. The Skill validator checks identity, baseline hashes, non-empty content, UTF-8 byte limits, growth ratio, and basic document structure. Failed checks are recorded as data rather than raised as application actions. The report is not human approval and is not production authorization.

`SkillSnapshot.raw_text` may begin with YAML frontmatter, while `SkillCandidate.body` contains正文 only. The baseline `skill_structure` check examines the complete raw document. Candidate `structure_preserved` checks only whether the baseline body itself starts with a Markdown heading; if it does not, the candidate only needs to remain non-empty. The example report therefore has `growth_limit = false`, `structure_preserved = true`, and `passed = false`.

Model calls, AgentLoop execution, database access, candidate application, and production writes remain outside this repository.
