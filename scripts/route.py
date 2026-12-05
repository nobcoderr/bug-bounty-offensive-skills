#!/usr/bin/env python3
"""Deterministic offensive skill router.

Scores config/routes.json against a task description and observed evidence and
returns the specialist skills to load. Network-free, no third-party deps.

Usage:
  route.py --task "..." [--evidence "..."] [--json] [--limit N]
  route.py --check          # verify every vendor path exists
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PACK_ROOT = Path(__file__).resolve().parent.parent
ROUTES = PACK_ROOT / "config" / "routes.json"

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


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _hits(phrases, text: str):
    out = []
    for phrase in phrases:
        p = _norm(phrase)
        if not p:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", text):
            out.append(p)
    return out


def load_routes() -> dict:
    return json.loads(ROUTES.read_text(encoding="utf-8"))


def route(task: str, evidence: str = "", limit: int = 8) -> dict:
    data = load_routes()
    task_n = _norm(task)
    ev_n = _norm(evidence)
    both = task_n + " || " + ev_n

    active, deferred = [], []

    for core in data.get("core", []):
        path = PACK_ROOT / data["pack_root"] / core["vendor"]
        active.append(
            {
                "id": core["id"],
                "lane": core["lane"],
                "vendor": core["vendor"],
                "path": str(path),
                "reason": "core-always",
                "score": 99,
            }
        )

    for route_def in data.get("routes", []):
        t_hits = _hits(route_def.get("triggers", []), task_n)
        e_hits = _hits(route_def.get("evidence", []), ev_n)
        # An evidence phrase may also be mentioned directly in the task text.
        e_hits += [h for h in _hits(route_def.get("evidence", []), task_n) if h not in e_hits]
        score = len(t_hits) + 2 * len(e_hits)
        entry = {
            "id": route_def["id"],
            "lane": route_def["lane"],
            "vendor": route_def["vendor"],
            "path": str(PACK_ROOT / data["pack_root"] / route_def["vendor"]),
            "score": score,
            "reason": {
                "task_terms": sorted(set(t_hits)),
                "evidence_terms": sorted(set(e_hits)),
            },
        }
        if (e_hits and t_hits) or len(t_hits) >= 2 or len(e_hits) >= 2:
            active.append(entry)
        elif t_hits:
            deferred.append(entry)
        elif e_hits:
            deferred.append(entry)

    active.sort(key=lambda x: (-x["score"], x["id"]))
    deferred.sort(key=lambda x: (-x["score"], x["id"]))

    active = active[: max(len(data.get("core", [])), limit)]
    lanes = sorted({a["lane"] for a in active})

    return {
        "posture": {
            "mode": "offensive",
            "verdict_required": True,
            "verdicts": ["VULNERABLE", "NOT_VULNERABLE", "BLOCKED"],
            "hedge_banned_in_verdict": BANNED_HEDGES,
            "severity_floor_ref": "references/SEVERITY_FLOOR.md",
        },
        "lanes": lanes,
        "active": active,
        "deferred": deferred,
        "load_first": [a["path"] for a in active[:4]],
        "note": "Deterministic activation. Specialist bodies are authoritative on method; SKILL.md is authoritative on posture.",
    }


def check_paths() -> int:
    data = load_routes()
    missing = []
    for item in list(data.get("core", [])) + list(data.get("routes", [])):
        p = PACK_ROOT / data["pack_root"] / item["vendor"]
        if not p.is_file():
            missing.append(str(p))
    if missing:
        print("MISSING vendor skills:")
        for m in missing:
            print(" -", m)
        return 1
    print(
        "OK: %d core + %d routes resolve inside %s"
        % (len(data.get("core", [])), len(data.get("routes", [])), data["pack_root"])
    )
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offensive skill router")
    ap.add_argument("--task", default="")
    ap.add_argument("--evidence", default="")
    ap.add_argument("--limit", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    if args.check:
        return check_paths()

    if not args.task:
        ap.error("--task is required unless --check is used")

    result = route(args.task, args.evidence, args.limit)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print("posture:", result["posture"]["mode"], "| lanes:", ", ".join(result["lanes"]))
    print("ACTIVE")
    for a in result["active"]:
        print(f"  {a['id']:<22} {a['lane']:<10} {a['vendor']}")
    if result["deferred"]:
        print("DEFERRED")
        for d in result["deferred"]:
            print(f"  {d['id']:<22} {d['lane']:<10} score={d['score']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
