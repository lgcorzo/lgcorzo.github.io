#!/usr/bin/env python3
"""Strict portal consistency checker (R1-R6) for lgcorzo.github.io.

Stdlib Python 3 + optional `gh` CLI for live SHA drift detection.
Supports `--strict`, `--dry-run`, `--portal <path>`, and `--report-out <path>`.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

EXP_RE = re.compile(r"\bEXP-2026-\d{3}\b")
PRIVATE_IP_RE = re.compile(r"\b(?:10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+)\b")
CODE_TAG_RE = re.compile(r"<code[^>]*>(.*?)</code>", re.S | re.I)


def strip_pre_code(text: str) -> str:
    text = re.sub(r"<pre[^>]*>.*?</pre>", "", text, flags=re.S | re.I)
    text = re.sub(r"https?://\S+", "", text)
    return text


def run_checks(portal: Path, skip_remote: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    claims_path = portal / "data" / "canonical-claims.json"
    const_path = portal / "data" / "constants.json"
    if not claims_path.is_file():
        return [f"Missing {claims_path}"], []
    claims = json.loads(claims_path.read_text(encoding="utf-8"))
    constants = json.loads(const_path.read_text(encoding="utf-8")) if const_path.is_file() else {}
    allowlist = constants.get("allowlist_stale_topic", [".git/", "docs/adr", "tests/", "SITE_CONSISTENCY_REPORT.md"])

    stats = claims.get("repository_statistics", {})
    expected_orig = stats.get("active_original_repositories", stats.get("original_repositories"))
    expected_pub = stats.get("public_repositories_total")
    expected_forks = stats.get("maintained_forks")

    # R1: Repository count claims across public files
    scan_files = sorted(
        set(
            list(portal.glob("*.html"))
            + [
                p
                for p in portal.glob("**/index.html")
                if not any(
                    part.startswith(".") or part in ("node_modules", "dark-gravity-mcp", "graphify-out")
                    for part in p.parts
                )
            ]
            + [
                p
                for name in ("README.md", "REPOSITORIES.md", "EXPERIMENTS.md", "DARK_GRAVITY_MANIFEST.md", "llms.txt", "llms-full.txt")
                if (p := portal / name).is_file()
            ]
        )
    )
    for f in scan_files:
        rel_str = str(f.relative_to(portal))
        raw = f.read_text(encoding="utf-8", errors="replace")
        cleaned = strip_pre_code(raw)
        for m in re.finditer(r"\b(\d+)\s+original(?:\s+source)?\s+repos", cleaned, re.I):
            val = int(m.group(1))
            if expected_orig is not None and val != expected_orig:
                line = raw[: raw.find(m.group(0))].count("\n") + 1
                errors.append(f"[R1] {rel_str}:{line}: found '{m.group(0)}' (canonical active_original={expected_orig})")
        for m in re.finditer(r"\b(\d+)\s+maintained\s+forks\b", cleaned, re.I):
            val = int(m.group(1))
            if expected_forks is not None and val != expected_forks:
                line = raw[: raw.find(m.group(0))].count("\n") + 1
                errors.append(f"[R1] {rel_str}:{line}: found '{m.group(0)}' (canonical maintained_forks={expected_forks})")
        for m in re.finditer(r"\b(\d+)\s+(?:total\s+)?public\s+repositor(?:y|ies)\b", cleaned, re.I):
            val = int(m.group(1))
            if expected_pub is not None and val != expected_pub:
                line = raw[: raw.find(m.group(0))].count("\n") + 1
                warnings.append(f"[R1] {rel_str}:{line}: found '{m.group(0)}' (canonical public_total={expected_pub})")

    # R2: Remote main SHA drift check
    src_repo = constants.get("source_repository", "lgcorzo/rust_CACD_autonomous_factory")
    recorded_sha = (claims.get("source_repository") or {}).get("commit_sha", "")
    if not skip_remote:
        proc = subprocess.run(
            ["gh", "api", f"repos/{src_repo}/commits/main", "--jq", ".sha"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        if proc.returncode == 0:
            live_sha = proc.stdout.strip()
            if recorded_sha and not live_sha.startswith(recorded_sha):
                warnings.append(f"[R2] SHA drift: canonical-claims.json has '{recorded_sha}', live {src_repo}@main is '{live_sha[:12]}'")
        else:
            warnings.append(f"[R2] Could not query live HEAD of {src_repo} (gh exit {proc.returncode})")

    # R4: Experiments count parity between EXPERIMENTS.md and notebooks.html
    exp_md = portal / "EXPERIMENTS.md"
    nb_html = portal / "notebooks.html"
    if exp_md.is_file() and nb_html.is_file():
        md_ids = set(EXP_RE.findall(exp_md.read_text(encoding="utf-8")))
        nb_ids = set(EXP_RE.findall(nb_html.read_text(encoding="utf-8")))
        missing_in_nb = sorted(md_ids - nb_ids)
        missing_in_md = sorted(nb_ids - md_ids)
        if missing_in_nb:
            errors.append(f"[R4] Experiments in EXPERIMENTS.md missing from notebooks.html: {', '.join(missing_in_nb)}")
        if missing_in_md:
            errors.append(f"[R4] Experiments in notebooks.html missing from EXPERIMENTS.md: {', '.join(missing_in_md)}")

    # R5: Canonical Kafka topic check
    for f in scan_files:
        rel = str(f.relative_to(portal))
        if any(rel.startswith(a) or rel == a for a in allowlist):
            continue
        raw = f.read_text(encoding="utf-8", errors="replace")
        for idx, line_txt in enumerate(raw.splitlines(), 1):
            if "mission-ingestion" in line_txt:
                errors.append(f"[R5] {rel}:{idx}: stale Kafka topic 'mission-ingestion' (canonical is '{constants.get('kafka_mission_topic', 'mission-input')}')")

    # R6: DOC-011 (no internal IPs/hostnames/local paths), /docs/auditor/index.html, escaped &#124; in <code>
    if not (portal / "docs" / "auditor" / "index.html").is_file():
        errors.append("[R6] Missing docs/auditor/index.html (https://lgcorzo.github.io/docs/auditor/ returns HTTP 404)")
    for f in scan_files:
        rel_str = str(f.relative_to(portal))
        raw = f.read_text(encoding="utf-8", errors="replace")
        if PRIVATE_IP_RE.search(raw):
            errors.append(f"[R6] {rel_str}: potential RFC1918 private IP detected (DOC-011)")
        if "/mnt/" in raw:
            errors.append(f"[R6] {rel_str}: local workstation path '/mnt/' detected (DOC-011)")
        if f.suffix == ".html":
            for m in CODE_TAG_RE.finditer(raw):
                if "&#124;" in m.group(1):
                    line = raw[: m.start()].count("\n") + 1
                    errors.append(f"[R6] {rel_str}:{line}: HTML-escaped pipe '&#124;' inside <code>...</code>")

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--portal", type=Path, default=Path("."))
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--report-out", type=Path, default=None)
    args = parser.parse_args(argv)

    errors, warnings = run_checks(args.portal.resolve(), skip_remote=args.offline)

    heading = "# Site Consistency Report (Dry-Run Baseline)" if args.dry_run else "# Site Consistency Report"
    lines = [
        heading,
        "",
        f"- **Errors**: {len(errors)}",
        f"- **Warnings**: {len(warnings)}",
        "",
        "## Errors",
        *(f"- {e}" for e in errors),
        "",
        "## Warnings",
        *(f"- {w}" for w in warnings),
        "",
    ]
    report = "\n".join(lines)
    if args.report_out:
        args.report_out.write_text(report, encoding="utf-8")
    else:
        print(report)

    if errors and args.strict and not args.dry_run:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
