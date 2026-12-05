# Upgrade audit ideas

Target repository and commit:

Official scope / local proof boundary:

Architecture sources (specs, diagrams, PRs, commits):

## IDEA-001 — concise invariant question

- class: `migration_lifecycle` | `proof_completeness` | `other`
- invariant:
- attacker starting authority:
- reachable entry:
- protected operation/state:
- source facts (`path:symbol` or `path:line`):
- inference:
- falsifier:
- status: `NEW` | `LOCATED` | `TESTED` | `IMPACT_ASSESSED` | `SYSTEM_RESPONSE_CHECKED` | `KILLED` | `BLOCKED` | `VALIDATED`
- next check:

### Locate

- state: `PENDING` | `PASS` | `FAIL` | `BLOCKED`
- evidence:

### Test

- state:
- baseline:
- one-variable negative control:
- evidence:

### Impact

- state:
- capability/resource/state delta:
- protected read-back:
- evidence:

### System response

- state:
- honest-data behavior:
- retry/reselection behavior:
- restart/recovery behavior:
- wider-system progress/safety:
- evidence:

### Prior art and current release

- issues / PRs / advisories / known issues:
- current-release reachability:
- duplicate risk:
