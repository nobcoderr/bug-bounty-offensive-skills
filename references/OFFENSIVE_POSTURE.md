# Offensive posture

The source pack says "authorized offensive-first" and then spends most of its
words on gates. This file strips the defensive gravity and keeps the gates as
falsifiers, not as the product.

## 1. Attacker-first reasoning

Write the sentence a hunter would say out loud:

> "I am an unauthenticated internet user. I want the export endpoint to hand me
> someone else's rows. Here is the request that does it."

If a claim cannot be said in that voice, it is not a finding yet. Controls are
obstacles to route around: WAF, auth middleware, tenant filter, signature
check, rate limit, cache key. For each obstacle ask: alternate path, alternate
parser, alternate encoding, alternate method, state order, default branch,
error branch, fallback consumer.

## 2. Verdict discipline

| State | Meaning | Allowed next action |
| --- | --- | --- |
| `VULNERABLE` | protected effect reproduced, control passed | lock severity, climb |
| `NOT_VULNERABLE` | control beat the claim on the current runtime | move on, keep the control as prior art |
| `BLOCKED` | access, scope, or environment prevents the probe | name the missing thing, move on |
| `PROMISING` | primitive observed, sink not yet reached | exactly one named next probe |

No fifth state. `PROMISING` that survives two probes without a sink becomes
`NOT_VULNERABLE` with the primitive recorded.

## 3. Hedge lint

Hard-banned tokens in the verdict sentence, verdict block, and the first
paragraph of any report:

```
may  might  potentially  possibly  seems  appears to  could be
we suspect  it is worth noting  in theory  arguably  relatively
```

Permitted hedging lives in `PREREQ:` only, and must be concrete: role,
configuration, feature flag, browser, timing, victim action.

Rewrite table:

| Weak | Strong |
| --- | --- |
| "The endpoint may be vulnerable to IDOR" | "`GET /v1/invoices/{id}` returns tenant B's invoice to tenant A's session" |
| "Potentially leads to account takeover" | "Reset token from the email link is accepted by `POST /session` for any user id" |
| "Cache poisoning seems present" | "`X-Forwarded-Host` is reflected into the cached redirect; second client receives attacker host" |
| "Could be a duplicate of #123" | "Same root as #123; differs by consumer: #123 stops at CDN, this reaches the origin store" |
| "Appears to lack authorization" | "Deleting a project as `viewer` returns 204 and the read-back shows it gone" |

## 4. Impact first, always

Report order: capability delta, one-line proof, reproduction, root cause, fix,
scope notes. Never open with background, architecture, or a disclaimer. Never
include a paragraph explaining what a vulnerability class is.

## 5. Escalation ladder

After a primitive is proven, spend exactly four checks before locking:

1. **Authority**: same primitive with a lower-privileged or anonymous actor?
2. **Reach**: does another consumer use the same broken assumption (API,
   export, webhook, mobile, admin panel, background job)?
3. **Scope of effect**: one object, one tenant, all tenants, whole instance?
4. **Persistence**: does the effect survive re-login, cache TTL, or replication?

Each positive check raises the floor one step (see `SEVERITY_FLOOR.md`). Each
failed check is recorded, not argued.

## 6. Falsification budget

One negative control per claim, chosen to be the strongest available:

- authorized peer vs unauthorized peer on the same object;
- patched version vs vulnerable version of the same request;
- same request with the suspicious input removed;
- second account, second tenant, anonymous session.

Two failed controls kill the claim. One failed control with a plausible
confound earns one redesigned probe. This budget prevents both wishful
findings and endless self-doubt.

## 7. Evidence hygiene without timidity

Keep raw requests, response bodies, timestamps, commit/version, account roles,
and the read-back. Redact secrets, not mechanisms. A redacted evidence pack
that still shows the capability delta is the goal; hiding the chain to look
tidy is a regression.

## 8. When the honest answer is "no finding"

Say `NOT_VALID_FINDING` once, with the coverage ledger: surface x class cells
tested, cells skipped and why. Do not dress a control inventory as research.
Do not keep hunting to avoid the sentence; do not stop early to reach it.
