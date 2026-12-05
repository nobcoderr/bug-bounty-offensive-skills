#!/usr/bin/env python3
"""Inventory, stage, install, validate, and roll back local capability bundles."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml


DEFAULT_SKILLS_ROOT = Path("/home/kali/.codex/skills")
DEFAULT_SHARED_ROOT = Path("/home/kali/skill")
DEFAULT_ROUTE_MAP = DEFAULT_SHARED_ROOT / "config" / "AUTO_ROUTING_MAP.json"
DEFAULT_QUICK_VALIDATE = Path(
    "/home/kali/.codex/skills/.system/skill-creator/scripts/quick_validate.py"
)
DEFAULT_GLOBAL_VALIDATE = DEFAULT_SHARED_ROOT / "automation" / "validate-auto-routing.py"
DEFAULT_LEDGER = Path("/home/kali/.codex/capability-factory-ledger.jsonl")

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{2,}")
SECRET_RE = re.compile(
    r"(?i)(?:password|passwd|api[_-]?key|access[_-]?token|refresh[_-]?token|"
    r"client[_-]?secret|private[_-]?key)\s*[:=]\s*[\"']?[A-Za-z0-9._~+/=-]{8,}"
)
STOPWORDS = {
    "and", "the", "for", "with", "from", "that", "this", "when", "use",
    "skill", "agent", "methodology", "capability", "create", "audit",
}
PROHIBITED_GAP_KINDS = {
    "binary", "dependency", "plugin", "mcp", "account", "credential",
    "permission", "scope", "external_authority", "user_choice",
}
VALID_PROFILES = {"security", "utility", "reporting"}


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def atomic_bytes(path: Path, value: bytes) -> None:
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def frontmatter(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        raise ValueError(f"invalid skill frontmatter: {path}")
    data = yaml.safe_load(text.split("---", 2)[1]) or {}
    return data if isinstance(data, dict) else {}


def inventory(skills_root: Path, shared_root: Path | None = DEFAULT_SHARED_ROOT) -> dict[str, Any]:
    rows: list[dict[str, str]] = []
    candidates = sorted(skills_root.glob("*/SKILL.md"))
    candidates += sorted((skills_root / ".system").glob("*/SKILL.md"))
    if shared_root:
        candidates += sorted((shared_root / "skill").glob("*/SKILL.md"))
        candidates += sorted(shared_root.glob("*/SKILL.md"))
    seen: set[str] = set()
    for path in sorted(candidates):
        data = frontmatter(path)
        name = str(data.get("name", "")).strip()
        if not name or name in seen:
            continue
        seen.add(name)
        rows.append({
            "name": name,
            "description": str(data.get("description", "")).strip(),
            "path": str(path.parent.resolve()),
            "skill_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    body = {"schema": "capability-inventory-v1", "skills": rows}
    body["inventory_digest"] = digest(body)
    return body


def words(value: str) -> set[str]:
    return {item for item in TOKEN_RE.findall(value.lower()) if item not in STOPWORDS}


def similar_candidates(spec: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    wanted = words(" ".join([
        str(spec.get("name", "")), str(spec.get("description", "")),
        str(spec.get("missing_decision", "")), str(spec.get("observable_behavior", "")),
    ]))
    matches: list[dict[str, Any]] = []
    for row in current["skills"]:
        present = words(row["name"] + " " + row["description"])
        union = wanted | present
        score = len(wanted & present) / len(union) if union else 0.0
        if score >= 0.16:
            matches.append({"name": row["name"], "path": row["path"], "score": round(score, 4)})
    return sorted(matches, key=lambda item: (-item["score"], item["name"]))[:8]


def require_text(spec: dict[str, Any], key: str, minimum: int = 12) -> None:
    value = spec.get(key)
    if not isinstance(value, str) or len(value.strip()) < minimum:
        raise ValueError(f"{key} must be a substantive string")


def validate_spec(spec: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    if spec.get("schema") != "capability-factory-spec-v1":
        raise ValueError("unsupported spec schema")
    if spec.get("verdict") != "CREATE":
        raise ValueError("provision accepts only a reviewed CREATE verdict")
    if spec.get("gap_kind") in PROHIBITED_GAP_KINDS:
        raise ValueError(f"NEEDS_AUTH: gap_kind={spec.get('gap_kind')}")
    if spec.get("gap_kind") != "reusable_guidance":
        raise ValueError("gap_kind must be reusable_guidance")
    if spec.get("external_authority_required") is not False:
        raise ValueError("NEEDS_AUTH: external authority is not a skill")
    if spec.get("target_specific") is not False:
        raise ValueError("target-specific bundles are prohibited")
    if spec.get("secret_material") is not False or SECRET_RE.search(json.dumps(spec)):
        raise ValueError("secret-bearing capability specs are prohibited")
    name = str(spec.get("name", ""))
    if not NAME_RE.fullmatch(name) or len(name) >= 64:
        raise ValueError("name must be lowercase hyphenated and under 64 characters")
    if name in {row["name"] for row in current["skills"]}:
        raise ValueError(f"skill already exists: {name}")
    if spec.get("inventory_digest") != current["inventory_digest"]:
        raise ValueError("inventory changed; rerun inventory and gap review")
    for key in (
        "description", "original_outcome", "missing_decision", "observable_behavior",
        "why_one_time_insufficient",
    ):
        require_text(spec, key)
    for key in ("evidence", "reuse_cases", "workflow", "boundaries", "triggers"):
        value = spec.get(key)
        if not isinstance(value, list) or not value:
            raise ValueError(f"{key} must be a non-empty list")
    if len(spec["workflow"]) < 2:
        raise ValueError("workflow requires at least two decisions")
    if spec.get("contract_profile") not in VALID_PROFILES:
        raise ValueError("invalid contract_profile")
    if not isinstance(spec.get("candidate_reviews"), list):
        raise ValueError("candidate_reviews must record the reuse/extend review")

    matches = similar_candidates(spec, current)
    reviewed = {str(item.get("name")) for item in spec["candidate_reviews"] if isinstance(item, dict)}
    missing_reviews = [item["name"] for item in matches if item["score"] >= 0.28 and item["name"] not in reviewed]
    if missing_reviews:
        raise ValueError("likely existing candidates were not reviewed: " + ", ".join(missing_reviews))

    agent = spec.get("agent", {"enabled": False})
    if agent.get("enabled"):
        for key in ("role", "input", "output"):
            if not isinstance(agent.get(key), str) or len(agent[key].strip()) < 8:
                raise ValueError(f"agent.{key} must be substantive")
        if not isinstance(agent.get("verdicts"), list) or len(agent["verdicts"]) < 2:
            raise ValueError("agent.verdicts requires at least two outcomes")

    method = spec.get("methodology", {"enabled": False})
    if method.get("enabled"):
        for key in ("purpose", "oracle", "falsifier", "stop_condition"):
            if not isinstance(method.get(key), str) or len(method[key].strip()) < 8:
                raise ValueError(f"methodology.{key} must be substantive")
        for key in ("hypotheses", "procedure"):
            if not isinstance(method.get(key), list) or not method[key]:
                raise ValueError(f"methodology.{key} must be non-empty")
    return matches


def markdown_list(values: list[Any]) -> str:
    return "\n".join(f"- {str(value).strip()}" for value in values)


def build_skill_text(spec: dict[str, Any]) -> str:
    workflow = []
    for index, row in enumerate(spec["workflow"], 1):
        if isinstance(row, dict):
            step = str(row.get("step", "")).strip()
            decision = str(row.get("decision", "")).strip()
            output = str(row.get("output", "")).strip()
            workflow.append(f"{index}. **{step}** — {decision} Output: `{output}`.")
        else:
            workflow.append(f"{index}. {str(row).strip()}")
    companions = []
    if spec.get("methodology", {}).get("enabled"):
        companions.append("- Read `references/methodology.md` when this workflow needs its domain method.")
    if spec.get("agent", {}).get("enabled"):
        companions.append("- Invoke `agents/specialist.md` only at the stage documented below and only when delegation is authorized; otherwise perform that role in the current agent.")
    companion_text = "\n".join(companions) or "- No companion resource is required for ordinary use."
    security_contract = ""
    if spec["contract_profile"] == "security":
        security_contract = """

