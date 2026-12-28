#!/usr/bin/env python3
"""Verify evidence-manifest.json SHA-256 digests, source commits, and assurance levels."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "data" / "evidence-manifest.json"
DEFAULT_REPO = "lgcorzo/rust_CACD_autonomous_factory"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_commit_exists(repo: str, sha: str) -> bool:
    proc = subprocess.run(
        ["gh", "api", f"repos/{repo}/commits/{sha}", "--jq", ".sha"],
        capture_output=True, text=True, timeout=15, check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip().startswith(sha[:7])


def main(argv: list[str] | None = None) -> int:
    check_remote = "--offline" not in (argv or sys.argv[1:])
    if not MANIFEST_PATH.is_file():
        print(f"ERROR: Missing {MANIFEST_PATH}", file=sys.stderr)
        return 1

    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    warnings: list[str] = []

    for rec in data.get("records", []):
        rid = rec.get("id", "<unknown>")
        level = str(rec.get("level", "")).lower()
        ev_class = str(rec.get("evidence_class", "")).lower()
        if ev_class == "mock" and level in ("live_observed", "independently_verified"):
            errors.append(f"{rid}: evidence_class 'mock' cannot support assurance level '{level}'")

        local_art = rec.get("local_artifact")
        expected_local = rec.get("local_sha256")
        if local_art and expected_local:
            p = REPO_ROOT / local_art
            if not p.is_file():
                errors.append(f"{rid}: missing local_artifact '{local_art}'")
            else:
                actual = sha256_file(p)
                if actual != expected_local:
                    errors.append(f"{rid}: local_sha256 mismatch for {local_art} (expected={expected_local[:12]} actual={actual[:12]})")

        if check_remote:
            sha = rec.get("source_commit", "")
            repo = rec.get("source_repository", DEFAULT_REPO)
            if sha and not check_commit_exists(repo, sha):
                warnings.append(f"{rid}: source_commit {sha[:12]} not verified in {repo} (API/network)")

    for w in warnings:
        print(f"WARN: {w}", file=sys.stderr)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)

    print(f"verify_evidence_shas: {len(data.get('records', []))} records checked, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
