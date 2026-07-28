# Contract Versioning

The current contract schema version is `1.0`. This is the version of the JSON data contract, not the Python package version (`0.1.0`); the two numbers describe different compatibility surfaces.

## Compatibility rules

- A major schema change represents an incompatible contract and must change the major number.
- A minor schema change may only add compatible optional fields.
- Readers must reject an unknown major version.
- Readers must reject missing required fields.
- Readers must reject unknown fields instead of guessing their meaning.
- Readers must not silently repair invalid types, timestamps, lifecycle state, or hashes.
- Every top-level contract identifies its `contract_type` and `schema_version`.

The P0 reader accepts schema versions with the current major version and still applies the explicit field set and validation rules of each contract. An added field is therefore accepted only after the reader knows that field; unknown fields remain errors until the schema implementation is intentionally updated.

## Stable data rules

Contract files use UTF-8 JSON. Timestamps must include a timezone. SHA-256 values are lowercase 64-character hexadecimal strings. Content hashes are calculated from the exact UTF-8 text they describe. JSON is written with stable indentation and atomically replaced so a failed write does not partially overwrite an existing file.

## Evolution policy

When a future schema revision is needed, update the explicit `to_dict()` / `from_dict()` logic, its validation messages, examples, and this document together. Do not infer a field's meaning from its name or silently reinterpret an old contract. Integration code must continue to treat the contract boundary separately from MyHermes's Python package and production revision governance.
