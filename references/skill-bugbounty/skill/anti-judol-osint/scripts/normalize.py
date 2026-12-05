#!/usr/bin/env python3
"""Canonicalize a URL the way IMPHNEN records contest entries."""

from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from urllib.parse import urlsplit

MAX_LEN = 300
_SCHEME_RE = re.compile(r"^(https?://)", re.I)


def _host_is_ip(host: str) -> bool:
    value = host.strip("[]")
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def contest_record(raw: str) -> dict:
    """Return {ok, recorded, submit, reason}."""
    text = (raw or "").strip()
    if not text:
        return {"ok": False, "recorded": "", "submit": "", "reason": "empty"}

    if "://" not in text:
        text = "https://" + text

    parts = urlsplit(text)
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"}:
        return {"ok": False, "recorded": "", "submit": "", "reason": "scheme"}

    if parts.username or parts.password:
        return {"ok": False, "recorded": "", "submit": "", "reason": "userinfo"}

    if parts.port is not None:
        return {"ok": False, "recorded": "", "submit": "", "reason": "port"}

    host = parts.hostname or ""
    host = host.rstrip(".")
    if not host:
        return {"ok": False, "recorded": "", "submit": "", "reason": "host"}
    if host.lower() in {"localhost", "127.0.0.1", "::1"}:
        return {"ok": False, "recorded": "", "submit": "", "reason": "localhost"}
    if _host_is_ip(host):
        return {"ok": False, "recorded": "", "submit": "", "reason": "ip"}

    host = host.lower()
    if host.startswith("www."):
        host = host[4:]

    path = parts.path or ""
    if path == "/":
        path = ""
    elif path.endswith("/") and len(path) > 1:
        path = path[:-1]

    recorded = host + path
    if len(recorded) > MAX_LEN:
        return {"ok": False, "recorded": recorded, "submit": "", "reason": "length"}

    submit = f"{scheme}://{recorded}"
    return {"ok": True, "recorded": recorded, "submit": submit, "reason": ""}


def main() -> int:
    parser = argparse.ArgumentParser(description="IMPHNEN contest URL normalizer")
    parser.add_argument("url", nargs="*")
    parser.add_argument("-j", "--json", action="store_true")
    args = parser.parse_args()
    lines = args.url or [line.strip() for line in sys.stdin if line.strip()]
    rows = [contest_record(item) for item in lines]
    if args.json:
        json.dump(rows, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        for row in rows:
            flag = "OK" if row["ok"] else "NO"
            print(f"{flag}\t{row['recorded']}\t{row['submit']}\t{row['reason']}")
    return 0 if all(row["ok"] for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
