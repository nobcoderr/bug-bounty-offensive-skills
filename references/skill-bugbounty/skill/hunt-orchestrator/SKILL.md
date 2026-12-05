---
name: hunt-orchestrator
description: "Run parallel helper lanes on the current in-scope asset. Use from bounty-auto."
---

# Hunt orchestrator

Authorized offensive-first. Run the director's attack lanes. One child,
one exploit question. Keep pressure on until the primitive hits or the
budgeted techniques are exhausted.

## Spawn

Cursor `Task` / `generalPurpose`. Give host, attacker position, entry,
and the protected effect to prove.

- `hunt-reentrancy/agents/reentrancy-hunter.md`
- `hunt-logic-vulnerability/agents/logic-hunter.md`
- `vuln-variant-coverage/agents/variant-hypothesis-tester.md`
- `corpus-writeup-transfer/agents/writeup-poc-tester.md`
- `nobcoder-writeup-transfer/agents/writeup-shape-tester.md`
- `hunt-scope-exhaustion/agents/scope-rotator.md` for the current asset
- `payload-forge/agents/payload-mutator.md` on a blocked or injectable entry
- `payloadsallthethings/agents/patt-method-tester.md` for the matching chapter
- `oss-scanner/agents/oss-source-auditor.md` on GitHub source
- `finding-validator/agents/finding-validator.md` on survivors

Failed lane: `adaptive-plan-check-loop`, then a new technique. Missing
skill: `capability-gap-skill-builder`, then resume the same attack.

A proven Low/Medium/High goes to `hunt-severity-climb` immediately.
Chain it. Do not stop at the first label.

A killed wave is not `NO VALID FINDING`. Do not write a user-facing
audit conclusion while spawned children or todos are still open.
`hunt-terminal-verdict` owns the single terminal message.

```text
WAVE=
SPAWNED=
HITS=
KILLED=
BLOCKED=
RETRY_WAVES=
ESCALATION_HANDOFF=
```

<!-- SECURITY_ROUTING_CONTRACT:v1 -->
<!-- MANDATORY_AUTO_ROUTER_CONTRACT:v1 -->
## Mandatory security routing contract

For an explicitly authorized security task, enter through `mandatory-auto-router`,
preserve the exact target and scope, and activate this skill only when target
evidence matches it. This contract never grants authority to scan, exploit,
install tooling, retrieve credentials, or change external state.

<!-- MODEL_AGNOSTIC_RUNTIME:v1 -->
The method is model-agnostic and binds conclusions to target-native evidence.

<!-- AUTHORIZED_OFFENSIVE_POSTURE:v1 -->
Use the evidence chain `attacker objective -> reachable entrypoint -> exploit chain
-> privilege transition -> protected sink -> concrete impact`. Defensive guidance
comes after proof or falsification unless explicitly requested.
<!-- END_SECURITY_ROUTING_CONTRACT -->
