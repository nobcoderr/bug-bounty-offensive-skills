# Capability factory specification

Use this schema only after inventory and semantic review conclude `CREATE`.
`provision` rejects stale inventory digests, duplicate names, unreviewed close
matches, secret-bearing specs, target-specific packs, and authority gaps.

```json
{
  "schema": "capability-factory-spec-v1",
  "verdict": "CREATE",
  "gap_kind": "reusable_guidance",
  "inventory_digest": "from capability-factory inventory",
  "name": "domain-specific-workflow",
  "description": "Discriminating description saying when this applies.",
  "contract_profile": "security",
  "original_outcome": "The user outcome blocked by the missing workflow.",
  "missing_decision": "The reusable decision current guidance cannot make reliably.",
  "evidence": ["Current-task evidence proving that gap."],
  "reuse_cases": ["A distinct future task that needs the same decision."],
  "observable_behavior": "What becomes measurably more reliable.",
  "why_one_time_insufficient": "Why ordinary reasoning is not enough.",
  "external_authority_required": false,
  "target_specific": false,
  "secret_material": false,
  "candidate_reviews": [
    {
      "name": "closest-existing-skill",
      "verdict": "NOT_SUFFICIENT",
      "reason": "Concrete missing behavior."
    }
  ],
  "triggers": ["precise observable trigger", "second precise trigger"],
  "workflow": [
    {
      "step": "Map the input",
      "decision": "Non-obvious rule used at this stage.",
      "output": "input-map"
    },
    {
      "step": "Verify the result",
      "decision": "Independent acceptance rule.",
      "output": "verdict"
    }
  ],
  "boundaries": [
    "Does not grant target authorization.",
    "Does not install tools or retrieve credentials."
  ],
  "agent": {
    "enabled": true,
    "role": "One distinct delegated role.",
    "input": "Exact evidence packet required by the role.",
    "output": "Exact evidence or decision returned.",
    "verdicts": ["PASS", "FAIL", "BLOCKED"]
  },
  "methodology": {
    "enabled": true,
    "purpose": "The reusable investigation method.",
    "hypotheses": ["One falsifiable hypothesis."],
    "procedure": ["One bounded action.", "One independent check."],
    "oracle": "Observable acceptance condition.",
    "falsifier": "Evidence that kills the hypothesis.",
    "stop_condition": "Success, exhaustion, blocker, or safety ceiling."
  }
}
```

## Commands

```bash
capability-factory inventory --output /tmp/capability-inventory.json
capability-factory preflight --spec /tmp/capability-spec.json
capability-factory provision --spec /tmp/capability-spec.json
```

Use `--ephemeral` only for a full installation/validation/rollback smoke test.
Successful permanent provisioning creates one skill under
`/home/kali/.codex/skills`, one shared symlink, one conditional route, and one
secret-free ledger record. It never creates more than the single bundle named
by the reviewed spec.

## Verdict boundary

- `REUSE`: load the existing skill and resume the task.
- `EXTEND`: patch the owning skill narrowly; do not call `provision`.
- `CREATE`: build one reviewed bundle through `provision`.
- `NO_SKILL`: continue with ordinary reasoning.
- `NEEDS_AUTH`: stop capability generation and obtain the missing dependency,
  permission, scope, account, plugin/MCP decision, or external authority.
