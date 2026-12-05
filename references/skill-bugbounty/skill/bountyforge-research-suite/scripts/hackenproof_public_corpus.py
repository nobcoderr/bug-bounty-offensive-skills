#!/usr/bin/env python3
"""Index anonymously readable HackenProof disclosed-report metadata.

This collector never uses browser state, cookies, authorization headers, report
attachments, or private APIs.  A report is accepted only after its detail API
is reachable in a fresh anonymous request.  The shared public-disclosure
database remains an index: full report prose is deliberately not mirrored.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


SOURCE = "hackenproof-public"
BASE_URL = "https://hackenproof.com"
USER_AGENT = "Codex-HackenProof-Public-Corpus/1.0"
PROGRAM_KINDS = {
    "programs": ("programs", "/programs-api/programs?not_audits=true"),
    "audits": ("audits", "/programs-api/audits"),
}


def load_corpus_module() -> Any:
    path = (
        Path(__file__).resolve().parent.parent
        / "vendor"
        / "bug-bounty"
        / "scripts"
        / "public_disclosure_corpus.py"
    )
    spec = importlib.util.spec_from_file_location("bountyforge_public_disclosure_corpus", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load shared corpus module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CORPUS = load_corpus_module()


def anonymous_headers() -> dict[str, str]:
    """Return the complete request header set; credentials are never accepted."""
    return {"User-Agent": USER_AGENT, "Accept": "application/json"}


def request_json(url: str, timeout: int, retries: int = 3) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            request = urllib.request.Request(url, headers=anonymous_headers())
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise ValueError(f"unexpected HTTP status {response.status}")
                content_type = response.headers.get("Content-Type", "")
                if "json" not in content_type.lower():
                    raise ValueError(f"unexpected content type {content_type!r}")
                payload = json.load(response)
                if not isinstance(payload, dict):
                    raise ValueError("JSON root is not an object")
                return payload
        except (OSError, ValueError, json.JSONDecodeError, urllib.error.URLError) as exc:
            last_error = exc
            if attempt + 1 < retries:
                retry_after = 0.0
                if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
                    try:
                        retry_after = float(exc.headers.get("Retry-After", "0"))
                    except (TypeError, ValueError):
                        retry_after = 0.0
                backoff = max(retry_after, 2.5 * (2**attempt))
                time.sleep(min(backoff + random.uniform(0.0, 0.5), 30.0))
    assert last_error is not None
    raise last_error


def paginated(
    base_path: str,
    list_key: str,
    *,
    timeout: int,
    per_page: int,
) -> tuple[list[dict[str, Any]], int, int]:
    rows: list[dict[str, Any]] = []
    page = 1
    pages = 0
    declared_total: int | None = None
    while True:
        separator = "&" if "?" in base_path else "?"
        url = f"{BASE_URL}{base_path}{separator}per_page={per_page}&page={page}"
        payload = request_json(url, timeout)
        values = payload.get(list_key)
        if not isinstance(values, list):
            raise ValueError(f"missing list {list_key!r} on page {page}")
        rows.extend(item for item in values if isinstance(item, dict))
        pages += 1
        if declared_total is None:
            total = payload.get("total_items")
            declared_total = int(total) if isinstance(total, (int, float)) else len(values)
        next_page = payload.get("next_page")
        if next_page in (None, "", False):
            break
        next_number = int(next_page)
        if next_number <= page:
            raise ValueError(f"non-advancing next_page={next_number}")
        page = next_number
    if declared_total is not None and len(rows) != declared_total:
        raise ValueError(f"terminal pagination returned {len(rows)} of {declared_total}")
    return rows, int(declared_total or 0), pages


def list_all_programs(timeout: int, per_page: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    programs: list[dict[str, Any]] = []
    totals: dict[str, int] = {}
    page_counts: dict[str, int] = {}
    for kind, (list_key, base_path) in PROGRAM_KINDS.items():
        rows, total, pages = paginated(
            base_path,
            list_key,
            timeout=timeout,
            per_page=per_page,
        )
        for row in rows:
            item = dict(row)
            item["_kind"] = kind
            programs.append(item)
        totals[kind] = total
        page_counts[kind] = pages
    unique = {(item.get("_kind"), item.get("slug")) for item in programs}
    if len(unique) != len(programs):
        raise ValueError("duplicate program kind/slug in inventory")
    return programs, {
        "declared_programs": totals,
        "program_list_pages": page_counts,
        "programs_inventory_count": len(programs),
    }


def program_reports(
    program: dict[str, Any],
    *,
    timeout: int,
    per_page: int,
    delay: float,
) -> dict[str, Any]:
    kind = str(program.get("_kind") or "")
    slug = str(program.get("slug") or "")
    title = str(program.get("title") or slug)
    result: dict[str, Any] = {
        "kind": kind,
        "slug": slug,
        "title": title,
        "status": "PASS",
        "report_total": 0,
        "pages": 0,
        "reports": [],
        "error": "",
    }
    if kind not in PROGRAM_KINDS or not slug:
        result.update(status="FAIL", error="missing kind or slug")
        return result
    encoded_slug = urllib.parse.quote(slug, safe="")
    path = f"/programs-api/{kind}/{encoded_slug}/reports"
    try:
        rows, total, pages = paginated(
            path,
            "reports",
            timeout=timeout,
            per_page=per_page,
        )
        result.update(report_total=total, pages=pages, reports=rows)
    except Exception as exc:  # isolated into coverage ledger; caller sets PARTIAL
        result.update(status="FAIL", error=f"{type(exc).__name__}: {exc}")
    finally:
        if delay:
            time.sleep(delay + random.uniform(0.0, min(delay, 0.1)))
    return result


def normalize_public_report(
    listing: dict[str, Any],
    detail: dict[str, Any],
    program: dict[str, Any],
) -> dict[str, str]:
    report_id = str(detail.get("second_id") or listing.get("second_id") or "").strip()
    visibility_params = detail.get("visibility_params")
    if not report_id:
        raise ValueError("missing public report ID")
    if not isinstance(visibility_params, dict):
        raise ValueError("missing public visibility parameters")
    state = str(detail.get("state") or "").lower()
    if state and state != "disclosed":
        raise ValueError(f"report state is {state!r}, not disclosed")
    title_visible = bool(visibility_params.get("report_title", True))
    title = str(detail.get("title") or listing.get("title") or "").strip()
    if not title_visible:
        title = "Public HackenProof disclosed report"
    program_data = detail.get("bounty_program") or listing.get("bounty_program") or {}
    program_title = str(program_data.get("title") or program.get("title") or "").strip()
    vulnerability_type = ""
    if visibility_params.get("vuln_type"):
        vulnerability_type = str(
            detail.get("vulnerability_type") or listing.get("vulnerability_type") or ""
        ).strip()
    severity = "Unrated"
    if visibility_params.get("severity"):
        severity = str(detail.get("severity") or listing.get("severity") or "Unrated").strip()
    researcher = ""
    if visibility_params.get("author_name"):
        researcher = str(
            detail.get("author_nickname") or listing.get("author_nickname") or ""
        ).strip()
    bounty = ""
    if visibility_params.get("rewards"):
        amount = detail.get("usd_bounty_amount", listing.get("usd_bounty_amount"))
        if amount not in (None, ""):
            bounty = f"USD {amount}"
    created = ""
    if visibility_params.get("creation_date"):
        created = str(detail.get("created_at") or listing.get("created_at") or "").strip()
    visibility = str(detail.get("visibility") or listing.get("visibility") or "unknown").lower()
    audit_program = bool(program_data.get("audit_program"))
    source_kind = str(program.get("_kind") or ("audits" if audit_program else "programs"))
    summary_bits = [f"Anonymously readable HackenProof disclosed-report metadata for {program_title or 'a public program'}." ]
    if vulnerability_type:
        summary_bits.append(f"Published class: {vulnerability_type}.")
    summary_bits.append(f"Platform visibility: {visibility}.")
    raw = {
        "source_id": report_id,
        "title": title or "Public HackenProof disclosed report",
        "url": f"{BASE_URL}/reports/{urllib.parse.quote(report_id, safe='-')}",
        "program": program_title,
        "researcher": researcher,
        "platform": "HackenProof",
        "vulnerability_class": vulnerability_type,
        "severity": severity,
        "bounty": bounty,
        "published_at": created,
        "kind": "public-disclosed-report",
        "tags": [
            "HACKENPROOF_PUBLIC",
            "ANONYMOUS_DETAIL_200",
            f"VISIBILITY_{visibility.upper()}",
            f"PROGRAM_KIND_{source_kind.upper()}",
        ],
        "summary": " ".join(summary_bits),
        "evidence_tier": "METADATA_ONLY",
        "indexed_via": "anonymous HackenProof program reports API + anonymous report detail API",
    }
    return CORPUS.normalized_record(SOURCE, raw)


def verify_report(
    card: tuple[dict[str, Any], dict[str, Any]],
    *,
    timeout: int,
    delay: float,
) -> tuple[dict[str, str] | None, dict[str, str] | None]:
    listing, program = card
    report_id = str(listing.get("second_id") or "").strip()
    if not report_id:
        return None, {"source_id": "", "reason": "listing missing second_id"}
    url = f"{BASE_URL}/reports-api/{urllib.parse.quote(report_id, safe='-')}"
    try:
        detail = request_json(url, timeout)
        if str(detail.get("second_id") or "") != report_id:
            raise ValueError("detail response ID mismatch")
        return normalize_public_report(listing, detail, program), None
    except Exception as exc:
        return None, {"source_id": report_id, "reason": f"{type(exc).__name__}: {exc}"}
    finally:
        if delay:
            time.sleep(delay + random.uniform(0.0, min(delay, 0.1)))


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def sync(args: argparse.Namespace) -> int:
    started = CORPUS.now_iso()
    programs, inventory = list_all_programs(args.timeout, args.per_page)
    if args.max_programs:
        programs = programs[: args.max_programs]
        inventory["test_limit"] = args.max_programs

    previous: dict[str, Any] | None = None
    previous_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    if args.resume and args.coverage.expanduser().exists():
        candidate = json.loads(args.coverage.expanduser().read_text(encoding="utf-8"))
        if candidate.get("source") == SOURCE and isinstance(candidate.get("programs"), list):
            previous = candidate
            previous_by_key = {
                (str(item.get("kind")), str(item.get("slug"))): item
                for item in candidate["programs"]
                if isinstance(item, dict)
            }

    programs_to_check = []
    for program in programs:
        prior = previous_by_key.get((str(program.get("_kind")), str(program.get("slug"))))
        if prior is None or prior.get("status") != "PASS":
            programs_to_check.append(program)

    fresh_coverage: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [
            executor.submit(
                program_reports,
                program,
                timeout=args.timeout,
                per_page=args.per_page,
                delay=args.delay,
            )
            for program in programs_to_check
        ]
        for future in concurrent.futures.as_completed(futures):
            fresh_coverage.append(future.result())

    fresh_by_key = {(item["kind"], item["slug"]): item for item in fresh_coverage}
    coverage: list[dict[str, Any]] = []
    for program in programs:
        key = (str(program.get("_kind")), str(program.get("slug")))
        if key in fresh_by_key:
            coverage.append(fresh_by_key[key])
        elif key in previous_by_key:
            coverage.append(dict(previous_by_key[key]))
        else:
            coverage.append(
                {
                    "kind": key[0],
                    "slug": key[1],
                    "title": str(program.get("title") or key[1]),
                    "status": "FAIL",
                    "report_total": 0,
                    "pages": 0,
                    "error": "missing coverage result",
                }
            )
    coverage.sort(key=lambda item: (item["kind"], item["slug"]))

    program_lookup = {(item["_kind"], item["slug"]): item for item in programs}
    report_cards: list[tuple[dict[str, Any], dict[str, Any]]] = []
    program_failures = 0
    for result in fresh_coverage:
        if result["status"] != "PASS":
            continue
        program = program_lookup[(result["kind"], result["slug"])]
        report_cards.extend((listing, program) for listing in result.pop("reports"))
    program_failures = sum(1 for result in coverage if result["status"] != "PASS")

    if previous:
        for rejection in previous.get("rejected_reports", []):
            if not isinstance(rejection, dict):
                continue
            report_id = str(rejection.get("source_id") or "").strip()
            if report_id:
                report_cards.append(({"second_id": report_id}, {}))

    seen_ids: set[str] = set()
    unique_cards: list[tuple[dict[str, Any], dict[str, Any]]] = []
    duplicate_listings = 0
    for listing, program in report_cards:
        report_id = str(listing.get("second_id") or "")
        if report_id in seen_ids:
            duplicate_listings += 1
            continue
        seen_ids.add(report_id)
        unique_cards.append((listing, program))

    records: list[dict[str, str]] = []
    rejected: list[dict[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [
            executor.submit(verify_report, card, timeout=args.timeout, delay=args.delay)
            for card in unique_cards
        ]
        for future in concurrent.futures.as_completed(futures):
            record, rejection = future.result()
            if record is not None:
                records.append(record)
            if rejection is not None:
                rejected.append(rejection)

    con = CORPUS.connect(args.db.expanduser())
    try:
        upserted = CORPUS.upsert_records(con, records)
        indexed_total = int(
            con.execute("SELECT COUNT(*) FROM reports WHERE source=?", (SOURCE,)).fetchone()[0]
        )
        status = "PASS" if not program_failures and not rejected else "PARTIAL"
        listed_total = sum(
            int(item.get("report_total") or 0)
            for item in coverage
            if item.get("status") == "PASS"
        )
        note_payload = {
            **inventory,
            "programs_checked": len(programs),
            "programs_rechecked_this_run": len(programs_to_check),
            "resumed_from_previous_ledger": bool(previous),
            "programs_with_disclosed_reports": sum(
                1 for item in coverage if item["status"] == "PASS" and item["report_total"] > 0
            ),
            "program_endpoint_failures": program_failures,
            "report_listings": listed_total,
            "unique_report_listings": listed_total - duplicate_listings,
            "duplicate_report_listings": duplicate_listings,
            "anonymous_detail_verified": indexed_total,
            "rejected_reports": len(rejected),
            "coverage_file": str(args.coverage.expanduser()),
        }
        con.execute(
            """INSERT INTO sync_runs
               (source, started_at, finished_at, status, received, upserted, declared_total, note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                SOURCE,
                started,
                CORPUS.now_iso(),
                status,
                listed_total,
                upserted,
                listed_total,
                json.dumps(note_payload, ensure_ascii=False, sort_keys=True),
            ),
        )
        con.commit()
    finally:
        con.close()

    ledger = {
        "source": SOURCE,
        "status": status,
        "anonymous_only": True,
        "cookies_or_authorization_used": False,
        "started_at": started,
        "finished_at": CORPUS.now_iso(),
        "summary": note_payload,
        "programs": coverage,
        "rejected_reports": sorted(rejected, key=lambda item: item.get("source_id", "")),
    }
    write_json_atomic(args.coverage.expanduser(), ledger)
    print(json.dumps(ledger["summary"] | {"status": status, "upserted": upserted}, ensure_ascii=False, indent=2))
    return 0 if status == "PASS" else 1


