# Web3 Public Findings Method

Use this lane for passive prior-art research before an authorized Web3,
blockchain, smart-contract, bridge, validator, or proof-system audit. It does
not authorize testing a public chain, deployed contract, RPC, validator, or
program.

## Evidence tiers

1. **Discovery index**: a catalog such as `web3-audit-corpus` may identify an
   original report. Its AI-extracted class, severity, status, and text are
   search hints only.
2. **Primary report reviewed**: open the publisher's own Code4rena report,
   Immunefi bugfix review, Cantina/Spearbit report, Sherlock report, or
   project patch. Confirm the report identity, vulnerable invariant, affected
   consumer, demonstrated impact, and any stated fix.
3. **Target-native proof**: during an authorized hunt, independently establish
   the same invariant and current execution path on the named target. Historical
   resemblance never advances a candidate beyond hypothesis.

The installed semantic cards are Tier 2. They contain paraphrased attack
shapes and source URLs, not copied reports, payloads, private submissions, or
instructions to execute an exploit.

## What was learned before installation

Cross-source review produced these reusable invariants:

- **Consumer identity must be bound**: pool auxiliary accounts, wallet
  addresses, ratifiers, position IDs, and collateral records must be tied to
  the exact authority-bearing consumer. Type compatibility is insufficient.
- **Signatures must bind the whole intended action**: per-call signatures can
  break atomicity; missing wallet/contract binding enables cross-instance
  replay; revocation without nonce consumption lets old authority return.
- **Proof witnesses need constraints, not allocation**: a verifier accepts the
  statement actually constrained by the circuit, not the value intended by
  the developer.
- **State repair is an authority path**: repair, migration, retry, and recovery
  handlers can bypass ordinary validation if provenance and quorum/signature
  checks are not re-applied.
- **Retry time is new state**: cooldowns and finalization windows must bind to
  the successful retry/transition, not only the original request timestamp.
- **Accounting requires conservation across every branch**: fees, refunds,
  cancelled requests, direct token transfers, and idle balances must update the
  same asset/share/liability invariant exactly once.
- **External return values are attacker-influenced representations**: vault
  valuations, swap returns, and share prices need independent bounds and
  post-state checks before minting or releasing value.
- **Lifecycle completeness is security-relevant**: bond, withdrawal, refund,
  rescue, and unwind states need a reachable terminal transition or assets can
  become permanently locked.
- **Resource cost is an invariant**: one request must have bounded input,
  response, allocation, and timeout cost; otherwise amplification can cross
  validator-availability boundaries.
- **Upgradeable implementations are assets**: initialize both proxy state and
  implementation state as required, and prove no authority-bearing upgrade
  path remains claimable.

## Retrieval workflow

After the target system model exposes a concrete component or boundary:

1. Query the cards by ecosystem, primitive, boundary, consumer, or sink.
2. Retrieve at most 12 cards; rank relevance before historical severity.
3. Open the strongest primary source and check the exact source statement.
4. Translate only the invariant and falsifier to the current target. Never copy
   another target's address, calldata, signature, token, proof bytes, RPC, or
   transaction.
5. Write a target-native hypothesis with a baseline, negative control, current
   release path, harmless oracle, and stop condition.
6. Mark an exact public/fixed root as novelty-burned. A variant requires a
   different guard failure, representation, authority consumer, or protected
   effect.

Query critical and high cards first only among cards that match the observed
surface. A relevant Medium outranks an unrelated Critical.

## Card admission gate

Do not add a card until the curator records:

- primary public URL and publisher;
- attacker starting authority and controlled representation;
- entry point, primitive, boundary, enforcing component, and sink;
- capability delta or availability/integrity effect actually described;
- root-cause shape and exploit-chain edges;
- proof oracle, at least one negative control, and prerequisites;
- source-stated fix/status, or an explicit `fix not established` marker;
- platform/release caveats and duplicate signature.

N/A, informative-only, theoretical, invalid, withdrawn, and unverified AI
findings are excluded from the learned cards. An acknowledged valid finding may
remain when its impact and root cause are established.

## Commands

```bash
# Browse the learned cards without network access
python3 scripts/query_web3_public_findings.py search \
  --terms 'signature wallet domain replay' --limit 8

# Ecosystem or severity filter
python3 scripts/query_web3_public_findings.py search \
  --ecosystem 'Solana' --severity Critical --limit 8

# Validate schema, source diversity, and bounded output
python3 scripts/query_web3_public_findings.py self-test
```

Completion language:

- `PRIMARY_SOURCES_REVIEWED`: number of cards admitted after source review.
- `SOURCE_FAMILIES`: independent publisher/platform families represented.
- `METADATA_INDEX_COMPLETE`: normally `NO`; public Web3 reports continually
  change and selective disclosure creates gaps.
- `ALL_PUBLIC_REPORTS_DEEPLY_LEARNED`: `NO` unless every report received its
  own semantic review.
