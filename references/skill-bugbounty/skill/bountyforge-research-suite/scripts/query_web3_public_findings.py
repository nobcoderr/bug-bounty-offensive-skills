#!/usr/bin/env python3
"""Query the bounded, primary-source-reviewed Web3 findings card set."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


CARDS_PATH = Path(__file__).resolve().parent.parent / "references" / "WEB3_PUBLIC_FINDINGS_CARDS.json"
MAX_RESULTS = 12
REQUIRED = {
    "id", "source_family", "project", "ecosystems", "severity", "category",
    "title", "url", "attacker_start", "attacker_control", "entry_point",
    "primitive", "boundary", "enforcing_component", "sink",
    "capability_delta", "root_cause_shape", "exploit_chain", "proof_oracle",
    "negative_controls", "fix_shape", "status", "transfer_tags",
    "duplicate_signature", "study_status",
}
SEVERITY_RANK = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Info": 4}


def load_cards() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    data = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    cards = data.get("cards")
    if not isinstance(cards, list):
        raise ValueError("cards must be a list")
    return data, cards


def searchable(card: dict[str, Any]) -> str:
    values: list[str] = []
    for key, value in card.items():
        if isinstance(value, list):
            values.extend(str(item) for item in value)
        else:
            values.append(str(value))
    return " ".join(values).lower()


def tokens(value: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9][a-z0-9_-]+", value.lower()) if len(token) > 1]


def search(cards: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    terms = tokens(args.terms)
    results: list[tuple[int, int, str, dict[str, Any]]] = []
    for card in cards:
        if args.source and args.source.lower() not in card["source_family"].lower():
            continue
        if args.ecosystem and not any(args.ecosystem.lower() in item.lower() for item in card["ecosystems"]):
            continue
        if args.severity and args.severity.lower() != card["severity"].lower():
            continue
        if args.category and args.category.lower() not in card["category"].lower():
            continue
        haystack = searchable(card)
        score = sum(3 if term in card["title"].lower() else 1 for term in terms if term in haystack)
        if terms and score == 0:
            continue
        results.append((score, -SEVERITY_RANK.get(card["severity"], 99), card["id"], card))
    results.sort(key=lambda row: (-row[0], -row[1], row[2]))
    return [row[3] for row in results[: min(args.limit, MAX_RESULTS)]]


def self_test() -> int:
    data, cards = load_cards()
    assert data["policy"]["max_context_cards"] == MAX_RESULTS
    assert len(cards) >= 16
    assert len({card["id"] for card in cards}) == len(cards)
    assert len({card["source_family"] for card in cards}) >= 4
    for card in cards:
        missing = REQUIRED.difference(card)
        assert not missing, (card.get("id"), missing)
        assert card["study_status"] == "PRIMARY_SOURCE_REVIEWED"
        assert card["url"].startswith("https://")
        assert card["severity"] in SEVERITY_RANK
        assert card["negative_controls"]
        assert card["exploit_chain"]
    args = argparse.Namespace(
        terms="signature wallet replay", source="", ecosystem="", severity="",
        category="", limit=99,
    )
    results = search(cards, args)
    assert results and len(results) <= MAX_RESULTS
    assert any("signature" in searchable(card) for card in results)
    print(json.dumps({
        "status": "PASS",
        "cards": len(cards),
        "source_families": sorted({card["source_family"] for card in cards}),
        "bounded_results": len(results),
    }, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    query = sub.add_parser("search")
    query.add_argument("--terms", default="")
    query.add_argument("--source", default="")
    query.add_argument("--ecosystem", default="")
    query.add_argument("--severity", choices=sorted(SEVERITY_RANK), default="")
    query.add_argument("--category", default="")
    query.add_argument("--limit", type=int, default=8)
    sub.add_parser("self-test")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "self-test":
        return self_test()
    _, cards = load_cards()
    print(json.dumps(search(cards, args), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
