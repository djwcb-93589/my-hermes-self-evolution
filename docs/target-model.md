# Target Model in Plain Language

The project has two kinds of information:

```text
公共身份证
→ EvolutionTargetRef

具体货物
→ SkillSnapshot / SkillCandidate
→ 未来其他目标自己的 Snapshot / Candidate
```

`EvolutionTargetRef` is the small label attached to a run or trace. It tells us what was evaluated and which versions were involved. It is not the full object and it does not carry target-specific permission or governance rules.

## EvolutionTargetRef fields

| Field | Meaning |
| --- | --- |
| `target_type` | Which kind of thing is evolving. |
| `target_id` | Stable identity of that thing. |
| `display_name` | Human-readable name for reports and the CLI. |
| `revision` | Version of the complete object. |
| `content_sha256` | Version of the specific content unit being evolved. |

The two hashes have deliberately different jobs:

```text
revision
→ the complete object's version

content_sha256
→ the version of the content unit allowed to change
```

Both are lowercase SHA-256 values. This common shape does not prescribe how every future target calculates its content hash.

## Four target types

| Target type | What the complete revision covers | What `content_sha256` covers |
| --- | --- | --- |
| `skill` | Complete `SKILL.md` text | Skill body text |
| `tool_description` | Complete tool schema | Description text |
| `system_prompt_section` | Complete system prompt | One prompt section |
| `tool_implementation` | Tested code snapshot | The code unit being changed |

Only `skill` is implemented today. The other three are identifiers reserved for future target-specific contracts; their rows describe the intended meaning, not delivered functionality.

## Skill-specific contracts

`SkillSnapshot` still contains the complete Skill text, frontmatter, body, source, governance information, and capture time. `SkillCandidate` still contains a proposed Skill body, baseline Skill revisions, feedback references, and change reasoning. Their governance fields must not be moved into `EvolutionTargetRef`, because other target types will need different governance rules.

The common run and trace layer can now refer to a Skill through `snapshot.to_target_ref()` without replacing or weakening the full `SkillSnapshot`. A future target should follow the same pattern with its own Snapshot and Candidate types.
