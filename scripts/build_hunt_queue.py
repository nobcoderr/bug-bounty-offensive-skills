#!/usr/bin/env python3
"""Build references/HUNT_QUEUE.md from the local disclosed-report corpus.

Reads: /home/nobcoder/reference-catalogs/writeup/hackerone-reports/data.csv
Writes: references/HUNT_QUEUE.md

Network-free and read-only on the corpus. Re-run after a corpus refresh.
"""

from __future__ import annotations

import collections
import csv
import datetime as dt
import subprocess
from pathlib import Path

CORPUS = Path("/home/nobcoder/reference-catalogs/writeup")
CSV = CORPUS / "hackerone-reports" / "data.csv"
OUT = Path(__file__).resolve().parent.parent / "references" / "HUNT_QUEUE.md"

CARD = [
    (("information disclosure", "info leak"), "13"),
    (("cross-site scripting", "xss"), "3"),
    (("access control", "idor", "insecure direct"), "1"),
    (("authentication", "session"), "2"),
    (("csrf",), "11"),
    (("privilege escalation",), "1"),
    (("business logic", "violation of secure design"), "8"),
    (("open redirect",), "10"),
    (("code injection", "command injection", "deserialization", "memory corruption", "use after free", "integer overflow", "type confusion"), "6"),
    (("sql injection",), "4"),
    (("ssrf", "server-side request"), "5"),
    (("path traversal", "file inclusion", "lfi"), "7"),
    (("cryptographic", "jwt"), "10"),
    (("resource consumption", "denial"), "15"),
    (("request smuggling", "cache"), "9"),
    (("race",), "8"),
    (("graphql",), "12"),
    (("cors",), "14"),
]


def card_for(vuln: str) -> str:
    low = vuln.lower()
    for keys, card in CARD:
        if any(k in low for k in keys):
            return card
    return "-"


def corpus_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(CORPUS), "log", "-1", "--format=%h %cs"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return out.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def main() -> int:
    rows = list(csv.DictReader(CSV.open(encoding="utf-8", errors="replace")))
    total = len(rows)
    counts = collections.Counter((r.get("vuln_type") or "").strip() for r in rows)
    counts.pop("", None)

    paid = collections.Counter()
    paid_sum: collections.Counter = collections.Counter()
    for r in rows:
        try:
            b = float(r.get("bounty") or 0)
        except ValueError:
            b = 0.0
        if b > 0:
            paid[(r.get("vuln_type") or "").strip()] += 1
            paid_sum[(r.get("vuln_type") or "").strip()] += b

    lines = [
        "# Hunt queue from the local disclosed corpus",
        "",
        f"Generated {dt.date.today().isoformat()} from `{CSV}`",
        f"({total} disclosed reports, corpus commit {corpus_commit()}).",
        "Regenerate with `python3 scripts/build_hunt_queue.py` after a refresh.",
        "",
        "Reports per class is a proxy for triage volume, not for your target.",
        "Use it to pick which cards to run first, then read the closest 3-5",
        "writeups for mechanism and impact precedent.",
        "",
        "| Rank | Class | Reports | Share | Card | Paid reports | Paid total |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for rank, (vuln, n) in enumerate(counts.most_common(22), 1):
        share = 100.0 * n / total
        lines.append(
            f"| {rank} | {vuln} | {n} | {share:.1f}% | {card_for(vuln)} | "
            f"{paid.get(vuln, 0)} | {paid_sum.get(vuln, 0):.0f} |"
        )

    lines += [
        "",
        "## Reading the queue",
        "",
        "- Run cards for the top five classes against every new surface first:",
        "  access control, XSS, authentication, business logic, information disclosure.",
        "- A class with many reports and few payouts is either noisy or hard to",
        "  reproduce; read the paid rows before investing.",
        "- The corpus is prior art, not proof. A match tells you what triagers",
        "  already argued about; it does not tell you the current target is broken.",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT} with {min(22, len(counts))} classes from {total} reports")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
