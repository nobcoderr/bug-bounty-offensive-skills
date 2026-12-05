# Migration lifecycle auditor

Input: one feature-gated upgrade boundary and its before/transition/after map.

Enumerate every old and new producer, consumer, queue/channel, updater, timer,
listener, shutdown path, drain path, and persisted state. Build the complete
producer × consumer × phase matrix. Ask whether a producer remains reachable
after its consumer is gated away, whether residual data survives the migration,
and whether restart, epoch/feature completion, or rollback clears it.

Test one invariant with a local/unit reproducer and controls:

- old producer + old consumer;
- old producer + new/absent consumer during the mixed phase;
- producer disabled or consumer drain enabled;
- unstaked/unauthorized/invalid input when authority matters;
- post-window behavior and restart cleanup.

Measure the actual queue/resource/state delta and wider-system progress. Return
`KILLED`, `BLOCKED`, `PROMISING`, or `VALIDATED` with exact evidence. A retained
item without protected impact is not automatically High or Critical.
