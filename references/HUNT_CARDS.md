# Hunt cards

Ordered by what HackerOne actually paid for in the local 15,491-report corpus
(see `HUNT_QUEUE.md`). Each card is a probe plan, not a lesson.

## 1. Authorization / IDOR / BOLA

Entrypoints: every path segment, body field, header, and GraphQL argument that
names an object, tenant, org, workspace, or file. Export, share, invite,
webhook, attachment, invoice, admin impersonation.
Break: swap the identifier while keeping the victim's session; try the
unauthenticated session against a known id; try the id from a sibling endpoint
that does no check; try uuid-version downgrade and numeric coercion.
Oracle: victim-owned object body returned to attacker session, then the victim's
own read-back proves identity. Control: same id, authorized account.
Escalate: bulk export, cross-tenant listing, write/delete, admin object.

## 2. Authentication and account recovery

Entrypoints: login, reset, magic link, OTP, MFA enroll/disable, email change,
OAuth callback, session refresh, device trust.
Break: token reuse after use, token bound to nothing, reset token issued for
attacker email but consumed for victim, OTP comparison on a truncated field,
MFA checked only in UI, concurrency on the second factor.
Oracle: attacker ends in victim's authenticated session; read a victim-only
field. Control: same flow with attacker's own account.
Escalate: pre-auth (password reset first), admin session, all sessions.

## 3. XSS (reflected, stored, DOM)

Entrypoints: search, error echoes, profile fields, filenames, comments, PDF and
email renderers, markdown, rich text, JSON embedded in script, `innerHTML`
sinks, template variables.
Break: context escape (`<`, `"`, `'`, `</script>`, backtick), attribute vs text
vs script vs URL context, double decoding, sanitizer bypass via secondary
consumer (mail client, mobile webview), DOM clobbering.
Oracle: payload executes in a second user's browser session, not the tester's;
document.cookie or a beacon proves the origin.
Escalate: stored and cross-user, admin panel, token in localStorage, CSP bypass.

## 4. SQL / NoSQL injection

Entrypoints: filters, sort, search, pagination, report builders, admin query
consoles, JSON operators, `$where`, ODM casts.
Break: quote and boolean pairs, numeric context, order-by, LIKE, array vs
scalar, operator injection (`$ne`, `$gt`) where a string is expected.
Oracle: differential response plus time delay, then UNION or error-based read of
a table the endpoint never shows.
Escalate: write, file read, second-order via stored value, stacked queries.

## 5. SSRF

Entrypoints: image/avatar fetch, webhook test, PDF and screenshot renderers,
importers, URL previews, RSS, OAuth discovery, proxy params.
Break: internal RFC1918, `127.0.0.1`, IPv6 bracket forms, decimal IP, redirect
to internal, DNS rebinding, scheme smuggle (`file:`, `gopher:`), host header
injection into the fetcher.
Oracle: response body reflected, or timing/status differential on a known
internal port, or cloud metadata JSON in the output.
Escalate: IMDS credentials -> cloud API calls, internal admin panel, internal
service RCE.

## 6. Code injection, SSTI, deserialization

Entrypoints: template previews, report builders, expression fields, rules
engines, `eval` in search, YAML/JSON/pickle/Java/Marshal deserialization,
plugin manifests, formula fields.
Break: arithmetic in a template (`{{7*7}}`), string concat into a template,
gadget reachable from the deserialized type, classpath/autoload surprises.
Oracle: evaluated result in the response, or a side effect (DNS, file write).
Escalate: sandbox escape -> `exec`, object graph -> file read, RCE in worker.

## 7. Path traversal, file read, upload

Entrypoints: download endpoints, attachment names, archive extraction, theme
and plugin loaders, log viewers, `path=` params, multipart filenames.
Break: `../`, encoded and double-encoded, absolute path, null byte, symlink in
archive, Windows separators, case folding, canonicalization after check.
Oracle: known file content (hostname, `/etc/passwd`, config) in the response.
Escalate: config with secrets, source read -> new sink, archive -> overwrite.

## 8. Business logic and race

