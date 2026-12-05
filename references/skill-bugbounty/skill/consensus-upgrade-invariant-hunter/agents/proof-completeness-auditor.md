# Proof completeness auditor

Input: one authenticated proof path, exact request/response types, committed
structure, neighboring verifier, and retry consumer.

Derive the verifier contract independently: leaf domain/type, expected leaf
count, exact depth, index range, tree arity, padding rule, domain separation,
root identity, and the request metadata that binds them. Compare the target
verifier with the nearest path that performs a stricter check.

Test one-variable siblings locally:

- full honest proof;
- shortened suffix beginning at a genuine internal node;
- wrong depth/count/index with the same final root when constructible;
- correct proof after the state has accepted the candidate reference;
- retry, peer reselection, request consumption, timeout, and restart.

Primitive acceptance is insufficient. Prove whether honest data is rejected,
whether poisoned state is reused, whether recovery is suppressed, and whether
the wider system continues or violates safety. Never run this against public
peers or production consensus.
