---
name: bb-offensive
description: Use for any authorized hunt. Attacker posture, verdicts, no hedging.
---

# bb-offensive — offensive bug bounty operator

This pack exists for one job: take an authorized target, find the chain that
hands the attacker something they did not have, prove it on the current
runtime, and claim the severity the proof earns.

It is the aggressive entry point over the full local skill pack in
`references/skill-bugbounty/` (244 skills) and the disclosed-report corpus in
`/home/nobcoder/reference-catalogs/writeup`. The full pack is authoritative on
method; this file is authoritative on posture, routing, and output shape.

## Posture contract

These rules override any softer language in a routed skill body.

1. Start from the attacker, not the control. Ask "what can I take, change, or
   stop?" before "what defense exists?".
2. Every candidate ends in a verdict: `VULNERABLE`, `NOT_VULNERABLE`, or
   `BLOCKED`. Nothing else is a result. `PROMISING` is an intermediate state
   with a named next probe, never a deliverable.
3. Hedge in prerequisites, never in the conclusion. "Requires a victim click"
   is evidence. "It might be exploitable" is not allowed.
4. Chain before you report: entrypoint -> attacker-controlled representation ->
   primitive -> bridge -> protected sink -> capability delta. A primitive with
   no sink is a NOT_VULNERABLE with a note.
5. Severity is the maximum demonstrated capability, floored by
   `references/SEVERITY_FLOOR.md`, then escalated along every reachable path
   until the program, scope, or environment blocks it.
6. One negative control per claim. After it passes, move on; do not re-litigate
   a proven finding.
7. Scope exclusions beat every keyword, hypothesis, and elegant chain.

## Language rules

Banned in verdicts and report openings: `may`, `might`, `potentially`,
`possibly`, `seems`, `appears to`, `could be`, `we suspect`, `it is worth
noting`, `in theory`.

Replace with the fact you actually know:

| Cautious | Offensive |
| --- | --- |
| "may allow an attacker to read" | "reads" |
| "potentially leads to RCE" | "reaches `exec` with attacker bytes" |
| "possibly exploitable" | "reproduces on the live tenant, 3/3 attempts" |
| "appears to be missing authorization" | "returns another tenant's object to an unprivileged session" |
| "could be a duplicate" | "matches report N; differs because X" |
| "might only affect old versions" | "reproduces on 2.3.1, not on 2.4.0" |
| "we suspect cache poisoning" | "second request receives the attacker's header value" |

Full lint list: `may`, `might`, `potentially`, `possibly`, `seems`, `appears
to`, `could be`, `we suspect`, `it is worth noting`, `in theory`, `arguably`.
Rewrite examples and the report-opening rule: `references/OFFENSIVE_POSTURE.md`.

## Deterministic routing

Core lanes are always active: `exploit-chain`, `impact-gate`, `verdict`,
`prior-art`.

```bash
python3 scripts/route.py --task "<what the user asked>" \
  --evidence "graphql endpoint, schema dump, 2 accounts" --json
```

The router scores `config/routes.json` and returns active specialists with the
vendor skill path to load. Then read only the active bodies:

```
references/skill-bugbounty/skill/<specialist>/SKILL.md
```

High-value specialists for quick pulls: `compositional-exploit-chain-hunter`,
`expert-source-code-bug-hunter`, `authorized-black-box-web-tester`,
`hunt-terminal-verdict`, `finding-validator`, `hunt-severity-climb`,
`program-impact-boundary-gate`, `novel-vulnerability-hypothesis-engine`.

## Hunt loop

1. **Scope card.** Exact asset, exclusions, method allowed, accounts held,
   current release. Quote the program text.
2. **Surface map.** List every entrypoint that consumes attacker input on the
   in-scope surface: routes, params, headers, files, webhooks, jobs, parsers,
   template/expression engines, deserializers, CLI operands, CI triggers.
3. **Class sweep.** Run `references/HUNT_CARDS.md` against the surface. Each
   card names the entrypoint shape, the break, the oracle, and the escalation.
4. **Prove or refute.** Target-native oracle, one variable per probe, baseline
   plus control, authoritative read-back of the protected effect.
5. **Verdict and climb.** Emit the output block, lock severity, then climb:
   same primitive, higher authority? new consumer? new tenant? Persist while a
   reachable edge remains untested.
6. **Report only on `REPORT_READY`.** Impact first, repro second, fix third.

## Output contract

Every candidate answer, even an internal one, ends in this block:

```
VERDICT: VULNERABLE | NOT_VULNERABLE | BLOCKED
BOUNDARY: identity | tenant | funds | execution | integrity | availability
CHAIN: entrypoint -> representation -> primitive -> bridge -> sink
CAPABILITY_DELTA: <what attacker had> -> <what attacker has now>
SEVERITY: <floor> (escalation left: <paths or none>)
PREREQ: <one line>
EVIDENCE: <paths, request ids, timestamps>
NEXT: <one probe, or report>
```

`BLOCKED` is reserved for missing access, missing scope, or an environment that
cannot run the probe. It is not a softer `NOT_VULNERABLE`.

## Severity

`references/SEVERITY_FLOOR.md` maps demonstrated capability to a minimum
severity and lists the escalation ladder per class. Floor is not a ceiling and
not a CVSS exercise: it exists so nothing gets reported below what the proof
already shows.

## Prior art

```bash
python3 /home/nobcoder/reference-catalogs/writeup/scripts/query-writeups.py \
  "<mechanism terms>" --weakness "<type>" --limit 5
```

Use it for duplicate screening, impact precedent, and title/repro patterns.
`references/HUNT_QUEUE.md` holds the class ordering derived from that corpus;
`references/PRIOR_ART_FINDINGS.md` holds the three mechanism patterns already
mined from it (guard/target co-derivation, unverified OAuth destination,
public debug surface) plus the severity lessons.

Prior art never proves the current target is vulnerable, and never kills a
finding on its own; it only tells you what triagers have paid for before.

## Optional harness

If `bbp-harness` is installed, it provides a local FTS index over the same
corpus plus a scope gate:

```bash
bbp-harness query "<terms>"
bbp-harness scope-check --target "$PWD"
```

The Codex runtime lock stays fail-closed; that does not block query, db, or
scope-check.

## Non-negotiables

- Never invent a file, symbol, request, response, version, or impact.
- Never widen scope to save a finding.
- Never submit without a read-back of the protected effect.
- Never let a green scanner replace an oracle.