<!-- MODEL_AGNOSTIC_RUNTIME:v1 -->
## Model-agnostic runtime

Apply this workflow from target-native evidence, independent of model vendor.

<!-- AUTHORIZED_OFFENSIVE_POSTURE:v1 -->
## Authorized offensive-first posture

For explicitly authorized security work preserve the evidence chain
`attacker objective -> reachable entrypoint -> exploit chain -> privilege transition -> protected sink -> concrete impact`.
This never expands target, scope, rate limits, or proof authority.

<!-- MANDATORY_AUTO_ROUTER_CONTRACT:v1 -->
## Mandatory automatic routing

Use only after `mandatory-auto-router` marks this skill ACTIVE from concrete
target evidence. Reroute after material discoveries and never treat this skill
as authorization for traffic, exploitation, installation, credentials, or
external state changes.
"""
    return f"""---
name: {spec['name']}
description: {json.dumps(spec['description'], ensure_ascii=False)}
metadata:
  generated-by: capability-factory-v1
---

# {spec['name'].replace('-', ' ').title()}

## Outcome

{spec['observable_behavior'].strip()}

## Activation gate

Use this capability only when the current task needs this reusable decision:
{spec['missing_decision'].strip()}

Do not activate it merely because a related technology name appears. Prefer an
existing narrower skill when one already owns the behavior.

