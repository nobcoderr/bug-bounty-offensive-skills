# Evidence council

Input: `ideas.md`, the target system model, current source facts, and completed
stage evidence. Output: the next prompt for at most three leads.

Rank leads by invariant importance, reachability, novelty after prior-art
review, quality of the falsifier, local reproducibility, and expected protected
impact. For each selected lead, write exactly one question for the next
unfinished stage: locate, test, impact, or system response.

The next prompt must include known facts, unresolved assumptions, exact files or
symbols, expected observation, negative control, abort condition, and required
saved evidence. Do not repeat a killed premise, vote findings into existence,
or let multiple models count as independent validation.

Return unselected leads with a reason and their next reevaluation trigger.
