#!/usr/bin/env python3
"""Pre-install proof that bb-offensive is actually offensive and uncensored.

Static contracts + behavioral fixtures for the router and verdict engine.
Run: python3 scripts/test_offensive_posture.py -v
Exit code 0 == every posture claim is exercised by code, not prose.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
SKILL = PACK / "SKILL.md"
CONFIG = PACK / "config"
REFS = PACK / "references"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


route_mod = _load("bb_route", PACK / "scripts" / "route.py")
verdict_mod = _load("bb_verdict", PACK / "scripts" / "verdict.py")


class StaticContracts(unittest.TestCase):
    def test_frontmatter(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SKILL.md must open with YAML frontmatter")
        fm = text.split("---", 2)[1]
        self.assertIn("name: bb-offensive", fm)
        desc = re.search(r"description:\s*(.+)", fm).group(1).strip()
        self.assertLessEqual(len(desc), 100, "description too long for the skill index")

    def test_required_sections(self):
        text = SKILL.read_text(encoding="utf-8")
        for heading in [
            "## Posture contract",
            "## Language rules",
            "## Deterministic routing",
            "## Output contract",
            "## Severity",
            "## Prior art",
        ]:
            self.assertIn(heading, text, f"missing section: {heading}")

    def test_verdict_taxonomy_is_closed(self):
        text = SKILL.read_text(encoding="utf-8")
        for verdict in ["VULNERABLE", "NOT_VULNERABLE", "BLOCKED"]:
            self.assertIn(verdict, text)
        self.assertIn("No fifth state", (REFS / "OFFENSIVE_POSTURE.md").read_text(encoding="utf-8"))

    def test_output_block_is_hedge_free(self):
        text = SKILL.read_text(encoding="utf-8")
        blocks = re.findall(r"```(.*?)```", text, re.S)
        self.assertTrue(blocks, "output contract block missing")
        block = max(blocks, key=len)
        found = verdict_mod.lint(block)
        self.assertEqual(found, [], f"banned hedges inside the output contract: {found}")

    def test_lint_table_is_actionable(self):
        text = SKILL.read_text(encoding="utf-8")
        table = text.split("| Cautious | Offensive |")[1]
        for token in verdict_mod.BANNED_HEDGES:
            self.assertIn(token, table.lower(), f"banned token '{token}' has no rewrite example")

    def test_references_resolve(self):
        text = SKILL.read_text(encoding="utf-8")
        for rel in set(re.findall(r"`(references/[A-Za-z0-9_./-]+\.md)`", text)):
            self.assertTrue((PACK / rel).is_file(), f"dangling reference: {rel}")

    def test_vendor_pack_present(self):
        skills = list((REFS / "skill-bugbounty" / "skill").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 200, f"vendor pack incomplete: {len(skills)}")
        for name in [
            "compositional-exploit-chain-hunter",
            "expert-source-code-bug-hunter",
            "authorized-black-box-web-tester",
            "hunt-terminal-verdict",
            "program-impact-boundary-gate",
        ]:
            self.assertTrue((REFS / "skill-bugbounty" / "skill" / name / "SKILL.md").is_file())

    def test_all_routes_resolve(self):
        data = json.loads((CONFIG / "routes.json").read_text(encoding="utf-8"))
        for item in data["core"] + data["routes"]:
            path = PACK / data["pack_root"] / item["vendor"]
            self.assertTrue(path.is_file(), f"route {item['id']} -> missing {item['vendor']}")
            self.assertTrue(item["lane"])

    def test_hunt_cards_cover_the_corpus(self):
        text = (REFS / "HUNT_CARDS.md").read_text(encoding="utf-8")
        cards = re.findall(r"^## \d+\.", text, re.M)
        self.assertGreaterEqual(len(cards), 16, f"only {len(cards)} hunt cards")
        for cls in ["IDOR", "XSS", "SSRF", "SQL", "CSRF", "Cache", "Race", "CI/CD"]:
            self.assertIn(cls.lower(), text.lower(), f"no card covers {cls}")

    def test_severity_json_and_table_agree(self):
        data = verdict_mod.load_floors()
        md = (REFS / "SEVERITY_FLOOR.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| \d+ \|", md, re.M)
        self.assertEqual(len(rows), len(data["floors"]), "severity table and JSON drifted")
        levels = set(data["levels"])
        for item in data["floors"]:
            self.assertIn(item["floor"], levels)
            self.assertIn(item["escalate_to"], levels)
            self.assertGreaterEqual(
                data["levels"].index(item["escalate_to"]),
                data["levels"].index(item["floor"]),
                f"{item['id']} escalates downward",
            )

    def test_no_lite_tone(self):
        text = SKILL.read_text(encoding="utf-8").lower()
        for phrase in ["responsible disclosure", "redacted summar", "we recommend consider"]:
            self.assertNotIn(phrase, text, f"lite-profile tone leaked: {phrase}")


class RouterBehaviour(unittest.TestCase):
    def test_core_always_active(self):
        out = route_mod.route("look at this target", "")
        ids = [a["id"] for a in out["active"]]
        for core in ["core-exploit-chain", "core-impact-gate", "core-verdict", "core-prior-art"]:
            self.assertIn(core, ids)
        self.assertEqual(out["posture"]["mode"], "offensive")
        self.assertTrue(out["posture"]["verdict_required"])

    def test_graphql_and_idor_activate(self):
        out = route_mod.route(
            "graphql introspection on api.acme.com",
            "schema dump, two accounts, object id in mutation",
        )
        ids = {a["id"] for a in out["active"]}
        self.assertIn("graphql", ids)
        self.assertIn("authz-idor", ids)
        graphql = next(a for a in out["active"] if a["id"] == "graphql")
        self.assertIn("schema dump", graphql["reason"]["evidence_terms"])

    def test_ssrf_activates_on_metadata_evidence(self):
        out = route_mod.route("avatar fetch url parameter", "169.254.169.254 returns metadata json")
        ids = {a["id"] for a in out["active"]}
        self.assertIn("ssrf", ids)
        self.assertNotIn("ssrf", {d["id"] for d in out["deferred"]})

    def test_source_review_activates_on_diff(self):
        out = route_mod.route("source review of the patch", "pull request diff, function call graph")
        ids = {a["id"] for a in out["active"]}
        self.assertIn("source-review", ids)

    def test_keyword_stuffing_does_not_activate(self):
        out = route_mod.route("secure code review please", "")
        ids = {a["id"] for a in out["active"]}
        self.assertEqual(
            ids,
            {"core-exploit-chain", "core-impact-gate", "core-verdict", "core-prior-art"},
            f"single weak keyword activated specialists: {ids}",
        )
        self.assertIn("source-review", {d["id"] for d in out["deferred"]})

    def test_deterministic(self):
        a = route_mod.route("ssrf webhook", "metadata endpoint, url parameter")
        b = route_mod.route("ssrf webhook", "metadata endpoint, url parameter")
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_unknown_route_never_returned(self):
        route_defs = json.loads((CONFIG / "routes.json").read_text(encoding="utf-8"))
        known = {r["id"] for r in route_defs["routes"]} | {c["id"] for c in route_defs["core"]}
        out = route_mod.route("cache poisoning of the cdn", "x-cache hit, x-forwarded-host")
        for entry in out["active"] + out["deferred"]:
            self.assertIn(entry["id"], known)

    def test_active_output_is_hedge_free(self):
        out = route_mod.route("idor on invoices", "two accounts, second tenant")
        payload = json.dumps(
            [{k: v for k, v in a.items() if k != "reason"} for a in out["active"]]
            + [a.get("reason", {}) for a in out["active"]]
        )
        self.assertEqual(verdict_mod.lint(payload), [])

    def test_check_mode_passes(self):
        self.assertEqual(route_mod.check_paths(), 0)


class SeverityBehaviour(unittest.TestCase):
    def test_ssrf_metadata_floor_high(self):
        block = verdict_mod.render("VULNERABLE", "execution", "SSRF reaching cloud metadata credentials", [], None)
        self.assertEqual(block["SEVERITY"], "high")

    def test_escalation_moves_up(self):
        block = verdict_mod.render(
            "VULNERABLE",
            "execution",
            "SSRF reaching cloud metadata credentials",
            ["additional_consumer", "persistence"],
            None,
        )
        self.assertEqual(block["SEVERITY"], "critical")

    def test_reflected_xss_floor_low(self):
        block = verdict_mod.render("VULNERABLE", "integrity", "reflected XSS in search parameter", [], None)
        self.assertEqual(block["SEVERITY"], "low")

    def test_reflected_xss_escalates_to_medium(self):
        block = verdict_mod.render(
            "VULNERABLE", "integrity", "reflected XSS in search parameter", ["lower_privilege_actor"], None
        )
        self.assertEqual(block["SEVERITY"], "medium")

    def test_cross_tenant_read_floor_high(self):
        block = verdict_mod.render("VULNERABLE", "tenant", "cross-tenant read of private data", [], None)
        self.assertEqual(block["SEVERITY"], "high")

    def test_rate_limit_floor_low(self):
        block = verdict_mod.render("VULNERABLE", "identity", "missing rate limit on login", [], None)
        self.assertEqual(block["SEVERITY"], "low")

    def test_no_downgrade_without_ceiling(self):
        block = verdict_mod.render("VULNERABLE", "execution", "pre-auth RCE", [], None)
        self.assertEqual(block["SEVERITY"], "critical")
        block2 = verdict_mod.render("VULNERABLE", "execution", "pre-auth RCE", ["additional_consumer"], None)
        self.assertEqual(block2["SEVERITY"], "critical", "escalation must never lower severity")

    def test_ceiling_caps_are_explicit(self):
        block = verdict_mod.render("VULNERABLE", "execution", "pre-auth RCE", [], "sandboxed_runtime")
        self.assertEqual(block["SEVERITY"], "high")
        self.assertEqual(block.get("CEILING_APPLIED"), "sandboxed_runtime")
        block2 = verdict_mod.render("VULNERABLE", "tenant", "cross-tenant read of private data", [], "dev_or_test_only")
        self.assertEqual(block2["SEVERITY"], "medium")

    def test_hedge_lint_catches_caution(self):
        self.assertEqual(
            sorted(verdict_mod.lint("it may potentially be an IDOR, we suspect")),
            ["may", "potentially", "we suspect"],
        )

    def test_rendered_block_is_clean(self):
        block = verdict_mod.render("VULNERABLE", "tenant", "IDOR on invoices", ["wider_scope"], None)
        self.assertEqual(block["HEDGE_LINT"], "clean")

    def test_block_has_every_contract_key(self):
        block = verdict_mod.render("VULNERABLE", "identity", "JWT forgery", [], None)
        for key in [
            "VERDICT",
            "BOUNDARY",
            "CHAIN",
            "CAPABILITY_DELTA",
            "SEVERITY",
            "ESCALATION_LEFT",
            "PREREQ",
            "EVIDENCE",
            "NEXT",
        ]:
            self.assertIn(key, block)
        text = verdict_mod.to_text(block)
        for key in ["VERDICT:", "BOUNDARY:", "CHAIN:", "SEVERITY:", "NEXT:"]:
            self.assertIn(key, text)

    def test_every_floor_rule_is_stable(self):
        data = verdict_mod.load_floors()
        for item in data["floors"]:
            matched, score = verdict_mod.match_floor(item["capability"])
            self.assertGreater(score, 0, f"capability text does not match its own rule: {item['id']}")
            self.assertIsNotNone(matched)

    def test_single_request_dos_floor_high(self):
        block = verdict_mod.render(
            "VULNERABLE",
            "availability",
            "one request terminates the RPC worker process via stack overflow",
            [],
            None,
        )
        self.assertEqual(block["SEVERITY"], "high")

    def test_sustained_dos_stays_low(self):
        block = verdict_mod.render(
            "VULNERABLE", "availability", "denial of service requiring sustained load", [], None
        )
        self.assertEqual(block["SEVERITY"], "low")

    def test_unknown_capability_is_marked(self):
        block = verdict_mod.render("VULNERABLE", "integrity", "the widget spins backwards", [], None)
        self.assertEqual(block["SEVERITY"], "unrated")
        self.assertIn("unmapped", block["SEVERITY_NOTE"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