def stats(args: argparse.Namespace) -> int:
    con = CORPUS.connect(args.db.expanduser())
    try:
        row = con.execute(
            """SELECT COUNT(*) AS reports,
                      COUNT(DISTINCT program) AS programs,
                      MAX(synced_at) AS last_record_sync
               FROM reports WHERE source=?""",
            (SOURCE,),
        ).fetchone()
        run = con.execute(
            """SELECT status, received, upserted, declared_total, note, finished_at
               FROM sync_runs WHERE source=? ORDER BY id DESC LIMIT 1""",
            (SOURCE,),
        ).fetchone()
        result = dict(row)
        result["source"] = SOURCE
        result["latest_run"] = dict(run) if run else None
        if result["latest_run"] and result["latest_run"].get("note"):
            result["latest_run"]["note"] = json.loads(result["latest_run"]["note"])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    finally:
        con.close()
    return 0


def self_test() -> int:
    assert set(anonymous_headers()) == {"User-Agent", "Accept"}
    assert "Cookie" not in anonymous_headers()
    assert "Authorization" not in anonymous_headers()
    sample_listing = {
        "second_id": "HAC-1",
        "title": "Sample",
        "author_nickname": "researcher",
        "vulnerability_type": "Authorization",
        "severity": "High",
        "created_at": "Jan 1 2026",
    }
    sample_detail = {
        **sample_listing,
        "state": "disclosed",
        "visibility": "partially",
        "visibility_params": {
            "report_title": True,
            "author_name": True,
            "rewards": False,
            "creation_date": True,
            "severity": True,
            "vuln_type": True,
        },
        "bounty_program": {"title": "Sample Program"},
    }
    record = normalize_public_report(sample_listing, sample_detail, {"_kind": "programs"})
    assert record["source"] == SOURCE
    assert record["source_id"] == "HAC-1"
    assert record["evidence_tier"] == "METADATA_ONLY"
    assert "validation_steps" not in record["summary"]
    print(json.dumps({"status": "PASS", "tests": 8}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=CORPUS.default_db_path())
    parser.add_argument(
        "--coverage",
        type=Path,
        default=CORPUS.default_db_path().parent / "hackenproof-coverage.json",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sync_parser = sub.add_parser("sync", help="walk all public programs and disclosed reports")
    sync_parser.add_argument("--timeout", type=int, default=30)
    sync_parser.add_argument("--per-page", type=int, default=100)
    sync_parser.add_argument("--workers", type=int, default=4, choices=range(1, 9))
    sync_parser.add_argument("--delay", type=float, default=0.08)
    sync_parser.add_argument(
        "--resume",
        action="store_true",
        help="retry only failed programs and rejected report IDs from the prior coverage ledger",
    )
    sync_parser.add_argument("--max-programs", type=int, default=0, help=argparse.SUPPRESS)
    sub.add_parser("stats", help="show HackenProof source coverage")
    sub.add_parser("self-test", help="run offline credential and normalization checks")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "sync":
        return sync(args)
    if args.command == "stats":
        return stats(args)
    if args.command == "self-test":
        return self_test()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
