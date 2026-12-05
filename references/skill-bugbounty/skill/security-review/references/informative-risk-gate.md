# Informative-risk gate

Use this after technical validity and before `REPORT_READY`. It prevents a
working laboratory primitive from being promoted when the program can
reasonably classify it as hardening, unsupported configuration, expected trust,
or zero incremental impact.

## Evidence axes

Score each independently; never let one substitute for another.

1. **Technical validity** — the current release reproducibly reaches the exact
   terminal state with a one-variable control.
2. **Program relevance** — separately evaluate program, asset, component,
   command/endpoint, feature/build state, testing method, and impact. Every
   layer must be in scope; an eligible repository does not override an excluded
   command or method. The affected configuration must be `PROVEN_DEFAULT`, `PROVEN_DEPLOYED`, or
   `EXPLICITLY_ELIGIBLE`. `SUPPORTED_ONLY` is insufficient without an explicit
   policy or maintainer statement covering that topology.
3. **Security boundary** — cite the program's code, documentation, policy, or
   maintainer statement that the bypassed control is intended to resist the
   stated attacker. A best-practice expectation is not enough.
4. **Incremental capability** — compare prerequisites with the authoritative
   post-state. The attacker must gain a protected action, identity, persistence,
   scope, or availability effect not already available through an equivalent
   intended path.
5. **Prior art** — record public results and private knowledge separately.
   `KNOWN_UNREVIEWABLE` means a private duplicate exists but its full rationale
   and evidence cannot be inferred.

## Kill or block conditions

- Any explicit exclusion at the command, endpoint, feature, build-state,
  testing-method, or impact layer. Return `KILL_SCOPE_<REASON>`; do not retain
  `REPORT_READY` merely because the parent repository is listed in scope.
- The live official policy contradicts a local scope snapshot. The live policy
  wins; update the snapshot and invalidate affected candidate memory.
- `SUPPORTED_ONLY` deployment with no explicit eligibility evidence.
- The claimed attack requires an operator to bypass a documented trusted proxy
  or disable the control being evaluated.
- The prerequisite credential already grants an equivalent protected action
  and the post-state adds no durable or cross-boundary capability.
- Impact exists only as scanner output, policy preference, version banner, or
  source argument without current-release terminal behavior.
- The duplicate source is private and the candidate cannot establish a distinct
  root cause or consumer. Mark duplicate risk; do not invent unseen rationale.

## Case lesson: HackerOne #4264232

The visible report card proves #4264232 was closed as `Duplicate` of private
#3650512. The user-provided duplicate metadata identifies #3650512 as
`Informative`, Low 2.7, titled "API Key IP Allowlist Bypass via Untrusted
X-Forwarded-For / X-Real-IP Header Spoofing." This establishes known identical
prior art and the source substate, but not the source report's hidden triage
reasoning.

The strongest evidence-backed explanation is deployment relevance: #4264232
proved a direct header-preserving Helm `LoadBalancer`, explicitly stated that
default EKS ingress sanitizes the headers, and left SDF deployment parity
unknown. Treat that explanation as an inference unless the private report's
triage comment or a maintainer statement is supplied.

Therefore:

- keep #4264232's status `Duplicate`, not `Informative`;
- record the duplicate source as `Informative` from the visible metadata;
- do not infer that the laboratory primitive failed technically;
- block novelty because the root-cause title is identical;
- challenge deployment/default eligibility and incremental capability before
  promoting similar configuration-dependent findings.

Return `INFORMATIVE_RISK=HIGH` or `UNKNOWN` whenever program relevance,
security boundary, or incremental capability is `FAIL`/`BLOCKED`.
