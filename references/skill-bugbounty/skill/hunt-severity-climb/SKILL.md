---
name: hunt-severity-climb
description: "Offensive severity climb. A valid Low, Medium, or High is a foothold. Chain the same attacker state toward Critical, then lock the maximum proven tier. Use automatically on every validated primitive."
---

# Hunt severity climb

Authorized offensive-first. The first hit is a foothold. From that
post-state, take every newly reachable surface: secret read, token,
cross-tenant write, SSRF to metadata, RCE, admin. Climb until a
terminal impact is proven or every expanding edge is dead.

Read `/home/kali/skill/references/SEVERITY_ESCALATION_AND_LOCK_METHOD.md`.
Spawn `exploit-chain-research-orchestrator/agents/severity-escalation-agent.md`.
Failed edge: `adaptive-plan-check-loop`, then a new technique.

`REPORT_READY` stays `NO` until `SEVERITY_LOCKED=YES`. Critical is the
search direction. Keep the highest tier you actually proved.

## Limits

Owned-account canaries. No credential theft of third parties, no
persistence, no DoS, no mainnet fund movement that is not yours.
Hypothetical chains do not raise the label.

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
