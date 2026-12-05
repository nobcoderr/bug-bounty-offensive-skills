# Assurance schemas

## Benchmark candidates

```json
{
  "findings": [
    {"id": "F-001", "evidence_files": ["evidence/request.txt"]}
  ]
}
```

The evaluator oracle is `{"expected_ids":["F-001"]}`. Keep it outside the
audited workspace. Before discovery, the evaluator runs `benchmark-commit`
and publishes only this commitment:

```json
{
  "schema": "bb-assurance-oracle-commitment-v1",
  "custody": "EXTERNAL_EVALUATOR",
  "evaluator_id": "stable non-secret evaluator identifier",
  "oracle_sha256": "...",
  "committed_at": "...",
  "commitment_digest": "..."
}
```

After candidate freeze, the evaluator reveals the oracle and attests:

```json
{
  "custody": "EXTERNAL_EVALUATOR",
  "oracle_sha256": "...",
  "freeze_digest": "...",
  "commitment_digest": "..."
}
```

For `EXTERNAL_EVALUATOR`, generate an Ed25519 key outside the auditor's
custody. Pass its private PEM only to the evaluator's `benchmark-commit` and
`benchmark-attest` calls; pass the pre-trusted public PEM only to the auditor's
`benchmark-score --trusted-evaluator-key`. Both signatures and the committed
key fingerprint must verify, and `committed_at` must precede `frozen_at`,
before the result can be
`BLIND_EXTERNALLY_ATTESTED`.

Use `INDEPENDENT_CONTEXT` for a separate agent/process whose isolation is only
procedural. That produces `BLIND_INDEPENDENT_CONTEXT_ATTESTED`, not an external
custody claim. `BLIND_EXTERNALLY_ATTESTED` is reserved for a genuinely separate
evaluator who held the oracle before discovery.

## Build manifest for parity

```json
{
  "source_sha256": "...",
  "artifact_sha256": "...",
  "commit": "full commit or immutable release id",
  "build_command": "forge build --force",
  "toolchain": "forge 1.x / solc 0.8.x"
}
```

The `parity` command reads local files only. `--deployed-code-file` means bytes
previously captured through an authorized workflow; the command never queries a
chain, host, package registry, or release service.

## Prior-art record and query

Required record fields:

```json
{
  "id": "publisher-project-finding",
  "title": "Short title",
  "root_cause": "Semantic guard failure",
  "boundary": "Authority or trust boundary",
  "sink": "Protected consumer or effect",
  "url": "https://primary.example/report",
  "status": "valid-fixed",
  "tags": ["signature", "cross-instance"]
}
```

Queries use the same semantic fields. Search returns no more than 12 candidates
and leaves final duplicate judgment to primary-source review.

## Evidence pack specification

```json
{
  "candidate_ids": ["F-001"],
  "files": ["evidence/request.redacted.txt", "evidence/response.txt"],
  "baseline": "baseline request rejects unauthorized action",
  "negative_controls": ["patched build rejects identical input"],
  "tool_versions": {"curl": "8.x", "burp": "current"}
}
```

All paths are relative to `--root`. The deterministic ZIP contains the files
and `MANIFEST.json` with SHA-256 hashes.

## Identity state

Secret references must use one of these prefixes:
`ENV:`, `KEYRING:`, `BB_ACCOUNT:`, or `MANUAL:`. They identify where an
authorized operator can retrieve a credential; they never contain its value.
