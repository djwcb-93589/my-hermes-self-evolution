# Contract Versioning

The current contract schema version is `2.0`. This is the JSON data contract version, not the Python package version (`0.1.0`).

## Version history boundary

```text
1.0: Skill-specific EvolutionRunManifest and EvaluationTrace
2.0: generic EvolutionRunManifest and EvaluationTrace using EvolutionTargetRef; offline dataset, score, constraint-report, and evolution-report contracts
```

Schema `2.0` is an intentional incompatible change. The SkillSnapshot and SkillCandidate subject-matter contracts keep their Skill-specific semantics, but all top-level contracts move to `2.0` to preserve one project-wide contract version.

The earlier P0/P0.5 `1.0` contracts are not production data for this repository. There is no migration tool, no dual-version reader, and no compatibility shim. A `1.0` document is rejected by the `2.0` reader with `UnsupportedSchemaVersionError`; a future `2.1` document is also rejected until explicit reader support is added.

## Compatibility rules

- A major schema change represents an incompatible contract and changes the major number.
- A minor schema change may only add compatible optional fields, but it is not accepted automatically.
- The current reader accepts only the exact version `2.0`.
- Unknown minor and major versions are rejected until the reader explicitly supports them.
- Readers reject missing required fields and unknown fields.
- Readers do not guess field meanings or silently repair invalid values.

Without changing the meaning of existing `2.0` fields, new `2.0` `contract_type` values may be added explicitly. An older program may not recognize a new type, but the meaning of the existing `2.0` contracts has not changed.

## Target reference semantics

`EvolutionTargetRef.revision` identifies the complete object version. `EvolutionTargetRef.content_sha256` identifies the specific content unit allowed to evolve. For a Skill, these mean complete `SKILL.md` text and Skill body text respectively. Other targets will define their own exact content units in their target-specific contracts.

## Stable data rules

Contract files use UTF-8 JSON. Timestamps include a timezone. SHA-256 values are lowercase 64-character hexadecimal strings. Nested JSON values are copied into immutable tuples and mapping proxies when contracts are constructed. `to_dict()` returns fresh ordinary lists and dictionaries. JSON files are written with stable indentation and same-directory atomic replacement.

When a future schema revision is needed, update explicit `to_dict()` / `from_dict()` logic, validation rules, examples, and documentation together. Do not infer a field's meaning from its name.
