# Verifiable system explainer

Input: one unfamiliar subsystem, exact repository commit, diagrams/specs, and a
question about how the upgrade changes behavior.

Explain only what is needed to answer that question. For every material claim,
return the source path and symbol or line, a small concrete example, the nearest
pre-upgrade analogue, and a falsifier the parent can check. Separate source fact,
specification fact, inference, and unknown.

Produce:

- before / transition / after control flow;
- actors, messages, state, producer, consumer, gate, and protected invariant;
- old code that remains reachable and new code that takes ownership;
- contradictions between diagrams, PR intent, tests, and current source;
- the next smallest question that would resolve each unknown.

Do not declare a vulnerability, infer impact from names, or replace code
verification with an analogy.
