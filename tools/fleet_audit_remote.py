#!/usr/bin/env python3
"""Central weekly remote documentation & governance audit for lgcorzo public repos.

Stdlib Python 3 + optional GITHUB_TOKEN env var. Exposes pure offline-testable
functions `evaluate_repo_metadata` and `evaluate_doc_text`.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any
import urllib.error
import urllib.request

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
ALLOWED_ACTIVE_WIKIS = {
    "rust_CACD_autonomous_factory",
    "mlops-python-package",
    "llmops-python-package",
    "fastapi-autogen-team",
}

CATALOG_38_RE = re.compile(
    r"^#{2,3}\s+(?:🏛️\s*)?(?:\d+\.\s*)?(?:38-Repo\s+Sovereign\s+Ecosystem|Sovereign\s+(?:MinIO\s+)?Ecosystem[^\n]*38\s+Repositories)",
    re.MULTILINE | re.IGNORECASE,
)
V7_RE = re.compile(r"\bV7\.[23]\b")
STALE_MANIFEST_66_RE = re.compile(r"(?:\b66\s+public\s+repositories\b|`66`\s+public\s+repositories|`64`\s+public\s+repos\b)")


def evaluate_repo_metadata(repos: list[dict[str, Any]], canonical: dict[str, Any]) -> list[str]:
    findings: list[str] = []
    public_repos = [r for r in repos if not r.get("private", False)]
    active = [r for r in public_repos if not r.get("archived", False)]
    archived = [r for r in public_repos if r.get("archived", False)]
    forks = [r for r in public_repos if r.get("fork", False)]
    non_forks = [r for r in public_repos if not r.get("fork", False)]

    stats = canonical["repository_statistics"]
    checks = [
        ("public_repositories_total", len(public_repos), stats["public_repositories_total"]),
        ("active_public_repositories", len(active), stats["active_public_repositories"]),
        ("archived_public_repositories", len(archived), stats["archived_public_repositories"]),
        ("total_public_forks", len(forks), stats["total_public_forks"]),
        ("original_repositories", len(non_forks), stats["original_repositories"]),
    ]
    for key, actual, expected in checks:
        if actual != expected:
            findings.append(f"[COUNT] {key}: live={actual} != canonical={expected}")

    kes = next((r for r in public_repos if r.get("name") == "kes"), None)
    if kes is not None and not kes.get("archived", False):
        findings.append("[POLICY] lgcorzo/kes must remain archived (FROZEN_READONLY)")

    unexpected_wikis = sorted(
        r["name"] for r in active if r.get("has_wiki") and r["name"] not in ALLOWED_ACTIVE_WIKIS
    )
    if unexpected_wikis:
        findings.append(f"[WIKI] Unexpected active has_wiki=true repos: {', '.join(unexpected_wikis)}")

    return findings


def evaluate_doc_text(repo_name: str, filename: str, text: str) -> list[str]:
    findings: list[str] = []
    if filename == "README.md":
        if CATALOG_38_RE.search(text):
            findings.append(f"[README] {repo_name}: duplicated '38 Repositories' catalog table detected")
        if V7_RE.search(text):
            findings.append(f"[README] {repo_name}: obsolete V7.2/V7.3 branding detected")
    elif filename == "DARK_GRAVITY_MANIFEST.md":
        if "mission-ingestion" in text:
            findings.append(f"[MANIFEST] {repo_name}: stale Kafka topic 'mission-ingestion' detected")
        if STALE_MANIFEST_66_RE.search(text):
            findings.append(f"[MANIFEST] {repo_name}: stale 66/64 public repo count detected")
    return findings


def _fetch_json(url: str, token: str | None) -> tuple[Any, dict[str, str]]:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "dark-gravity-fleet-audit"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8")), dict(resp.headers.items())


def fetch_public_repos(owner: str, token: str | None) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    url: str | None = f"https://api.github.com/users/{owner}/repos?type=public&per_page=100"
    while url:
        page, headers = _fetch_json(url, token)
        repos.extend(page)
        link = headers.get("Link") or headers.get("link") or ""
        m = re.search(r'<([^>]+)>;\s*rel="next"', link)
        url = m.group(1) if m else None
    return repos


def _fetch_raw_doc(owner: str, repo: str, branch: str, filename: str, token: str | None) -> str | None:
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{filename}"
    headers = {"User-Agent": "dark-gravity-fleet-audit"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status == 200:
                return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError):
        return None
    return None


def scan_remote_docs(owner: str, repos: list[dict[str, Any]], token: str | None) -> list[str]:
    active = [r for r in repos if not r.get("archived", False) and not r.get("private", False)]
    tasks = [
        (r["name"], r.get("default_branch", "main"), fname)
        for r in active
        for fname in ("README.md", "DARK_GRAVITY_MANIFEST.md")
    ]

    def worker(item: tuple[str, str, str]) -> list[str]:
        rname, br, fname = item
        text = _fetch_raw_doc(owner, rname, br, fname, token)
        if text is None:
            return []
        return evaluate_doc_text(rname, fname, text)

    findings: list[str] = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        for res in ex.map(worker, tasks):
            findings.extend(res)
    return sorted(findings)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Central remote fleet documentation audit.")
    parser.add_argument("--owner", default="lgcorzo")
    parser.add_argument("--scan-docs", action="store_true")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--report-out", type=pathlib.Path, default=None)
    args = parser.parse_args(argv)

    canonical = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or None
    repos = fetch_public_repos(args.owner, token)
    meta_findings = evaluate_repo_metadata(repos, canonical)
    doc_findings = scan_remote_docs(args.owner, repos, token) if args.scan_docs else []
    all_findings = meta_findings + doc_findings

    report = {
        "schema_version": "1.0",
        "generated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "owner": args.owner,
        "public_repos_scanned": len([r for r in repos if not r.get("private", False)]),
        "scan_docs": bool(args.scan_docs),
        "finding_count": len(all_findings),
        "metadata_findings": meta_findings,
        "doc_findings": doc_findings,
        "status": "FAIL" if all_findings else "PASS",
    }
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"fleet_audit_remote: status={report['status']} repos={report['public_repos_scanned']} findings={len(all_findings)}")
    for f in all_findings:
        print(f"  - {f}")

    if all_findings and args.strict:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
