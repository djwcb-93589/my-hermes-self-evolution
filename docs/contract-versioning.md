# Contract Versioning

The current contract schema version is `1.0`. This is the version of the JSON data contract, not the Python package version (`0.1.0`); the two numbers describe different compatibility surfaces.

P0.5's completed schema `1.0` is the first contract baseline formally accepted by this project. The contracts from the initial P0 submission are not within the compatibility commitment range. There are no external consumers or production data migrations at this stage, so the existing `1.0` contracts are corrected directly.

## Compatibility rules

- A major schema change represents an incompatible contract and must change the major number.
- A minor schema change may only add compatible optional fields.
- The current P0.5 reader accepts only the exact version `1.0`.
- Unknown minor and major versions must be rejected until the reader explicitly supports them.
- Readers must reject missing required fields.
- Readers must reject unknown fields instead of guessing their meaning.
- Readers must not silently repair invalid types, timestamps, lifecycle state, or hashes.
- Every top-level contract identifies its `contract_type` and `schema_version`.

If a future `1.1` contract is designed, its explicit reader support must be implemented together with its fields, validation rules, examples, and documentation. Same-major acceptance is not automatic.

## Stable data rules

Contract files use UTF-8 JSON. Timestamps must include a timezone. SHA-256 values are lowercase 64-character hexadecimal strings. `revision` identifies complete Skill text, while `body_sha256` identifies only Skill body text. Governance revisions are either `legacy` or a sidecar-content SHA-256. JSON is written with stable indentation and atomically replaced so a failed write does not partially overwrite an existing file.

Nested JSON values are copied into immutable tuples and mapping proxies when contracts are constructed. `to_dict()` thaws fresh ordinary lists and dictionaries, so modifying an encoded result cannot mutate the contract.

## Evolution policy

When a future schema revision is needed, update the explicit `to_dict()` / `from_dict()` logic, its validation messages, examples, and this document together. Do not infer a field's meaning from its name or silently reinterpret an old contract. Integration code must continue to treat the contract boundary separately from MyHermes's Python package and production revision governance.
