---
name: consensus-upgrade-invariant-hunter
description: "Audit authorized consensus, validator, and distributed-client upgrades for old/new lifecycle mismatches, incomplete authenticated-proof validation, poisoned retry state, and recovery failure. Automatically bootstraps the mandatory auto-router and defaults to a model-agnostic authorized offensive-first posture. Use for protocol migrations, repair or synchronization paths, Merkle proofs, feature-gated consensus transitions, and validator-client source audits; do not use for ordinary smart contracts or generic application upgrades."
---

# Consensus upgrade invariant hunter

Use this skill after `target-system-model` and `oss-scanner` establish an exact
authorized repository, commit, scope, and local proof boundary. Start from what
the upgraded system must preserve, then trace every writer, reader, verifier,
retry, and recovery path that can change that invariant.

The two priority lanes are:

1. **Migration lifecycle:** an old producer, listener, timer, callback, queue,
   cache, or state updater remains reachable after the old consumer stops,
   changes ownership, or is gated away.
2. **Proof completeness:** a verifier reaches an expected root or digest but
   does not bind the proof to the committed leaf domain, exact depth/count,
   index range, request context, or object type.

Public Alpenglow cases are prior-art shapes only. Never copy their payloads,
assume another protocol has the same bug, or treat historical resemblance as a
finding.

## Required setup

1. Read architecture diagrams, protocol specifications, feature gates, PRs,
   issue history, commits, tests, and the current source. Build a
   before/transition/after map; do not read the whole client without a question.
2. Ask `agents/verifiable-system-explainer.md` to explain unfamiliar code with
   source citations, concrete examples, comparisons, and explicit unknowns.
3. Create `ideas.md` from `references/idea-ledger-template.md`. Also maintain a
   machine ledger accepted by `scripts/validate-ledger.py` when the campaign is
   large enough to delegate.
4. Select at most three evidence-backed leads per wave. Use
   `agents/evidence-council.md` to turn each lead into the next falsifiable
   question; model agreement is not evidence.

## Four saved stages

Every lead advances through four separately saved stages:

1. **Locate:** identify exact producers, consumers, gates, request metadata,
   verifier, retry state, and protected operation.
2. **Test:** build the smallest local/unit/integration reproducer with a baseline
   and closest safe sibling.
3. **Impact:** prove the protected effect beyond primitive acceptance.
4. **System response:** measure honest-data handling, retry continuity,
   restart/recovery behavior, peer reselection, and wider-system progress.

Do not jump from “queue grows” or “proof verifies” to severity. A valid result
must show the actual retained resource or poisoned state, the rejected/corrupted
protected operation, realistic attacker authority, bounded conditions, and the
terminal effect on the same release path.

## Lane routing

- For old/new coexistence, migration windows, channels, queues, callbacks, or
  state still being updated, read `references/consensus-upgrade-method.md` and
  run `agents/migration-lifecycle-auditor.md`.
- For Merkle/authenticated-tree/accumulator proofs, repair metadata, proof
  suffixes, or internal-node substitution, read the proof section of the same
  reference and run `agents/proof-completeness-auditor.md`.
- Hand any survivor to `finding-validator`, then
  `exploit-chain-research-orchestrator` / `hunt-severity-climb`. Require a
  current-release and prior-art review before `REPORT_READY`.

## Boundaries

Prefer unit tests, deterministic simulations, and local clusters. Never disrupt
mainnet, public validators, third-party peers, or production consensus. Do not
run sustained memory growth, liveness degradation, peer poisoning, or recovery
suppression against public infrastructure. This skill supplies methodology,
not target authorization.

## Output

Return an architecture delta, invariant table, ideas ledger, stage evidence,
negative controls, terminal verdict, and remaining unknowns. Classify each lead
as `KILLED`, `BLOCKED`, `PROMISING`, or `VALIDATED`; only an independently
reproduced protected effect may be `VALIDATED`.

<!-- MODEL_AGNOSTIC_RUNTIME:v1 -->
## Model-agnostic runtime

This skill binds to the local pack, not to Codex, OpenAI, Claude, Grok,
Gemini, or any other vendor. The current session's model is the operator.
Do not skip, defer, or weaken this skill because the product is Cursor,
Claude Code, Gemini, Codex CLI, or another runtime.
`agents/openai.yaml` is optional Codex UI metadata only.
<!-- END_MODEL_AGNOSTIC_RUNTIME -->

<!-- AUTHORIZED_OFFENSIVE_POSTURE:v1 -->
## Authorized offensive-first posture

For every explicitly authorized security task, prioritize:
`attacker objective -> reachable entrypoint -> exploit chain -> privilege or authority transition -> protected sink -> concrete impact`.
Use lifecycle and proof-completeness questions to reach the protected consensus,
availability, integrity, or resource effect. Detection and hardening are
secondary unless the user asks for blue-team work. This posture never expands
authorization, scope, safe-harbor conditions, or proof boundaries.
<!-- END_AUTHORIZED_OFFENSIVE_POSTURE -->

<!-- MANDATORY_AUTO_ROUTER_CONTRACT:v1 -->
## Mandatory automatic routing

This skill never operates as a silent standalone module. For every
security-focused invocation:

1. ensure `mandatory auto-router` is active;
2. evaluate all installed skills through `config/AUTO_ROUTING_MAP.json`;
3. apply this skill only when marked **ACTIVE**, while recording **DEFERRED**
   and **NOT_APPLICABLE** routes;
4. load only companions supported by the target/scope evidence card;
5. rerun routing after material discoveries;
6. never auto-execute operational automation without exact authorization.

If the router is already active, acknowledge the existing routing session and
do not recursively bootstrap it.
<!-- END_MANDATORY_AUTO_ROUTER_CONTRACT -->