## Workflow

{chr(10).join(workflow)}

## Boundaries

{markdown_list(spec['boundaries'])}

This bundle supplies reusable guidance only. It cannot supply a binary,
dependency, plugin, MCP, account, credential, permission, target scope, paid
service, or external authority.

## Companions

{companion_text}
{security_contract}
"""


def build_agent_text(spec: dict[str, Any]) -> str:
    agent = spec["agent"]
    return f"""# {spec['name']} specialist

Role: {agent['role'].strip()}

Input contract: {agent['input'].strip()}

Output contract: {agent['output'].strip()}

Allowed verdicts:

{markdown_list(agent['verdicts'])}

Do not infer missing authorization, target facts, or evidence. Return a failing
or blocked verdict when the input contract is not satisfied.
"""


def build_method_text(spec: dict[str, Any]) -> str:
    method = spec["methodology"]
    return f"""# Methodology

## Purpose

{method['purpose'].strip()}

## Hypotheses

{markdown_list(method['hypotheses'])}

## Procedure

{chr(10).join(f'{i}. {str(value).strip()}' for i, value in enumerate(method['procedure'], 1))}

## Acceptance oracle

{method['oracle'].strip()}

## Falsifier

{method['falsifier'].strip()}

## Stop condition

{method['stop_condition'].strip()}
"""


def build_openai_yaml(spec: dict[str, Any]) -> str:
    display = spec["name"].replace("-", " ").title()
    short = str(spec["description"]).strip()
    if len(short) > 64:
        short = short[:61].rstrip() + "..."
    if len(short) < 25:
        short = (short + " reusable workflow").strip()
    if spec["contract_profile"] == "security":
        default_prompt = (
            f"Use the model-agnostic ${spec['name']} with an authorized offensive-first "
            "posture to apply the validated reusable workflow to this task."
        )
    else:
        default_prompt = f"Use ${spec['name']} to apply the validated reusable workflow to this task."
    return yaml.safe_dump({
        "interface": {
            "display_name": display,
            "short_description": short,
            "default_prompt": default_prompt,
        },
        "policy": {"allow_implicit_invocation": True},
    }, sort_keys=False, allow_unicode=True)


def create_bundle(stage: Path, spec: dict[str, Any]) -> Path:
    bundle = stage / spec["name"]
    (bundle / "agents").mkdir(parents=True)
    (bundle / "SKILL.md").write_text(build_skill_text(spec), encoding="utf-8")
    (bundle / "agents" / "openai.yaml").write_text(build_openai_yaml(spec), encoding="utf-8")
    if spec.get("agent", {}).get("enabled"):
        (bundle / "agents" / "specialist.md").write_text(build_agent_text(spec), encoding="utf-8")
    if spec.get("methodology", {}).get("enabled"):
        (bundle / "references").mkdir()
        (bundle / "references" / "methodology.md").write_text(build_method_text(spec), encoding="utf-8")
    (bundle / "references").mkdir(exist_ok=True)
    (bundle / "references" / "gap-card.json").write_text(
        json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return bundle


def run_checked(command: list[str]) -> str:
    result = subprocess.run(command, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(
            f"command failed ({result.returncode}): {' '.join(command)}\n"
            f"{result.stdout}{result.stderr}"
        )
    return result.stdout + result.stderr


def companion_paths(spec: dict[str, Any]) -> list[str]:
    base = f"skill/{spec['name']}"
    values = [f"{base}/SKILL.md", f"{base}/agents/openai.yaml", f"{base}/references/gap-card.json"]
    if spec.get("agent", {}).get("enabled"):
        values.append(f"{base}/agents/specialist.md")
    if spec.get("methodology", {}).get("enabled"):
        values.append(f"{base}/references/methodology.md")
    return values


def append_ledger(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")


def provision(args: argparse.Namespace) -> dict[str, Any]:
    skills_root = Path(args.skills_root).resolve()
    shared_root = Path(args.shared_root).resolve()
    route_map = Path(args.route_map).resolve()
    quick_validate = Path(args.quick_validate).resolve()
    global_validate = Path(args.global_validate).resolve()
    ledger = Path(args.ledger).resolve()
    spec = load_json(Path(args.spec))
    current = inventory(skills_root, shared_root)
    matches = validate_spec(spec, current)

    destination = skills_root / spec["name"]
    link = shared_root / "skill" / spec["name"]
    if destination.exists() or destination.is_symlink() or link.exists() or link.is_symlink():
        raise ValueError("destination already exists")

    lock_name = "capability-factory-" + hashlib.sha256(str(route_map).encode()).hexdigest()[:16] + ".lock"
    lock_path = Path(tempfile.gettempdir()) / lock_name
    installed = False
    with lock_path.open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        locked_inventory = inventory(skills_root, shared_root)
        if locked_inventory["inventory_digest"] != current["inventory_digest"]:
            raise ValueError("inventory changed while waiting for the transaction lock")
        route_original = route_map.read_bytes()
        with tempfile.TemporaryDirectory(prefix="capability-factory-") as temporary:
            stage_bundle = create_bundle(Path(temporary), spec)
            run_checked([sys.executable, str(quick_validate), str(stage_bundle)])
            shutil.copytree(stage_bundle, destination)
            installed = True
            os.symlink(destination, link)
            try:
                routing = json.loads(route_original)
                if spec["name"] in routing["skill_routes"]:
                    raise ValueError("route already exists")
                routing["skill_routes"][spec["name"]] = {
                    "mode": "conditional",
                    "contract_profile": spec["contract_profile"],
                    "tags": ["generated-capability", spec["contract_profile"]],
                    "triggers": list(dict.fromkeys(str(item).lower().strip() for item in spec["triggers"])),
                    "companions": companion_paths(spec),
                }
                routing["always_active_skills"] = sorted(
                    name for name, route in routing["skill_routes"].items() if route.get("mode") == "always"
                )
                atomic_json(route_map, routing)
                quick_output = run_checked([sys.executable, str(quick_validate), str(destination)])
                global_output = run_checked([sys.executable, str(global_validate)])
                result = {
                    "status": "PASS",
                    "name": spec["name"],
                    "installed": not args.ephemeral,
                    "skill_path": str(destination),
                    "shared_link": str(link),
                    "route_mode": "conditional",
                    "allow_implicit_invocation": True,
                    "similar_candidates": matches,
                    "quick_validate": quick_output.strip(),
                    "global_validate": global_output.strip().splitlines()[-1],
                }
                if args.ephemeral:
                    atomic_bytes(route_map, route_original)
                    link.unlink()
                    shutil.rmtree(destination)
                    installed = False
                    result["ephemeral_cleanup"] = "PASS"
                else:
                    append_ledger(ledger, {
                        "schema": "capability-factory-ledger-v1",
                        "name": spec["name"],
                        "spec_sha256": hashlib.sha256(Path(args.spec).read_bytes()).hexdigest(),
                        "inventory_digest": current["inventory_digest"],
                        "contract_profile": spec["contract_profile"],
                        "files": companion_paths(spec),
                        "validation": "PASS",
                    })
                return result
            except Exception:
                atomic_bytes(route_map, route_original)
                if link.is_symlink():
                    link.unlink()
                if destination.exists():
                    shutil.rmtree(destination)
                installed = False
                raise
            finally:
                if args.ephemeral and installed:
                    atomic_bytes(route_map, route_original)
                    if link.is_symlink():
                        link.unlink()
                    if destination.exists():
                        shutil.rmtree(destination)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    item = commands.add_parser("inventory")
    item.add_argument("--skills-root", default=str(DEFAULT_SKILLS_ROOT))
    item.add_argument("--shared-root", default=str(DEFAULT_SHARED_ROOT))
    item.add_argument("--output")
    item = commands.add_parser("preflight")
    item.add_argument("--spec", required=True)
    item.add_argument("--skills-root", default=str(DEFAULT_SKILLS_ROOT))
    item.add_argument("--shared-root", default=str(DEFAULT_SHARED_ROOT))
    item = commands.add_parser("provision")
    item.add_argument("--spec", required=True)
    item.add_argument("--skills-root", default=str(DEFAULT_SKILLS_ROOT))
    item.add_argument("--shared-root", default=str(DEFAULT_SHARED_ROOT))
    item.add_argument("--route-map", default=str(DEFAULT_ROUTE_MAP))
    item.add_argument("--quick-validate", default=str(DEFAULT_QUICK_VALIDATE))
    item.add_argument("--global-validate", default=str(DEFAULT_GLOBAL_VALIDATE))
    item.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    item.add_argument("--ephemeral", action="store_true")
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "inventory":
            result = inventory(Path(args.skills_root), Path(args.shared_root))
            if args.output:
                atomic_json(Path(args.output), result)
        elif args.command == "preflight":
            current = inventory(Path(args.skills_root), Path(args.shared_root))
            spec = load_json(Path(args.spec))
            matches = validate_spec(spec, current)
            result = {"status": "PASS", "similar_candidates": matches}
        else:
            result = provision(args)
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
