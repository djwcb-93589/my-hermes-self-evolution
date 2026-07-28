# Architecture Boundary

This repository is an independent offline companion to the MyHermes application repository. Its job is to hold explicit, versioned data and interfaces for future self-evolution work. It is not a second production runtime.

## The self-evolution repository may

- receive versioned contracts;
- save evaluation datasets and execution traces;
- represent or generate candidate Skill versions in later phases;
- produce offline reports;
- provide stable structures to a future optimizer.

These operations work on contract data. They do not imply permission to access production state or apply a candidate.

## The self-evolution repository may not

- read production SQLite directly;
- import or reimplement the MyHermes database layer;
- write a real production Skill;
- start evolution during a normal user conversation;
- read real `MEMORY`, `USER`, or `SOUL` data;
- bypass MyHermes revision or governance checks;
- automatically apply a candidate version.

The P0.5 code has no import of `hermes.*`, no database client, no model SDK, and no implementation of an AgentLoop runner or candidate applier. The CLI only reads and validates the JSON path supplied by its caller.

## Snapshot governance fields

`SkillSnapshot` carries `skill_id`, `source`, `managed_by`, `pinned`, `can_curate`, `revision`, and `governance_revision` so offline evaluation and audit records can describe the captured state. These fields are evidence about the snapshot, not permanent authorization.

When a candidate is actually applied, the MyHermes integration must re-read current governance state and re-check both revisions. `can_curate=true` in a snapshot does not grant permanent permission. Both the Skill revision and governance revision can become stale while an evolution run is in progress. A candidate cannot use its snapshot to modify a real Skill.

## MyHermes owns later integration work

The production repository and its controlled integration layer will later be responsible for:

- generating trustworthy `SkillSnapshot` values;
- running evaluations with the real AgentLoop;
- collecting and redacting traces;
- checking the current revision and governance state before any application;
- applying an approved candidate through a controlled Skill-management interface;
- performing source writes, approval, and audit atomically.

The companion repository can consume those versioned artifacts, compare offline results, and prepare candidate data. It cannot turn a candidate into a production change by itself.

## Background Review relationship

```text
Background Review provides real failure evidence.
Self-Evolution performs offline testing, comparison, and candidate generation.
Background Review does not directly trigger or overwrite a Skill.
```

This separation prevents a review observation from becoming an unreviewed production mutation.
