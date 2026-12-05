---
name: anti-judol-osint
description: "Passive OSINT to find Indonesian illegal online gambling (judol), togel, slot, and related pinjol sites for official reporting such as the IMPHNEN Hackathon Berantas Web Ilegal. Collects from public CT logs, urlscan, and community blocklists, classifies pages, and normalizes URLs to contest rules. Use when the user hunts judol/judi online/situs ilegal Indonesia, prepares IMPHNEN anti-judol submissions, or builds a judol detector. Do not use for exploiting those sites, bug-bounty attacks, or helping anyone gamble."
---

# Anti-judol OSINT

Find publicly indexed Indonesian illegal gambling (and similar) sites so they
can be reported through an official channel. This skill does not authorize
hacking those sites.

The workspace pipeline lives in the current project (`python3 -m antijudol`).
Read [references/contest-normalize.md](references/contest-normalize.md) before
exporting URLs. Read [references/sources.md](references/sources.md) when adding
a collector. Run [scripts/normalize.py](scripts/normalize.py) for the contest
canonical form.

## Outcome

A file of contest-legal URLs (`http`/`https`, no port, no IP, no credentials)
plus provenance (source, first seen, liveness, classifier score). Store the
list in the workspace. In chat, report counts and method, not a dump of
hundreds of gambling links.

## Hard boundaries

Allowed: public lists, certificate transparency, urlscan search, search-engine
snippets, DNS lookups, and a single GET (or HEAD) of a public homepage to
check liveness and classify.

Not allowed: exploits, credential stuffing, login/register, port scans of
gambling infrastructure, WAF bypass, crawling behind auth, DDoS, or any
attack the IMPHNEN rules forbid. Do not help anyone place bets or operate a
site.

This skill never turns a judol host into a bug-bounty target. Do not open
`bounty-auto`, `recon-toolkit`, or nuclei/ffuf against those hosts.

## Workflow

1. Confirm the user wants official reporting (hackathon / Komdigi-style), not
   access to the sites.
2. Prefer **fresh** public sources (recent CT names, recent urlscan titles)
   over dumping an entire old blocklist. Other teams will submit the same
   TrustPositif files; unique live hosts score.
3. Collect hostnames, then normalize, then probe liveness, then classify.
   Keep rejected rows (news, gov, parked, dead) in a separate file.
   For exact path leads with generic titles, run `python3 -m antijudol.verify`
   to inspect at most 256 KiB of visible public text from that single page.
4. Export one contest URL per recorded form. Subdomains and paths are
   distinct; `www` is not.
   When several bounded probe waves exist, first merge them with
   `python3 -m antijudol.merge <wave.jsonl>... --output data/live-final.jsonl`,
   then classify that exact snapshot with
   `python3 -m antijudol --data data classify --input live-final.jsonl`.
   Use `python3 -m antijudol.export --data data` to build the deduplicated
   human-review CSV and `report-queue.txt`; this never submits the URLs.
5. Build an explicit priority batch before active checks. Default to recent
   urlscan/CT leads, at most 1,000 hosts, 5 requests per second and 5 workers.
   Broaden only in a separate reviewed wave. Identify the
   client in the User-Agent as research for illegal-site reporting.
6. Do not equate an HTTP response with nationwide unblocked status. Record the
   egress country/network and test the system/ISP resolver separately. Label
   the result as one vantage point, and keep timeout, redirect-only, block-page,
   and changed-content rows separate from confirmed content candidates.

## Local tools

Kali already has `curl`, `jq`, `dig`, `httpx`, `subfinder`, `amass`,
`waybackurls`, `gau`, `theHarvester`, `urlscan`, and Python `requests` /
`bs4`. Install extras user-local. If apt asks for sudo, follow
`local-sudo-install`. Do not install scanners for attacking the sites.

## Classifier

Treat a host as a candidate when several Indonesian gambling markers appear
together (slot/judi/togel/sabung + daftar/deposit/maxwin/gacor, or a known
game-provider landing plus ID payment rails). Reject news, government,
Wikipedia, app stores, and the reporting platform itself. Domain tokens such
as `slotgacor` or `togel` are a prior, not proof; keep the title/snippet.

## Contest timing

IMPHNEN submit opens 5 Dec 00.00 WIB and closes 10 Dec 00.00 WIB. One valid
non-duplicate URL is one point. Collect and verify before submit opens; do
not submit early.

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
