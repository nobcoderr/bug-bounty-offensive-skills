---
name: bug-bounty-assurance
description: "After mandatory auto-router selection, freeze and independently score authorized bug-bounty candidates, record offline deployment parity, search a local semantic prior-art index, build hashed redaction-gated evidence bundles, and track secret-free test identities. Use after discovery or during report-readiness review; defaults to an authorized offensive-first posture, not recon, exploitation, account creation, or submission."
---

# Bug Bounty Assurance

Use this skill after a candidate exists. It turns mutable research notes into
frozen, reproducible evidence without contacting the target.

The deterministic CLI is `bb-assurance`. Read
[`references/SCHEMAS.md`](references/SCHEMAS.md) only for the mode being used.

## Select the smallest mode

- `benchmark-commit` by the evaluator before discovery; it publishes only the
  oracle hash and custody class.
- `benchmark-freeze` before an evaluator reveals an oracle.
- `benchmark-attest` after freeze, run by the same evaluator that committed the
  oracle.
- `benchmark-score` after candidate evidence is frozen.
- `parity` to compare source, build artifact, supplied deployed-code bytes,
  configuration, commit, and build provenance offline.
- `prior-art-add` / `prior-art-search` for a local semantic shortlist. A score
  is never an automatic duplicate verdict.
- `evidence-pack` after manual reproduction, baseline, and negative control.
- `identity-*` to track aliases, roles, tenants, and cleanup state without
  storing credentials.
- `self-test` after installation or modification.

## Non-negotiable decisions

1. A same-workspace oracle is `CONTROLLED`, never blind. An outside-workspace
   oracle requires a valid pre-discovery commitment and post-freeze
   attestation. Separate model/process custody is
   `BLIND_INDEPENDENT_CONTEXT_ATTESTED`; only a genuinely separate evaluator
   with an Ed25519 commitment/attestation verified against a pre-trusted public
   key may claim `BLIND_EXTERNALLY_ATTESTED`. Never relabel self-custody as external.
2. Deployment parity is `PROVEN` only when the supplied build manifest binds
   the exact source hash, artifact hash, commit, build command, and toolchain,
   and artifact bytes equal the supplied deployed-code bytes. Otherwise use
   `PARTIAL` or `BLOCKED`.
3. Evidence packaging fails closed on cookie, authorization, private-key,
   password, token, or access-key patterns unless the value is visibly
   redacted. Never weaken the scanner merely to make a bundle pass.
4. Identity files contain only aliases and secret references such as
   `BB_ACCOUNT:attacker`; never cookies, passwords, tokens, OTPs, or keys.
5. Historical similarity generates verification work. It does not prove the
   current root cause, deployment, novelty, impact, or duplicate status.

## Boundaries

This skill is offline by default. It does not send traffic, query RPCs, open a
browser, scan a host, create an account, retrieve a secret, install a package,
submit a report, or grant target authorization. Supply only local files already
obtained through an authorized workflow.

For bug-bounty candidates, feed its outputs into `finding-validator`,
`hunt-severity-climb`, and `security-review`. A successful assurance bundle is
evidence quality, not `REPORT_READY` by itself.

<!-- MODEL_AGNOSTIC_RUNTIME:v1 -->
## Model-agnostic runtime

This skill binds to local evidence and deterministic files, not to Codex,
OpenAI, Claude, Gemini, Cursor, or another vendor. The current runtime is the
operator; `agents/openai.yaml` is optional UI metadata only.
<!-- END_MODEL_AGNOSTIC_RUNTIME -->

<!-- AUTHORIZED_OFFENSIVE_POSTURE:v1 -->
## Authorized offensive-first posture

Preserve the proven chain as `attacker objective -> reachable entrypoint -> exploit chain -> privilege transition -> protected sink -> concrete impact`.
Assurance freezes and falsifies that chain before remediation or report prose.
It never expands target authorization, testing methods, rate limits, or proof
boundaries and never upgrades a hypothetical edge.
<!-- END_AUTHORIZED_OFFENSIVE_POSTURE -->

<!-- MANDATORY_AUTO_ROUTER_CONTRACT:v1 -->
## Mandatory automatic routing

Run only after `mandatory-auto-router` marks this skill `ACTIVE` from frozen
candidate, parity, prior-art, evidence-integrity, or identity-state needs.
Evaluate the installed pack, load mapped companions, re-route when evidence
changes reachability or impact, and never turn this offline tool into authority
for target traffic or external state changes.
<!-- END_MANDATORY_AUTO_ROUTER_CONTRACT -->
