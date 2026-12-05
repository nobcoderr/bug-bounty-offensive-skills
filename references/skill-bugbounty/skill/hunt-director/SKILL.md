---
name: hunt-director
description: "Pick which helper to open first on an official program. Use from bounty-auto."
---

# Hunt director

Authorized offensive-first. Point the swarm at the highest-impact
reachable attacks. `hunt-orchestrator` fires the lanes. The parent owns
`REPORT_READY`.

## Order

Critical first: RCE, auth bypass, ATO, IDOR cross-tenant, SSRF to
cloud metadata, reentrancy with asset movement, then high, medium, low.

Open without being asked: `valid-bug-hunt`, `target-system-model`,
`hunt-scope-exhaustion`, `hunt-orchestrator`, `corpus-writeup-transfer`,
`nobcoder-writeup-transfer`, `payload-forge`, `payloadsallthethings`,
`adaptive-plan-check-loop`.
Use `oss-scanner` when the asset is GitHub source.

## Lanes

Each lane is an attack question: entry, privilege change, protected
effect.

- `hunt-reentrancy` on callbacks, hooks, external calls, contracts
- `hunt-logic-vulnerability` on money, entitlement, state machines
- every other reachable `hunt-*` class
- `corpus-writeup-transfer` to land paid writeup methods on this target
- `nobcoder-writeup-transfer` to land methods from `github.com/nobcoderr/writeup`
- `hunt-scope-exhaustion` so one empty asset never ends the hunt
- `payload-forge` to create and mutate bypass/SQL/XSS/SSTI payloads
- `payloadsallthethings` to land swisskyrepo methods on this host
- `oss-scanner` on GitHub/OSS assets
- `finding-validator` then `hunt-severity-climb` on survivors

Load a class only after the surface exists. If a specialist is missing,
build it with `capability-gap-skill-builder` and keep attacking.

```text
PROGRAM=
SCOPE=
ATTACKER_POSITION=
OBJECTIVE=
LANES=
NEXT_ORCHESTRATOR_WAVE=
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
