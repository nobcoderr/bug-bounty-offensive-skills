#!/usr/bin/env python3
"""Offline assurance utilities for authorized bug-bounty evidence."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sqlite3
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature


MAX_PRIOR_ART_RESULTS = 12
IDENTITY_REF = re.compile(r"^(ENV|KEYRING|BB_ACCOUNT|MANUAL):[A-Za-z0-9._/@+-]+$")
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_-]{1,}")
STOPWORDS = {
    "and", "the", "for", "with", "from", "into", "that", "this", "then",
    "when", "while", "without", "through", "using", "allows", "allow",
}
SECRET_PATTERNS = [
    ("authorization", re.compile(rb"(?i)authorization\s*:\s*(?:bearer|basic)\s+[A-Za-z0-9._~+/=-]{8,}")),
    ("cookie", re.compile(rb"(?i)(?:cookie|set-cookie)\s*:\s*[^\r\n]{8,}")),
    ("private-key", re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("aws-access-key", re.compile(rb"AKIA[0-9A-Z]{16}")),
    ("credential-assignment", re.compile(
        rb"(?i)(?:password|passwd|api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret)"
        rb"\s*[:=]\s*[\"']?[A-Za-z0-9._~+/=-]{8,}"
    )),
]
REDACTED_LINE = re.compile(
    rb"(?i)^\s*(?:authorization|cookie|set-cookie|password|passwd|api[_-]?key|access[_-]?token|"
    rb"refresh[_-]?token|client[_-]?secret)\s*[:=]\s*(?:(?:bearer|basic)\s+)?"
    rb"(?:<redacted>|\[redacted\]|\{redacted\}|redacted|\*{3,})\s*$"
)


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_path(path: Path) -> str:
    path = path.resolve()
    if path.is_file():
        return sha256_file(path)
    if not path.is_dir():
        raise ValueError(f"path does not exist: {path}")
    rows: list[dict[str, str]] = []
    for item in sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink()):
        rows.append({"path": item.relative_to(path).as_posix(), "sha256": sha256_file(item)})
    return sha256_bytes(canonical_bytes(rows))


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def load_ed25519_private(path: Path) -> Ed25519PrivateKey:
    key = serialization.load_pem_private_key(path.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("evaluator signing key must be Ed25519 PEM")
    return key


def load_ed25519_public(path: Path) -> Ed25519PublicKey:
    key = serialization.load_pem_public_key(path.read_bytes())
    if not isinstance(key, Ed25519PublicKey):
        raise ValueError("trusted evaluator key must be Ed25519 PEM")
    return key


def public_key_fingerprint(key: Ed25519PublicKey) -> str:
    raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return sha256_bytes(raw)


def verify_ed25519(key: Ed25519PublicKey, signature: str | None, payload: bytes) -> bool:
    if not signature:
        return False
    try:
        key.verify(base64.b64decode(signature, validate=True), payload)
        return True
    except (InvalidSignature, ValueError):
        return False


def safe_relative(root: Path, supplied: str) -> tuple[Path, str]:
    root = root.resolve()
    target = (root / supplied).resolve()
    try:
        rel = target.relative_to(root).as_posix()
    except ValueError as exc:
        raise ValueError(f"path escapes root: {supplied}") from exc
    if not target.is_file() or target.is_symlink():
        raise ValueError(f"evidence must be a regular file: {supplied}")
    return target, rel


def benchmark_freeze(args: argparse.Namespace) -> dict[str, Any]:
    workspace = Path(args.workspace).resolve()
    candidates_path = Path(args.candidates).resolve()
    data = load_json(candidates_path)
    findings = data.get("findings", [])
    if not findings or not isinstance(findings, list):
        raise ValueError("candidates must contain a non-empty findings list")
    ids = [row.get("id") for row in findings]
    if any(not isinstance(item, str) or not item for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("finding ids must be unique non-empty strings")
    evidence: dict[str, str] = {}
    for row in findings:
        for supplied in row.get("evidence_files", []):
            target, rel = safe_relative(workspace, supplied)
            evidence[rel] = sha256_file(target)
    body = {
        "schema": "bb-assurance-freeze-v1",
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "workspace": str(workspace),
        "candidates_sha256": sha256_file(candidates_path),
        "candidate_ids": sorted(ids),
        "evidence": dict(sorted(evidence.items())),
    }
    body["freeze_digest"] = sha256_bytes(canonical_bytes(body))
    write_json(Path(args.output), body)
    return body


def benchmark_commit(args: argparse.Namespace) -> dict[str, Any]:
    """Publish a non-revealing oracle commitment before candidate discovery."""
    oracle_path = Path(args.oracle).resolve()
    oracle = load_json(oracle_path)
    expected = oracle.get("expected_ids", [])
    if not isinstance(expected, list) or not expected or any(
        not isinstance(item, str) or not item for item in expected
    ):
        raise ValueError("oracle must contain non-empty expected_ids")
    if args.custody not in {"EXTERNAL_EVALUATOR", "INDEPENDENT_CONTEXT"}:
        raise ValueError("unsupported evaluator custody")
    body = {
        "schema": "bb-assurance-oracle-commitment-v1",
        "custody": args.custody,
        "evaluator_id": args.evaluator_id,
        "oracle_sha256": sha256_file(oracle_path),
        "committed_at": datetime.now(timezone.utc).isoformat(),
    }
    signing_key = None
    if args.custody == "EXTERNAL_EVALUATOR":
        if not args.signing_key:
            raise ValueError("EXTERNAL_EVALUATOR commitment requires --signing-key")
        signing_key = load_ed25519_private(Path(args.signing_key))
        body["evaluator_key_sha256"] = public_key_fingerprint(signing_key.public_key())
    body["commitment_digest"] = sha256_bytes(canonical_bytes(body))
    if signing_key:
        body["signature"] = base64.b64encode(
            signing_key.sign(body["commitment_digest"].encode())
        ).decode()
    write_json(Path(args.output), body)
    return body


def benchmark_attest(args: argparse.Namespace) -> dict[str, Any]:
    """Bind the revealed oracle to a previously frozen candidate set."""
    commitment = load_json(Path(args.commitment))
    frozen = load_json(Path(args.freeze))
    oracle_path = Path(args.oracle).resolve()
    if commitment.get("oracle_sha256") != sha256_file(oracle_path):
        raise ValueError("revealed oracle does not match commitment")
    body = {
        "schema": "bb-assurance-attestation-v1",
        "custody": commitment.get("custody"),
        "oracle_sha256": sha256_file(oracle_path),
        "freeze_digest": frozen.get("freeze_digest"),
        "commitment_digest": commitment.get("commitment_digest"),
    }
    if body["custody"] == "EXTERNAL_EVALUATOR":
        if not args.signing_key:
            raise ValueError("external attestation requires --signing-key")
        signing_key = load_ed25519_private(Path(args.signing_key))
        if commitment.get("evaluator_key_sha256") != public_key_fingerprint(signing_key.public_key()):
            raise ValueError("signing key does not match committed evaluator key")
        body["signature"] = base64.b64encode(signing_key.sign(canonical_bytes(body))).decode()
    write_json(Path(args.output), body)
    return body


def benchmark_score(args: argparse.Namespace) -> dict[str, Any]:
    frozen = load_json(Path(args.freeze))
    oracle_path = Path(args.oracle).resolve()
    oracle = load_json(oracle_path)
    expected = set(oracle.get("expected_ids", []))
    observed = set(frozen.get("candidate_ids", []))
    if not expected:
        raise ValueError("oracle must contain expected_ids")
    workspace = Path(frozen["workspace"]).resolve()
    inside_workspace = False
    try:
        oracle_path.relative_to(workspace)
        inside_workspace = True
    except ValueError:
        pass
    status = "CONTROLLED"
    attestation_ok = False
    commitment_ok = False
    commitment_before_freeze = False
    external_signature_ok = False
    custody = None
    commitment_digest = None
    if args.commitment:
        commitment_path = Path(args.commitment).resolve()
        commitment = load_json(commitment_path)
        commitment_digest = commitment.get("commitment_digest")
        commitment_body = dict(commitment)
        commitment_body.pop("commitment_digest", None)
        commitment_body.pop("signature", None)
        try:
            commitment_before_freeze = (
                datetime.fromisoformat(commitment["committed_at"])
                <= datetime.fromisoformat(frozen["frozen_at"])
            )
        except (KeyError, TypeError, ValueError):
            commitment_before_freeze = False
        commitment_ok = (
            commitment.get("schema") == "bb-assurance-oracle-commitment-v1"
            and commitment_digest == sha256_bytes(canonical_bytes(commitment_body))
            and commitment.get("oracle_sha256") == sha256_file(oracle_path)
            and commitment.get("custody") in {"EXTERNAL_EVALUATOR", "INDEPENDENT_CONTEXT"}
            and bool(commitment.get("evaluator_id"))
            and commitment_before_freeze
        )
        custody = commitment.get("custody")
        trusted_key = None
        if custody == "EXTERNAL_EVALUATOR" and args.trusted_evaluator_key:
            trusted_key = load_ed25519_public(Path(args.trusted_evaluator_key))
            external_signature_ok = (
                commitment.get("evaluator_key_sha256") == public_key_fingerprint(trusted_key)
                and verify_ed25519(
                    trusted_key,
                    commitment.get("signature"),
                    str(commitment_digest).encode(),
                )
            )
            commitment_ok = commitment_ok and external_signature_ok
    if args.attestation:
        attestation = load_json(Path(args.attestation))
        attestation_ok = (
            commitment_ok
            and attestation.get("custody") == custody
            and attestation.get("oracle_sha256") == sha256_file(oracle_path)
            and attestation.get("freeze_digest") == frozen.get("freeze_digest")
            and attestation.get("commitment_digest") == commitment_digest
        )
        if attestation_ok and custody == "EXTERNAL_EVALUATOR":
            attestation_body = dict(attestation)
            attestation_signature = attestation_body.pop("signature", None)
            attestation_ok = bool(trusted_key) and verify_ed25519(
                trusted_key, attestation_signature, canonical_bytes(attestation_body)
            )
    if not inside_workspace and attestation_ok:
        status = (
            "BLIND_EXTERNALLY_ATTESTED"
            if custody == "EXTERNAL_EVALUATOR"
            else "BLIND_INDEPENDENT_CONTEXT_ATTESTED"
        )
    elif not inside_workspace:
        status = "HELD_OUT_UNATTESTED"
    matched = expected & observed
    result = {
        "schema": "bb-assurance-score-v1",
        "evaluation_status": status,
        "expected": len(expected),
        "observed": len(observed),
        "matched": len(matched),
        "false_negatives": sorted(expected - observed),
        "false_positives": sorted(observed - expected),
        "recall": len(matched) / len(expected),
        "precision": len(matched) / len(observed) if observed else 0.0,
        "freeze_digest": frozen.get("freeze_digest"),
        "oracle_sha256": sha256_file(oracle_path),
        "commitment_digest": commitment_digest,
        "commitment_valid": commitment_ok,
        "commitment_before_freeze": commitment_before_freeze,
        "attestation_valid": attestation_ok,
        "external_signature_valid": external_signature_ok,
        "custody": custody,
    }
    write_json(Path(args.output), result)
    return result


def parity(args: argparse.Namespace) -> dict[str, Any]:
    source = Path(args.source).resolve()
    artifact = Path(args.artifact).resolve() if args.artifact else None
    deployed = Path(args.deployed_code_file).resolve() if args.deployed_code_file else None
    source_hash = hash_path(source)
    artifact_hash = hash_path(artifact) if artifact and artifact.exists() else None
    deployed_hash = sha256_file(deployed) if deployed and deployed.is_file() else None
    reasons: list[str] = []
    status = "PARTIAL"
    manifest = load_json(Path(args.build_manifest)) if args.build_manifest else None
    if not artifact_hash or not deployed_hash:
        status = "BLOCKED"
        reasons.append("artifact or supplied deployed-code bytes missing")
    elif artifact_hash != deployed_hash:
        status = "BLOCKED"
        reasons.append("artifact bytes differ from supplied deployed-code bytes")
    elif not manifest:
        reasons.append("build manifest missing; source-to-artifact binding unproven")
    else:
        checks = {
            "source_sha256": manifest.get("source_sha256") == source_hash,
            "artifact_sha256": manifest.get("artifact_sha256") == artifact_hash,
            "commit": bool(args.commit) and manifest.get("commit") == args.commit,
            "build_command": bool(manifest.get("build_command")),
            "toolchain": bool(manifest.get("toolchain")),
        }
        failed = [name for name, ok in checks.items() if not ok]
        if failed:
            reasons.append("build provenance failed: " + ", ".join(failed))
        else:
            status = "PROVEN"
    result = {
        "schema": "bb-assurance-parity-v1",
        "status": status,
        "source": str(source),
        "source_sha256": source_hash,
        "artifact_sha256": artifact_hash,
        "deployed_code_sha256": deployed_hash,
        "artifact_equals_deployed": bool(artifact_hash and artifact_hash == deployed_hash),
        "commit": args.commit or None,
        "config_sha256": hash_path(Path(args.config)) if args.config else None,
        "reasons": reasons,
        "network_queries": 0,
    }
    write_json(Path(args.output), result)
    return result


def tokens(value: Any) -> set[str]:
    if isinstance(value, list):
        value = " ".join(map(str, value))
    return {token for token in TOKEN_RE.findall(str(value).lower()) if token not in STOPWORDS}


def semantic_tokens(record: dict[str, Any]) -> set[str]:
    values: list[str] = []
    for key, weight in (("root_cause", 3), ("boundary", 2), ("sink", 2), ("title", 1), ("tags", 1)):
        value = record.get(key, "")
        text = " ".join(map(str, value)) if isinstance(value, list) else str(value)
        values.extend([text] * weight)
    return tokens(" ".join(values))


def db_connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute(
        "CREATE TABLE IF NOT EXISTS records (id TEXT PRIMARY KEY, data TEXT NOT NULL, semantic TEXT NOT NULL)"
    )
    return connection


def prior_art_add(args: argparse.Namespace) -> dict[str, Any]:
    record = load_json(Path(args.record))
    required = {"id", "title", "root_cause", "boundary", "sink", "url", "status"}
    missing = sorted(required - record.keys())
    if missing:
        raise ValueError("prior-art record missing: " + ", ".join(missing))
    semantic = " ".join(sorted(semantic_tokens(record)))
    with db_connect(Path(args.db)) as connection:
        connection.execute(
            "INSERT OR REPLACE INTO records(id, data, semantic) VALUES (?, ?, ?)",
            (record["id"], canonical_bytes(record).decode(), semantic),
        )
    return {"status": "ADDED", "id": record["id"]}


def prior_art_search(args: argparse.Namespace) -> list[dict[str, Any]]:
    query = load_json(Path(args.query))
    query_tokens = semantic_tokens(query)
    if not query_tokens:
        raise ValueError("query has no semantic tokens")
    results: list[tuple[float, str, dict[str, Any]]] = []
    with db_connect(Path(args.db)) as connection:
        for record_id, data, semantic in connection.execute("SELECT id, data, semantic FROM records"):
            candidate_tokens = set(semantic.split())
            union = query_tokens | candidate_tokens
            score = len(query_tokens & candidate_tokens) / len(union) if union else 0.0
            if score:
                record = json.loads(data)
                results.append((score, record_id, record))
    results.sort(key=lambda row: (-row[0], row[1]))
    output = [
        {
            "similarity": round(score, 6),
            "id": record_id,
            "title": record["title"],
            "url": record["url"],
            "root_cause": record["root_cause"],
            "boundary": record["boundary"],
            "sink": record["sink"],
            "duplicate_verdict": "REQUIRES_PRIMARY_REVIEW",
        }
        for score, record_id, record in results[: min(args.limit, MAX_PRIOR_ART_RESULTS)]
    ]
    if args.output:
        write_json(Path(args.output), output)
    return output


def secret_hits(path: Path) -> list[str]:
    hits: set[str] = set()
    for line in path.read_bytes().splitlines():
        if REDACTED_LINE.fullmatch(line):
            continue
        for name, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                hits.add(name)
    return sorted(hits)


def evidence_pack(args: argparse.Namespace) -> dict[str, Any]:
    root = Path(args.root).resolve()
    spec_path = Path(args.spec).resolve()
    spec = load_json(spec_path)
    if not spec.get("candidate_ids") or not spec.get("baseline") or not spec.get("negative_controls"):
        raise ValueError("spec requires candidate_ids, baseline, and negative_controls")
    files: list[tuple[Path, str]] = [safe_relative(root, item) for item in spec.get("files", [])]
    if not files:
        raise ValueError("spec requires at least one evidence file")
    findings: dict[str, list[str]] = {}
    manifest_files: list[dict[str, Any]] = []
    for path, rel in files:
        hits = secret_hits(path)
        if hits:
            findings[rel] = hits
        manifest_files.append({"path": rel, "sha256": sha256_file(path), "size": path.stat().st_size})
    if findings:
        raise ValueError("secret scan failed: " + json.dumps(findings, sort_keys=True))
    manifest = {
        "schema": "bb-assurance-evidence-v1",
        "candidate_ids": sorted(spec["candidate_ids"]),
        "baseline": spec["baseline"],
        "negative_controls": spec["negative_controls"],
        "tool_versions": spec.get("tool_versions", {}),
        "files": sorted(manifest_files, key=lambda row: row["path"]),
        "spec_sha256": sha256_file(spec_path),
        "redaction_scan": "PASS",
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, rel in sorted(files, key=lambda row: row[1]):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        info = zipfile.ZipInfo("MANIFEST.json", date_time=(1980, 1, 1, 0, 0, 0))
        info.external_attr = 0o100644 << 16
        archive.writestr(info, canonical_bytes(manifest) + b"\n", compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    result = {"status": "PASS", "output": str(output.resolve()), "sha256": sha256_file(output), **manifest}
    if args.manifest_output:
        write_json(Path(args.manifest_output), result)
    return result


def identity_init(args: argparse.Namespace) -> dict[str, Any]:
    state = {"schema": "bb-assurance-identities-v1", "identities": []}
    write_json(Path(args.output), state)
    return state


def identity_add(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.state)
    data = load_json(path)
    if not IDENTITY_REF.fullmatch(args.secret_ref):
        raise ValueError("secret-ref must be a reference, never a credential value")
    if any(item["alias"] == args.alias for item in data.get("identities", [])):
        raise ValueError("identity alias already exists")
    data.setdefault("identities", []).append({
        "alias": args.alias,
        "role": args.role,
        "tenant": args.tenant,
        "secret_ref": args.secret_ref,
        "state": "READY",
        "cleanup": "NOT_REQUIRED",
    })
    data["identities"].sort(key=lambda item: item["alias"])
    write_json(path, data)
    return data


def identity_state(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.state)
    data = load_json(path)
    target = next((item for item in data.get("identities", []) if item["alias"] == args.alias), None)
    if not target:
        raise ValueError("identity alias not found")
    target["state"] = args.identity_state
    target["cleanup"] = args.cleanup
    write_json(path, data)
    return data


def self_test() -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="bb-assurance-") as temporary:
        base = Path(temporary)
        workspace = base / "target"
        evaluator = base / "evaluator"
        workspace.mkdir()
        evaluator.mkdir()
        evidence = workspace / "proof.txt"
        evidence.write_text("baseline denied; patched control denied\n", encoding="utf-8")
        candidates = workspace / "candidates.json"
        write_json(candidates, {"findings": [{"id": "F-1", "evidence_files": ["proof.txt"]}]})
        oracle_path = evaluator / "oracle.json"
        write_json(oracle_path, {"expected_ids": ["F-1"]})
        commitment_path = evaluator / "commitment.json"
        commitment = benchmark_commit(argparse.Namespace(
            oracle=str(oracle_path), custody="INDEPENDENT_CONTEXT",
            evaluator_id="self-test-evaluator", signing_key=None,
            output=str(commitment_path),
        ))
        external_private = Ed25519PrivateKey.generate()
        external_private_path = evaluator / "external-private.pem"
        external_public_path = evaluator / "external-public.pem"
        external_private_path.write_bytes(external_private.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
        external_public_path.write_bytes(external_private.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        external_commitment_path = evaluator / "external-commitment.json"
        benchmark_commit(argparse.Namespace(
            oracle=str(oracle_path), custody="EXTERNAL_EVALUATOR",
            evaluator_id="external-self-test", signing_key=str(external_private_path),
            output=str(external_commitment_path),
        ))
        freeze_path = base / "freeze.json"
        frozen = benchmark_freeze(argparse.Namespace(
            workspace=str(workspace), candidates=str(candidates), output=str(freeze_path)
        ))
        attestation_path = evaluator / "attestation.json"
        benchmark_attest(argparse.Namespace(
            commitment=str(commitment_path), freeze=str(freeze_path),
            oracle=str(oracle_path), signing_key=None, output=str(attestation_path),
        ))
        score = benchmark_score(argparse.Namespace(
            freeze=str(freeze_path), oracle=str(oracle_path), attestation=str(attestation_path),
            commitment=str(commitment_path),
            trusted_evaluator_key=None,
            output=str(base / "score.json"),
        ))
        external_attestation_path = evaluator / "external-attestation.json"
        benchmark_attest(argparse.Namespace(
            commitment=str(external_commitment_path), freeze=str(freeze_path),
            oracle=str(oracle_path), signing_key=str(external_private_path),
            output=str(external_attestation_path),
        ))
        external_score = benchmark_score(argparse.Namespace(
            freeze=str(freeze_path), oracle=str(oracle_path),
            commitment=str(external_commitment_path),
            attestation=str(external_attestation_path),
            trusted_evaluator_key=str(external_public_path),
            output=str(base / "external-score.json"),
        ))
        wrong_public_path = evaluator / "wrong-public.pem"
        wrong_public_path.write_bytes(Ed25519PrivateKey.generate().public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        rejected_false_external = benchmark_score(argparse.Namespace(
            freeze=str(freeze_path), oracle=str(oracle_path),
            commitment=str(external_commitment_path),
            attestation=str(external_attestation_path),
            trusted_evaluator_key=str(wrong_public_path),
            output=str(base / "wrong-external-score.json"),
        ))["evaluation_status"] == "HELD_OUT_UNATTESTED"
        artifact = base / "artifact.bin"
        deployed = base / "deployed.bin"
        artifact.write_bytes(b"runtime-bytecode")
        deployed.write_bytes(b"runtime-bytecode")
        build_manifest = base / "build.json"
        write_json(build_manifest, {
            "source_sha256": hash_path(workspace),
            "artifact_sha256": hash_path(artifact),
            "commit": "test-commit",
            "build_command": "test-build",
            "toolchain": "test-toolchain",
        })
        parity_result = parity(argparse.Namespace(
            source=str(workspace), artifact=str(artifact), deployed_code_file=str(deployed),
            build_manifest=str(build_manifest), commit="test-commit", config=None,
            output=str(base / "parity.json"),
        ))
        db = base / "prior-art.sqlite"
        record = base / "record.json"
        write_json(record, {
            "id": "P-1", "title": "Cross wallet replay",
            "root_cause": "signature omits contract identity", "boundary": "wallet instance",
            "sink": "protected call", "url": "https://example.invalid/report",
            "status": "valid-fixed", "tags": ["signature", "replay"],
        })
        prior_art_add(argparse.Namespace(db=str(db), record=str(record)))
        query = base / "query.json"
        write_json(query, {
            "title": "Sibling executor replay", "root_cause": "signature omits executor contract identity",
            "boundary": "wallet instance", "sink": "protected call", "tags": ["signature"],
        })
        matches = prior_art_search(argparse.Namespace(db=str(db), query=str(query), limit=12, output=None))
        spec = workspace / "spec.json"
        write_json(spec, {
            "candidate_ids": ["F-1"], "files": ["proof.txt"], "baseline": "denied",
            "negative_controls": ["patched denied"], "tool_versions": {"self-test": "1"},
        })
        bundle = evidence_pack(argparse.Namespace(
            root=str(workspace), spec=str(spec), output=str(base / "evidence.zip"), manifest_output=None
        ))
        redacted = workspace / "redacted.txt"
        redacted.write_text("Cookie: [REDACTED]\n", encoding="utf-8")
        redacted_spec = workspace / "redacted-spec.json"
        write_json(redacted_spec, {
            "candidate_ids": ["F-1"], "files": ["redacted.txt"], "baseline": "denied",
            "negative_controls": ["patched denied"],
        })
        redacted_bundle = evidence_pack(argparse.Namespace(
            root=str(workspace), spec=str(redacted_spec), output=str(base / "redacted.zip"),
            manifest_output=None,
        ))
        secret = workspace / "secret.txt"
        secret.write_text("Authorization: Bearer abcdefghijklmnopqrstuvwxyz\n", encoding="utf-8")
        bad_spec = workspace / "bad-spec.json"
        write_json(bad_spec, {
            "candidate_ids": ["F-1"], "files": ["secret.txt"], "baseline": "denied",
            "negative_controls": ["patched denied"],
        })
        rejected_secret = False
        try:
            evidence_pack(argparse.Namespace(
                root=str(workspace), spec=str(bad_spec), output=str(base / "bad.zip"), manifest_output=None
            ))
        except ValueError:
            rejected_secret = True
        identities = base / "identities.json"
        identity_init(argparse.Namespace(output=str(identities)))
        identity_add(argparse.Namespace(
            state=str(identities), alias="attacker", role="member", tenant="tenant-a",
            secret_ref="BB_ACCOUNT:attacker",
        ))
        passed = (
            score["evaluation_status"] == "BLIND_INDEPENDENT_CONTEXT_ATTESTED"
            and score["commitment_valid"] and score["attestation_valid"]
            and external_score["evaluation_status"] == "BLIND_EXTERNALLY_ATTESTED"
            and external_score["external_signature_valid"]
            and rejected_false_external
            and score["recall"] == 1.0 and score["precision"] == 1.0
            and parity_result["status"] == "PROVEN"
            and matches and matches[0]["id"] == "P-1"
            and bundle["redaction_scan"] == "PASS"
            and redacted_bundle["redaction_scan"] == "PASS"
            and rejected_secret
            and load_json(identities)["identities"][0]["secret_ref"] == "BB_ACCOUNT:attacker"
        )
        result = {
            "status": "PASS" if passed else "FAIL",
            "benchmark": score["evaluation_status"],
            "external_benchmark": external_score["evaluation_status"],
            "false_external_negative_control": rejected_false_external,
            "parity": parity_result["status"],
            "prior_art_matches": len(matches),
            "evidence": bundle["redaction_scan"],
            "secret_negative_control": rejected_secret,
            "visible_redaction_control": redacted_bundle["redaction_scan"] == "PASS",
            "identity_secret_free": True,
        }
        if not passed:
            raise AssertionError(result)
        return result


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    item = commands.add_parser("benchmark-freeze")
    item.add_argument("--workspace", required=True)
    item.add_argument("--candidates", required=True)
    item.add_argument("--output", required=True)
    item = commands.add_parser("benchmark-commit")
    item.add_argument("--oracle", required=True)
    item.add_argument("--custody", choices=("EXTERNAL_EVALUATOR", "INDEPENDENT_CONTEXT"), required=True)
    item.add_argument("--evaluator-id", required=True)
    item.add_argument("--signing-key")
    item.add_argument("--output", required=True)
    item = commands.add_parser("benchmark-attest")
    item.add_argument("--commitment", required=True)
    item.add_argument("--freeze", required=True)
    item.add_argument("--oracle", required=True)
    item.add_argument("--signing-key")
    item.add_argument("--output", required=True)
    item = commands.add_parser("benchmark-score")
    item.add_argument("--freeze", required=True)
    item.add_argument("--oracle", required=True)
    item.add_argument("--commitment", required=True)
    item.add_argument("--attestation")
    item.add_argument("--trusted-evaluator-key")
    item.add_argument("--output", required=True)
    item = commands.add_parser("parity")
    item.add_argument("--source", required=True)
    item.add_argument("--artifact")
    item.add_argument("--deployed-code-file")
    item.add_argument("--build-manifest")
    item.add_argument("--commit")
    item.add_argument("--config")
    item.add_argument("--output", required=True)
    item = commands.add_parser("prior-art-add")
    item.add_argument("--db", required=True)
    item.add_argument("--record", required=True)
    item = commands.add_parser("prior-art-search")
    item.add_argument("--db", required=True)
    item.add_argument("--query", required=True)
    item.add_argument("--limit", type=int, default=8)
    item.add_argument("--output")
    item = commands.add_parser("evidence-pack")
    item.add_argument("--root", required=True)
    item.add_argument("--spec", required=True)
    item.add_argument("--output", required=True)
    item.add_argument("--manifest-output")
    item = commands.add_parser("identity-init")
    item.add_argument("--output", required=True)
    item = commands.add_parser("identity-add")
    item.add_argument("--state", required=True)
    item.add_argument("--alias", required=True)
    item.add_argument("--role", required=True)
    item.add_argument("--tenant", required=True)
    item.add_argument("--secret-ref", required=True)
    item = commands.add_parser("identity-state")
    item.add_argument("--state", required=True)
    item.add_argument("--alias", required=True)
    item.add_argument("--identity-state", choices=["READY", "USED", "CLEANUP_PENDING", "CLEAN"], required=True)
    item.add_argument("--cleanup", choices=["NOT_REQUIRED", "PENDING", "COMPLETE"], required=True)
    commands.add_parser("self-test")
    return root


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "benchmark-freeze":
            result = benchmark_freeze(args)
        elif args.command == "benchmark-commit":
            result = benchmark_commit(args)
        elif args.command == "benchmark-attest":
            result = benchmark_attest(args)
        elif args.command == "benchmark-score":
            result = benchmark_score(args)
        elif args.command == "parity":
            result = parity(args)
        elif args.command == "prior-art-add":
            result = prior_art_add(args)
        elif args.command == "prior-art-search":
            result = prior_art_search(args)
        elif args.command == "evidence-pack":
            result = evidence_pack(args)
        elif args.command == "identity-init":
            result = identity_init(args)
        elif args.command == "identity-add":
            result = identity_add(args)
        elif args.command == "identity-state":
            result = identity_state(args)
        else:
            result = self_test()
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
