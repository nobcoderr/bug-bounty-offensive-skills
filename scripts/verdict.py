#!/usr/bin/env python3
"""Verdict and severity-floor engine for bb-offensive.

Turns a demonstrated capability into a hedged-free verdict block and a severity
that never lands below what the proof already shows.

Usage:
  verdict.py --capability "SSRF reaching cloud metadata credentials" \
             --boundary execution --checks additional_consumer --json

  verdict.py --lint "it may potentially be an IDOR"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parent.parent
FLOORS = PACK_ROOT / "config" / "severity_floor.json"

LEVELS = ["info", "low", "medium", "high", "critical"]
CEILING_CAPS = {
    "dev_or_test_only": "medium",
    "sandboxed_runtime": "high",
    "program_hard_cap": "medium",
    "feature_flag_off": "low",
    "missing_third_party": "high",
}
BANNED_HEDGES = [
    "may",
    "might",
    "potentially",
    "possibly",
    "seems",
    "appears to",
    "could be",
    "we suspect",
    "it is worth noting",
    "in theory",
    "arguably",
]


def load_floors() -> dict:
    return json.loads(FLOORS.read_text(encoding="utf-8"))


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def match_floor(capability: str):
    data = load_floors()
    text = _norm(capability)
    best, best_score = None, 0
    for item in data["floors"]:
        score = 0
        for trig in item["triggers"]:
            t = _norm(trig)
            if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", text):
                score += 1
        if score > best_score:
            best, best_score = item, score
    return best, best_score


def _step(level: str, steps: int) -> str:
    idx = min(LEVELS.index(level) + steps, len(LEVELS) - 1)
    return LEVELS[idx]


def escalate(floor: str, checks, ceiling: str | None = None):
    data = load_floors()
    known = [c for c in checks if c in data["escalation_checks"]]
    unknown = [c for c in checks if c not in data["escalation_checks"]]
    result = _step(floor, len(set(known)))
    ceiling_applied = None
    if ceiling:
        cap = CEILING_CAPS.get(ceiling)
        if cap is None:
            unknown.append(ceiling)
        elif LEVELS.index(result) > LEVELS.index(cap):
            result = cap
            ceiling_applied = ceiling
    remaining = [c for c in data["escalation_checks"] if c not in known]
    return result, sorted(set(known)), remaining, sorted(set(unknown)), ceiling_applied


def lint(text: str):
    low = _norm(text)
    found = []
    for token in BANNED_HEDGES:
        if re.search(r"(?<![a-z0-9])" + re.escape(token) + r"(?![a-z0-9])", low):
            found.append(token)
    return found


def render(
    verdict: str,
    boundary: str,
    capability: str,
    checks,
    ceiling,
    chain="entrypoint -> representation -> primitive -> bridge -> sink",
    delta="<attacker starting capability> -> <demonstrated capability>",
    prereq="<one line>",
    evidence="<paths, request ids, timestamps>",
    nxt="<one probe, or report>",
) -> dict:
    item, score = match_floor(capability)
    if item is None:
        severity = "unrated"
        applied = []
        remaining = list(load_floors()["escalation_checks"])
        unknown = []
        ceiling_applied = None
        note = "unmapped capability; pass --floor to assert"
    else:
        floor, note = item["floor"], f"matched floor rule '{item['id']}'"
        severity, applied, remaining, unknown, ceiling_applied = escalate(floor, checks, ceiling)

    block = {
        "VERDICT": verdict,
        "BOUNDARY": boundary,
        "CHAIN": chain,
        "CAPABILITY_DELTA": delta,
        "SEVERITY": severity,
        "SEVERITY_NOTE": note,
        "ESCALATION_APPLIED": applied,
        "ESCALATION_LEFT": remaining,
        "PREREQ": prereq,
        "EVIDENCE": evidence,
        "NEXT": nxt,
    }
    if ceiling_applied:
        block["CEILING_APPLIED"] = ceiling_applied
    if unknown:
        block["UNKNOWN_INPUTS"] = unknown
    block["HEDGE_LINT"] = "clean" if not lint(json.dumps(block)) else lint(json.dumps(block))
    return block


def to_text(block: dict) -> str:
    order = [
        "VERDICT",
        "BOUNDARY",
        "CHAIN",
        "CAPABILITY_DELTA",
        "SEVERITY",
        "ESCALATION_LEFT",
        "PREREQ",
        "EVIDENCE",
        "NEXT",
    ]
    lines = []
    for key in order:
        if key == "SEVERITY":
            extra = block.get("SEVERITY_NOTE", "")
            left = ", ".join(block.get("ESCALATION_LEFT", [])) or "none"
            lines.append(f"SEVERITY: {block[key]} (escalation left: {left})")
            if extra:
                lines.append(f"# floor: {extra}")
            continue
        if key == "ESCALATION_LEFT":
            continue
        lines.append(f"{key}: {block[key]}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verdict + severity floor engine")
    ap.add_argument("--capability", default="")
    ap.add_argument("--verdict", default="VULNERABLE", choices=["VULNERABLE", "NOT_VULNERABLE", "BLOCKED"])
    ap.add_argument("--boundary", default="tenant")
    ap.add_argument("--checks", default="")
    ap.add_argument("--ceiling", default=None)
    ap.add_argument("--floor", default=None, help="override floor: info|low|medium|high|critical")
    ap.add_argument("--lint", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.lint:
        found = lint(args.lint)
        print("HEDGES:", ", ".join(found) if found else "none")
        return 1 if found else 0

    if not args.capability and not args.floor:
        ap.error("--capability or --floor is required")

    checks = [c.strip() for c in args.checks.split(",") if c.strip()]
    if args.floor:
        if args.floor not in LEVELS:
            ap.error(f"--floor must be one of {LEVELS}")
        severity, applied, remaining, unknown, ceiling_applied = escalate(
            args.floor, checks, args.ceiling
        )
        item = None
        note = "explicit --floor override"
    else:
        item, _ = match_floor(args.capability)
        note = f"matched floor rule '{item['id']}'" if item else "unmapped capability; pass --floor to assert"
        if item is None:
            severity = "unrated"
            applied = []
            remaining = list(load_floors()["escalation_checks"])
            unknown = []
            ceiling_applied = None
        else:
            severity, applied, remaining, unknown, ceiling_applied = escalate(
                item["floor"], checks, args.ceiling
            )

    block = {
        "VERDICT": args.verdict,
        "BOUNDARY": args.boundary,
        "CHAIN": "entrypoint -> representation -> primitive -> bridge -> sink",
        "CAPABILITY_DELTA": "<before> -> <after>",
        "SEVERITY": severity,
        "SEVERITY_NOTE": note,
        "ESCALATION_APPLIED": applied,
        "ESCALATION_LEFT": remaining,
        "PREREQ": "<one line>",
        "EVIDENCE": "<evidence>",
        "NEXT": "<probe or report>",
        "HEDGE_LINT": "",
    }
    block["HEDGE_LINT"] = "clean" if not lint(json.dumps(block)) else lint(json.dumps(block))
    if ceiling_applied:
        block["CEILING_APPLIED"] = ceiling_applied
    if unknown:
        block["UNKNOWN_INPUTS"] = unknown

    print(json.dumps(block, indent=2, ensure_ascii=False) if args.json else to_text(block))
    return 0


if __name__ == "__main__":
    sys.exit(main())
