#!/usr/bin/env python3
"""Network-free evidence gate for consensus-upgrade idea ledgers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

STAGES = ("locate", "test", "impact", "system_response")
STAGE_STATES = {"PENDING", "PASS", "FAIL", "BLOCKED"}
STATUSES = {
    "NEW", "LOCATED", "TESTED", "IMPACT_ASSESSED",
    "SYSTEM_RESPONSE_CHECKED", "KILLED", "BLOCKED", "VALIDATED",
}
CLASSES = {"migration_lifecycle", "proof_completeness", "other"}


def validate(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["ledger must be a JSON object"]
    for key in ("target", "commit", "authorization", "ideas"):
        if key not in data:
            errors.append(f"missing top-level field: {key}")
    ideas = data.get("ideas", [])
    if not isinstance(ideas, list) or not ideas:
        errors.append("ideas must be a non-empty list")
        return errors
    seen: set[str] = set()
    for index, idea in enumerate(ideas):
        where = f"ideas[{index}]"
        if not isinstance(idea, dict):
            errors.append(f"{where} must be an object")
            continue
        for key in ("id", "class", "invariant", "falsifier", "status", "stages"):
            if not idea.get(key):
                errors.append(f"{where} missing {key}")
        idea_id = str(idea.get("id", ""))
        if idea_id in seen:
            errors.append(f"duplicate idea id: {idea_id}")
        seen.add(idea_id)
        if idea.get("class") not in CLASSES:
            errors.append(f"{where}.class is invalid")
        if idea.get("status") not in STATUSES:
            errors.append(f"{where}.status is invalid")
        stages = idea.get("stages", {})
        if not isinstance(stages, dict):
            errors.append(f"{where}.stages must be an object")
            continue
        for stage_name in STAGES:
            card = stages.get(stage_name)
            if not isinstance(card, dict):
                errors.append(f"{where}.stages.{stage_name} missing")
                continue
            if card.get("state") not in STAGE_STATES:
                errors.append(f"{where}.stages.{stage_name}.state is invalid")
            evidence = card.get("evidence", [])
            if card.get("state") in {"PASS", "FAIL", "BLOCKED"} and (
                not isinstance(evidence, list) or not any(str(x).strip() for x in evidence)
            ):
                errors.append(f"{where}.stages.{stage_name} needs evidence")
        if idea.get("status") == "VALIDATED":
            for stage_name in STAGES:
                card = stages.get(stage_name, {})
                if card.get("state") != "PASS":
                    errors.append(f"{where} VALIDATED requires PASS at {stage_name}")
        if idea.get("status") == "KILLED" and not any(
            isinstance(stages.get(stage_name), dict)
            and stages[stage_name].get("state") == "FAIL"
            for stage_name in STAGES
        ):
            errors.append(f"{where} KILLED requires a FAIL stage")
    return errors


def stage(state: str, evidence: str) -> dict[str, object]:
    return {"state": state, "evidence": [evidence] if evidence else []}


def fixture(kind: str) -> dict[str, object]:
    invariant = (
        "legacy producer cannot outlive the draining consumer"
        if kind == "migration_lifecycle"
        else "proof must bind root to exact leaf domain and committed depth"
    )
    return {
        "target": "local-fixture",
        "commit": "deadbeef",
        "authorization": "network-free regression only",
        "ideas": [{
            "id": "IDEA-001",
            "class": kind,
            "invariant": invariant,
            "falsifier": "closest safe sibling preserves the invariant",
            "status": "VALIDATED",
            "next_check": "independent reproduction",
            "stages": {
                "locate": stage("PASS", "producer/consumer or proof path frozen"),
                "test": stage("PASS", "baseline and one-variable sibling reproduced"),
                "impact": stage("PASS", "protected state delta read back"),
                "system_response": stage("PASS", "retry/restart/wider progress observed"),
            },
        }],
    }


def self_test() -> None:
    assert not validate(fixture("migration_lifecycle"))
    assert not validate(fixture("proof_completeness"))
    broken = fixture("proof_completeness")
    broken["ideas"][0]["stages"]["system_response"] = stage("PENDING", "")
    assert any("VALIDATED requires PASS" in item for item in validate(broken))
    killed = fixture("migration_lifecycle")
    killed["ideas"][0]["status"] = "KILLED"
    killed["ideas"][0]["stages"]["test"] = stage("FAIL", "baseline disproved the premise")
    assert not validate(killed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        print("consensus-upgrade-ledger-self-test: PASS")
        return 0
    if args.ledger is None:
        parser.error("ledger is required unless --self-test is used")
    errors = validate(json.loads(args.ledger.read_text(encoding="utf-8")))
    if errors:
        print("INVALID")
        for error in errors:
            print(f"- {error}")
        return 1
    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
