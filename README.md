# bb-offensive

Offensive, verdict-first bug bounty skill for Hermes Agent, built on top of
[`nobcoderr/skill-bugbounty`](https://github.com/nobcoderr/skill-bugbounty)
and the local HackerOne writeup corpus.

The full 244-skill research pack is vendored under
`references/skill-bugbounty/` and loaded on demand. This repository adds the
part the pack leaves implicit: attacker posture, deterministic routing, a
closed verdict taxonomy, and a severity floor engine that refuses to deflate
proven impact.

## What it does

- `scripts/route.py` — scores `config/routes.json` against a task and observed
  evidence, returns the specialists to load. Deterministic, network-free.
- `scripts/verdict.py` — turns a demonstrated capability into a verdict block
  (`VULNERABLE` / `NOT_VULNERABLE` / `BLOCKED`) and a severity floor with an
  explicit escalation ladder and environment ceilings.
- `references/HUNT_CARDS.md` — 16 probe plans by class.
- `references/SEVERITY_FLOOR.md` — capability to minimum severity, plus
  anti-deflation rules.
- `references/HUNT_QUEUE.md` — class ordering derived from 15,491 disclosed
  HackerOne reports.
- `references/PRIOR_ART_FINDINGS.md` — three mechanism patterns mined from the
  corpus (guard/target co-derivation, unverified OAuth destination, public
  debug surface) with report links.

## Install (Hermes)

```bash
cp -a . ~/.hermes/skills/codex-imports/bb-offensive
python3 ~/.hermes/skills/codex-imports/bb-offensive/scripts/test_offensive_posture.py -v
```

Python 3.11+ and the standard library only. The writeup corpus is expected at
`/home/nobcoder/reference-catalogs/writeup`; edit the paths in
`scripts/build_hunt_queue.py` and `SKILL.md` if yours differs.

## Verify before trusting it

```bash
python3 scripts/test_offensive_posture.py -v   # 35 posture contracts
python3 scripts/route.py --check               # every route resolves
python3 scripts/route.py --task "IDOR on invoices export" \
  --evidence "two accounts, object id, second tenant"
python3 scripts/verdict.py --capability "SSRF reaching cloud metadata credentials"
```

The test suite checks the posture claims by executing them: hedge lint on the
emitted verdict, severity floors and ceilings, router determinism, refusal to
activate on a single weak keyword, and consistency between the severity table
and its machine-readable twin.

## Layout

```
SKILL.md                     entry point and posture contract
config/routes.json           router table
config/severity_floor.json   machine-readable severity floors
scripts/route.py             deterministic router
scripts/verdict.py           verdict + severity engine
scripts/test_offensive_posture.py
scripts/build_hunt_queue.py  regenerates HUNT_QUEUE.md from the corpus
references/                  posture, cards, floor, queue, prior art, vendored pack
```

## Provenance and license

- Vendored pack: `nobcoderr/skill-bugbounty` at commit `3fe8c2a`, copied with
  its own license and attribution intact; this repo does not relicense it.
- Corpus statistics and excerpts come from publicly disclosed HackerOne
  reports; the corpus itself is not bundled here.
- The overlay (SKILL.md, scripts, config, non-vendored references) is offered
  under the same terms as the upstream pack.
