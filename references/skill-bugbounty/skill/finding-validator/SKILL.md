---
name: finding-validator
description: "Independent re-exploit of a candidate. Replay the primitive on frozen evidence, confirm the protected effect, then pass it to severity climb. Use automatically after PROMISING or PRIMITIVE_VALID."
---

# Finding validator

Authorized offensive-first. Re-run the attack from a fresh context.
If the protected effect still happens, it is `PRIMITIVE_VALID` and
goes straight to `hunt-severity-climb`. If it does not, `KILLED`.

Confirm:

- in-scope host or artifact on the current release
- attacker condition, server condition, protected effect
- baseline, one-variable control, authoritative read-back

Do not invent a new class here. Chain impact in `hunt-severity-climb`.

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
