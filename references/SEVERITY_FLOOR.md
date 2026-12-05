# Severity floor by demonstrated capability

Floor = the minimum severity the proof already earns. It is not CVSS and not a
program payout guess. Climb from here; never report below it.

| # | Demonstrated capability | Floor | Typical escalate-to |
| --- | --- | --- | --- |
| 1 | Pre-auth code execution on a shared runtime | Critical | full instance, data at rest |
| 2 | Auth bypass to another named user's account | Critical | admin, all tenants |
| 3 | Cross-tenant read of PII / private objects at scale | High | Critical if funds or credentials |
| 4 | SQL injection with read of another table | High | Critical on write/filesystem |
| 5 | SSRF that reaches cloud metadata credentials | High | Critical if the creds are broad |
| 6 | One request terminates or stalls the service | High | Critical if the whole fleet cycles |
| 7 | JWT / session forgery with a weak or confused verifier | High | Critical with admin claims |
| 8 | Stored XSS executing in another user's session | Medium | High on admin session or token theft |
| 9 | IDOR on a single non-sensitive object | Medium | High for invoices, PII, exports |
| 10 | Privilege escalation viewer -> editor within a tenant | Medium | High if it crosses tenant |
| 11 | Cache poisoning of a shared response | Medium | High when it serves auth pages or JS |
| 12 | Race condition that exceeds a business limit | Medium | High when it moves money or stock |
| 13 | Arbitrary file read | Medium | High with secrets or config |
| 14 | Open redirect from a trusted origin | Low | Medium when used in OAuth/token flow |
| 15 | Reflected XSS, self-only | Low | Medium behind a login other users hit |
| 16 | Missing rate limit on login | Low | Medium when it enables credential stuffing |
| 17 | Information disclosure with no capability | Low | Medium when it leaks a token or version pivot |
| 18 | Subdomain takeover, unused host | Low | Medium when cookies or OAuth redirects use it |
| 19 | DoS requiring sustained load | Low | Medium when a single request stalls the service |
| 20 | Verbose error / stack trace | Info | Low when it leaks paths, queries, or secrets |
| 21 | Security header or TLS nit | Info | none |

## Escalation math

Each proven escalation check in `OFFENSIVE_POSTURE.md` section 5 adds one
step: Low -> Medium -> High -> Critical. Two checks may both apply; a proven
cross-tenant path alone justifies one step, not two. Environment ceilings
(sandboxed updater, dev-only build, program hard cap) cap the result and are
recorded as the reason.

## Anti-deflation rules

- A capability the attacker already had is not a finding: compare against the
  attacker's starting role, not against anonymous.
- A control that exists but is bypassable does not lower severity; the bypass
  is the proof.
- "Only affects logged-in users" does not lower severity below Medium when the
  effect is cross-user.
- A duplicate keeps the severity it would have had; only the payout changes.
