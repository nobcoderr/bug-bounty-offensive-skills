---
name: security-review
description: "Independently judge a frozen bug-bounty candidate for scope, current-release reachability, exploit-chain continuity, concrete impact, duplicate risk, severity, and triager-proof report readiness. Use after discovery and manual reproduction; do not use it to generate findings or self-certify the discovering agent."
---

# Security review

Use this as the clean skeptical pass for `valid-bug-hunt`. Activate
`mandatory-auto-router` and `bug-bounty-auditor`, then review frozen raw
evidence without the scout's persuasive narrative or requested severity.

## Inputs

Require the official program policy and scope snapshot, current release or
deployment identity, attacker/server conditions, raw request-response or local
test evidence, chain-edge ledger, baseline, one-variable negative control,
before/after authoritative state, reproduction count, cleanup, and prior-art
ledger. Also require the program-defined security boundary and evidence that
the exact affected configuration is deployed, default, or explicitly eligible.
Missing evidence stays missing; never fill it with model agreement.

Apply scope as layered predicates, not a repository label:

`program -> asset -> component -> command/endpoint -> feature/build state -> testing method -> impact`

Every layer must pass. An in-scope repository never overrides an exclusion on
offline commands, test files, private operator endpoints, experimental flags,
third-party consumers, or the chosen testing method. Re-read the live official
policy after technical validation and immediately before `REPORT_READY`; a
stale local scope note cannot override it.

Before returning a verdict, read
[`references/informative-risk-gate.md`](references/informative-risk-gate.md).
When delegation is authorized, invoke
[`agents/informative-risk-reviewer.md`](agents/informative-risk-reviewer.md) as
a separate falsifier. Otherwise perform the same role in the current agent.

## Review questions

Return `PASS`, `FAIL`, or `BLOCKED` for each:

1. Do the exact asset, component, command/endpoint, feature/build state,
   testing method, and claimed impact each pass the current policy independently?
2. Is the observed component/version/configuration reachable on the current
   production, mainnet, or stable-release path?
3. Does each chain output capability exactly satisfy the next edge's
   prerequisites with continuous identity, privilege, state, and environment?
4. Does the negative control distinguish the claimed root cause from expected
   behavior, harness error, or an equivalent authorized path?
5. Is there an unauthorized protected effect with authoritative read-back and
   a nonzero attacker capability delta?
6. Was the result independently and manually reproduced using owned accounts,
   data, fixtures, or harmless canaries, followed by cleanup?
7. Did the prior-art pass cover semantic root cause and fix lineage across
   open/closed issues, open/closed/merged PRs, discussions, advisories/CVEs,
   commits, changelog, releases, official docs, maintainer comments, known
   issues, and public program reports?
8. Is the severity the maximum demonstrated impact rather than the maximum
   narrated impact, with every realistic escalation edge proven, falsified, or
   explicitly blocked?
9. Can a triager reproduce the same terminal effect from the evidence alone?
10. Does the report cross a program-recognized security boundary on a deployed,
    default, or explicitly eligible configuration, rather than only a possible
    self-hosted topology or hardening preference?
11. Is the demonstrated post-state materially stronger than the attacker's
    already-held capability, and is the effect not dependent on an operator
    disabling or bypassing a documented trust boundary?

## Verdict

Only return `REPORT_READY=YES` when all of these are present:

- `STRONG=YES`
- `MANUALLY_CONFIRMED=YES`
- `SEVERITY_LOCKED=YES`
- `TRIAGER_PROOF=PASS`
- `PROGRAM_RELEVANCE=PASS`
- `SURFACE_ELIGIBILITY=PASS`
- `INFORMATIVE_RISK=LOW|MEDIUM`
- `PRIOR_ART_COMPLETE=YES`
- `DUPLICATE_RISK=LOW|MEDIUM`
- `ALL_ESSENTIAL_CHAIN_EDGES_PROVEN=YES`

Otherwise return `REPORT_READY=NO`, the exact blockers, the minimum next
falsifiable question, and any `KILL` reason. A scanner hit, source-only
argument, CVE/banner match, theoretical bridge, missing release identity,
missing control, missing protected read-back, supported-only deployment without
eligibility evidence, or zero incremental attacker capability cannot pass.
If any layered scope predicate is an explicit exclusion, return a terminal
`KILL_SCOPE_<REASON>` even when the technical primitive is valid.

Keep status axes separate. `Duplicate` means the program matched prior art; it
does not prove the duplicate source was valid, invalid, or Informative. An
inaccessible private duplicate is `PRIVATE_PRIOR_ART=KNOWN_UNREVIEWABLE`, never
an invented root cause. If the source report is Informative, record that fact
only when directly visible; then independently determine whether the current
candidate has the same missing boundary, deployment, or capability delta.

Hermes may be used only as a passive secondary evidence analyst through
`/home/kali/skill/prompts/HERMES_PASSIVE_EVIDENCE_ANALYST.md`. Hermes cannot
access a target, proxy, credentials, execute candidates, assign `STRONG`, or
override this verdict.

Do not send traffic, install tools, mutate external state, or submit reports
from this skill. If new target evidence is necessary, return `BLOCKED` and a
single exact verifier question to the parent campaign.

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
