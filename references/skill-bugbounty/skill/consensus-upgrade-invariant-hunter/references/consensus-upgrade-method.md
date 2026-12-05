# Consensus upgrade invariant method

## 1. Architecture delta before broad reading

Use diagrams, specifications, feature-gate definitions, migration state enums,
PR descriptions, and the code diff to identify the exact ownership transfer.
Draw three states:

| Phase | Active producer | Active consumer | State owner | Recovery owner |
|---|---|---|---|---|
| Before | | | | |
| Mixed transition | | | | |
| After | | | | |

Every claim must resolve to current source. Analogies and AI explanations are
navigation aids, not evidence.

## 2. Invariant-first lead generation

Choose properties the subsystem must preserve, such as:

- every admitted message has a bounded consumer or explicit drop policy;
- a feature transition disables or drains all obsolete producers;
- authenticated proofs bind root, leaf type, count/depth, index, and request;
- retry state cannot make correct peer data fail indefinitely;
- restart/rollback does not silently change validation rules;
- safety and liveness decisions consume the same identity that was verified.

Record each as a falsifiable idea. Do not start from a desired bug label.

## 3. Migration lifecycle lane

Inventory all mechanisms that can continue work:

- senders/listeners, unbounded and bounded channels;
- timers, callbacks, tasks, threads, subscriptions, gossip and network ingress;
- caches, queues, journals, maps, request trackers, and persisted state;
- feature gates at producer, consumer, enqueue, dequeue, shutdown, drain,
  replay, restart, rollback, and epoch/phase completion.

Build a matrix for every old/new producer and consumer in every phase. Look for
asymmetry: a nearby side effect is gated while another send/update is not; the
new branch replaces processing but not draining; the migration closes ingress
only after a mixed window; rollback or restart owns different cleanup.

Prove conditions and bounds. Identify who may produce, how many distinct items
are accepted, deduplication/age limits, phase duration, persistence lifetime,
and whether the wider protocol continues. Measure rather than extrapolate an
unbounded or catastrophic impact.

## 4. Proof completeness lane

Root equality proves only that supplied nodes fold to that root. It does not by
itself prove that the claimed starting node is the intended leaf.

Derive from the committed structure:

`expected_depth = tree_rule(leaf_count, arity, padding)`

Then bind:

- exact leaf domain and domain-separation tag;
- authenticated leaf count and tree arity;
- index range and index-to-path relation;
- exact proof length/depth and padding convention;
- root/block/request identity;
- response type and metadata lineage.

Compare sibling paths. A neighboring verifier that carries a count or validates
exact proof length is a strong differential, not proof of a bug. Trace where
the weaker request lost that metadata.

Test whether a genuine internal node can be supplied as the claimed leaf with
only the proof suffix above it. If accepted, continue through the real consumer:
does it key follow-up requests to that value, reject honest leaves/shreds/data,
reuse the same wrong reference, suppress a fresh fetch, or persist until restart?

## 5. Four-stage evidence chain

### Locate

Freeze paths, symbols, request/response structs, gates, state transitions, and
the protected invariant. Save source excerpts or commit-linked citations.

### Test

Use a unit test, deterministic harness, simulator, or local cluster. Preserve a
known-good baseline and the closest one-variable safe sibling.

### Impact

Show the terminal protected effect. Examples: retained process memory,
unrecoverable block in the tested repair episode, inability to consume honest
data, incorrect state transition, or safety failure. Do not substitute a parser
or verifier success result for this stage.

### System response

Observe honest peers/data, subsequent retries, peer reselection, timeout,
restart, rollback, and cluster/system progress. State explicitly whether wrong
consensus data was accepted, whether only one victim stalled, and which recovery
clears or repeats the condition.

## 6. Prior-art seed from Alpenglow

Two public fixed shapes motivate this method:

- a migration left a legacy vote-notice producer active while the old consumer
  stopped draining its channel during a mixed transition;
- a repair verifier accepted a proof suffix from an internal node because it
  reached the expected block root without enforcing the committed tree depth,
  then follow-up recovery used the wrong reference and rejected honest data.

These are burned prior art. They teach questions, not reusable payload bytes or
new findings. Always review current issues, PRs, advisories, known issues,
commit history, changelog, and program rules before retaining a candidate.

Primary public records:

- Anza competition scope and known-issue rules:
  `https://github.com/anza-xyz/alpenglow` and
  `https://github.com/anza-xyz/alpenglow/blob/master/RULES.md`
- Legacy Tower channel cleanup: `https://github.com/anza-xyz/agave/pull/14404`
- Strict FecSetRoot proof-size enforcement:
  `https://github.com/anza-xyz/agave/pull/14359`
