# Prior-art findings from the local corpus

Read 2026-12-06 against `hackerone-reports/data.csv` (15,491 reported
findings, 3,298 with a bounty, commit b9433b58). Local file coverage is
partial: 1,372 of 16,330 writeup files carry a body, 622 of those are
substantial. Treat titles and metadata as the reliable signal, bodies as
bonus depth.

## What the corpus says to hunt first

| Signal | Number | Read |
| --- | --- | --- |
| Information disclosure | 1,471 (9.5%) | noisy, but 278 paid; secrets with capability |
| XSS (all variants) | 2,520 (16.3%) | stored pays 5x reflected; admin session is the prize |
| Access control / IDOR / privesc | 1,635 (10.6%) | highest paid total after info disclosure |
| Authentication | 794 (5.1%) | reset, OTP, SSO, disabled-account paths |
| Business logic | 399 (2.6%) | small volume, low duplicate pressure |
| SSRF | 297 (1.9%) | 93 paid, metadata credentials are the money shot |

Top paid single finding in the corpus: $50,000, Shopify, GitHub access token
exposure. Most expensive recurring themes: auth/access control on GitLab and
PayPal, SSRF on Shopify, HackerOne and Dropbox.

## Pattern 1 — the guard and the target are derived from the same input

WordPress, `POST /wp/v2/media/<id>/finalize` (report 3931777, Path Traversal,
critical): attacker strings land verbatim in `_wp_attachment_metadata`. The
`$backup_sizes` branch of `wp_delete_attachment_files()` derives both the file
to delete and the directory used to confine the delete from `$meta['file']`.
Containment therefore compares the target against a directory the attacker
chose; the guard is a no-op and an Author deletes any file on disk (site
takeover, CVE-2018-12895).

Hunt for it: every "base dir + relative path" check where both sides can be
influenced by the same stored metadata. Ask which value the check trusts and
who wrote it. Variants: archive extraction roots, theme/plugin loaders, cache
key prefixes, upload finalizers.

## Pattern 2 — credential issued to a destination nobody verified

Basecamp, `launchpad.37signals.com` (report 3955956, Improper Authentication,
critical claim): `POST /integrations` accepts an attacker-chosen `redirect_uri`
with no ownership proof; exact matching happens only at authorize time; the
legacy implicit grant is still on, so the victim-bound `access_token` is
delivered in the URL fragment to the unverified redirect. Demonstrated read,
rename and delete on the victim's Basecamp projects. Root cause is
registration-time trust, not the phishing narrative.

Hunt for it: client registration endpoints, wildcard or suffix matching,
loopback and custom-scheme redirects, token-in-fragment grants, `state` absent,
`redirect_uri` compared after decoding. Then prove capability on the resource
server, not just "a token leaked".

## Pattern 3 — public debug surface with an attacker-controlled language

Arc Network public RPC (report 3966160, Uncontrolled Resource Consumption,
$10,000): `debug_traceCall` / `debug_traceTransaction` expose a JavaScript
tracer (Boa 0.21.x) with no auth, timeout, memory cap, or result-size cap.
One request aborts the worker: parser stack overflow -> native SIGABRT that
`catch_unwind` cannot intercept, plus a GC-finalizer `BorrowMutError` panic;
`regress` regex has no backtracking limit; `toHex` iterates a native 4 GiB
length. Memory-safe Rust meant no RCE claim was available, so the report
claimed exactly sustained unauthenticated DoS and nothing more.

Hunt for it: `debug_*`, actuator, pprof, admin JSON, rules engines, tracers,
template or expression engines reachable without auth. Check the three caps
(time, memory, output size) and whether panic containment actually holds for
stack overflow and finalizers.

## Pattern 4 — recent paid titles name the mechanism

Sampling paid reports with the highest ids (newest): password-reset token
reaches Datadog RUM and Segment page events (HackerOne, 4071670 / 4000185);
disabled account's API key still works on `/rest/` routes (BMO, 4000084);
stored XSS via a tooltip that re-parses a sub-size filename (WordPress
Pontoon, 3988961); unauthenticated employee-only Checkout Blocks endpoints
expose merchant data (3954327); revoked deployment collaborator regains
access after re-invite (3852102); JWT algorithm confusion (8x8, 3800870);
IDOR on `reference.json` (3862641).

Use titles as the query: search the corpus for the endpoint shape, not the
bug class. `query-writeups.py "password reset token" --limit 10`.

## Severity lessons applied to the floor table

- Single-request process kill is High even though "DoS" sounds Low (Arc).
  Sustained-load-only DoS stays Low. Both are now explicit rules.
- Cross-tenant read starts High; write or funds moves it to Critical.
- A high CVSS claim without a lower-privilege demonstration does not raise the
  floor. Prove the capability delta, then claim.

## Query recipes

```bash
python3 scripts/query-writeups.py "oauth redirect_uri" --limit 8
python3 scripts/query-writeups.py "password reset" --program gitlab --json
python3 scripts/query-writeups.py "stack overflow" --weakness "Uncontrolled Resource Consumption"
```

Open the three closest local files, record mechanism, prerequisites, impact,
and why the current target differs. Do not let a match decide the verdict.