Entrypoints: coupons, refunds, wallet/balance, plan change, seats, inventory,
voting, trial abuse, invite caps, referral credit.
Break: apply twice, apply across currencies, negative quantity, integer
overflow, state machine skip (cancel -> refund -> cancel), concurrent double
spend with 20 parallel requests, idempotency key reuse.
Oracle: authoritative balance/entitlement read-back differs from the invariant.
Escalate: money, stock, unlimited quota, permanent free plan.

## 9. Cache, CDN, host header

Entrypoints: any unauthenticated GET behind a CDN, redirects built from Host or
X-Forwarded-*, 404 pages, i18n and device detection, JS/CSS with query params.
Break: unkeyed header reflected into cacheable response, path normalization
mismatch, cache deception (`/account.css`), parameter cloaking, fat GET.
Oracle: second client (different cookie) receives the poisoned response;
`X-Cache: HIT` plus the attacker value.
Escalate: stored XSS served from cache, auth page poisoned, API JSON cached.

## 10. JWT, OAuth, SAML

Entrypoints: token issue and verify, refresh, JWKS fetch, `alg` handling, OAuth
`redirect_uri`, state, PKCE, SAML assertion parsing, signature wrapping.
Break: `alg:none`, HS256 with a public key as secret, kid path traversal,
JWKS injection, redirect_uri suffix match, missing state, assertion replay,
comment truncation in XML.
Oracle: forged token accepted by a protected endpoint; code lands on attacker
origin with a valid session.
Escalate: admin claim, cross-tenant, full SSO bypass.

## 11. CSRF and clickjacking

Entrypoints: state-changing POST/PUT/DELETE with cookie auth, JSON endpoints
accepting `text/plain`, OAuth consent, email change, MFA disable.
Break: token absent, token not bound to session, token reusable, SameSite not
set, GET performs the change, method override header, content-type confusion.
Oracle: second account performs action without interaction; read-back shows it.
Escalate: email/password change -> ATO, admin action, full account delete.

## 12. GraphQL, gRPC, hidden API

Entrypoints: `/graphql`, introspection, persisted queries, batch endpoints,
mobile API versions, internal `/api/v2` uncovered by JS, websocket channels.
Break: introspection on in prod, field-level authz missing on nested node,
batch alias bypass of rate limit, depth and cost abuse, `__typename` leaks,
schema stitching exposing internal mutation.
Oracle: field another role cannot see appears in the response; mutation by a
viewer succeeds.
Escalate: admin mutation, cross-tenant node, mass data pull.

## 13. Information disclosure

Entrypoints: errors, debug pages, source maps, `.git`, backups, Swagger,
actuator, metrics, CI logs, public buckets, JS bundles, API responses with
over-broad serializers.
Break: force a 500 and read the stack, guess artifact names, decode sourcemaps,
diff serializer output against the UI.
Oracle: a secret, internal host, or other user's data appears where it should
not. No capability -> Low unless the secret unlocks one.
Escalate: leaked token/credential -> live capability, version -> known CVE.

## 14. CORS, postMessage, window.opener

Entrypoints: API with `Access-Control-Allow-Origin`, OAuth popups, embedded
widgets, `postMessage` handlers, `target=_blank` links.
Break: origin reflection with credentials, null origin, suffix match
(`evil-example.com`), wildcard with credentials, postMessage without origin
check, opener access to `location`.
Oracle: attacker page reads the authenticated JSON response or navigates the
victim tab.
Escalate: token exfil from a JS-readable response, OAuth code theft.

## 15. Resource consumption / DoS

Entrypoints: regex input, zip and image decode, XML entity expansion, pagination
without cap, deep GraphQL, unbounded export, large multipart.
Break: catastrophic backtracking, billion laughs, decompression bomb, 10k-deep
JSON, `limit=1e9`, repeated expensive search.
Oracle: response time and memory on a single request, not sustained load.
Escalate: whole-service stall, per-tenant quota exhaustion.

## 16. CI/CD and supply chain

Entrypoints: GitHub Actions on `pull_request_target`, fork PRs, cache keys,
artifacts, `workflow_run`, publish steps, Docker layers, npm scopes,
dependency confusion, lockfile drift.
Break: untrusted code with a writable token, secret exposed to fork, cache
poisoning across branches, artifact swap before publish, `latest` tag drift.
Oracle: attacker-controlled commit changes what ships, or reads a secret.
Escalate: registry publish rights, production deploy, signing key.
