#!/usr/bin/env python3
"""Deterministic consistency checker for lgcorzo.github.io public claims (T040 / T032).

Compares data/canonical-claims.json against public portal pages, verifies statistics,
5-step Hatchet mission consistency, compliance wording, and evidence records.
Requires zero external network calls or privileged tokens.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
MANIFEST_PATH = REPO_ROOT / "data" / "evidence-manifest.json"
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")

REQUIRED_PAGES = [
    "index.html",
    "start-here.html",
    "start-here/index.html",
    "ai-agents/index.html",
    "architecture.html",
    "lifecycle.html",
    "notebooks.html",
    "fork-policy.html",
    "sovereignty.html",
    "evidence.html",
    "reference-architecture/index.html",
]


def main() -> int:
    errors: list[str] = []

    if not CANONICAL_PATH.is_file():
        print(f"ERROR: Missing canonical claims file: {CANONICAL_PATH}", file=sys.stderr)
        return 1

    canonical = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    stats = canonical.get("repository_statistics", {})
    public_total = stats.get("public_repositories_total")
    active_total = stats.get("active_public_repositories", public_total)
    archived_total = stats.get("archived_public_repositories", 0)
    original_count = stats.get("original_repositories")
    active_original_count = stats.get("active_original_repositories", original_count)
    fork_count = stats.get("maintained_forks")
    total_forks = stats.get("total_public_forks", fork_count)
    cat_counts = stats.get("fork_category_counts", {})

    if original_count + total_forks != public_total:
        errors.append(
            f"Canonical math mismatch: original ({original_count}) + total_public_forks ({total_forks}) != total ({public_total})"
        )
    if active_original_count + fork_count != active_total:
        errors.append(
            f"Canonical active math mismatch: active_original ({active_original_count}) + maintained_forks ({fork_count}) != active_total ({active_total})"
        )
    if active_total + archived_total != public_total:
        errors.append(
            f"Canonical archive math mismatch: active ({active_total}) + archived ({archived_total}) != total ({public_total})"
        )
    if sum(cat_counts.values()) != total_forks:
        errors.append(
            f"Canonical fork category sum ({sum(cat_counts.values())}) != total_public_forks ({total_forks})"
        )

    pages: dict[str, str] = {}
    for page_name in REQUIRED_PAGES:
        p = REPO_ROOT / page_name
        if not p.is_file():
            errors.append(f"Missing required HTML page: {page_name}")
        else:
            pages[page_name] = p.read_text(encoding="utf-8")

    optional_metrics = REPO_ROOT / "metrics.html"
    if optional_metrics.is_file():
        pages["metrics.html"] = optional_metrics.read_text(encoding="utf-8")

    # 5. Verify evidence-manifest.json immutability & Auditor Pack as_of_date sync
    if not MANIFEST_PATH.is_file():
        errors.append(f"Missing evidence manifest: {MANIFEST_PATH}")
    else:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for rec in manifest.get("records", []):
            rid = rec.get("id", "<unknown>")
            commit = rec.get("source_commit", "")
            if not SHA40_RE.match(commit):
                errors.append(f"Manifest {rid} source_commit '{commit}' is not a 40-char hex SHA")
            ev_url = rec.get("evidence_artifact", "")
            if "/blob/main/" in ev_url or "/tree/main/" in ev_url:
                errors.append(f"Manifest {rid} uses mutable main link: {ev_url}")
            if "mission-ingestion" in rec.get("claim", ""):
                errors.append(f"Manifest {rid} claim uses stale 'mission-ingestion' instead of 'mission-input'")
            last_checked = rec.get("last_checked", "")
            if last_checked.endswith("T00:00:00Z"):
                errors.append(f"Manifest {rid} uses hardcoded midnight timestamp: {last_checked}")
        if manifest.get("generated_at", "").endswith("T00:00:00Z"):
            errors.append(f"Manifest generated_at uses hardcoded midnight timestamp: {manifest.get('generated_at')}")

    for page_name, content in pages.items():
        for stale in ("status-verified", "status-deployed", "Production Kubernetes cluster", "281223f1", "7ce46c2d"):
            if stale in content:
                errors.append(f"{page_name} contains stale vocabulary/reference '{stale}'")

    as_of_date = canonical.get("as_of_date", "")
    for name in ("executive-summary", "architecture", "research", "metrics", "ecosystem"):
        doc_path = REPO_ROOT / "docs" / "auditor" / f"{name}.md"
        if not doc_path.is_file():
            errors.append(f"Missing Auditor Pack file: {doc_path}")
        elif f'as_of_date: "{as_of_date}"' not in doc_path.read_text(encoding="utf-8"):
            errors.append(f"{doc_path.relative_to(REPO_ROOT)} missing as_of_date: \"{as_of_date}\"")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    # 1. Verify repository statistics consistency across portal & fork pages
    for portal_page in ("index.html", "start-here/index.html", "ai-agents/index.html"):
        if f"{public_total} public repositories" not in pages[portal_page]:
            errors.append(f"{portal_page} missing canonical '{public_total} public repositories' count")
        if f"{fork_count} independently maintained" not in pages[portal_page]:
            errors.append(f"{portal_page} missing canonical '{fork_count} independently maintained' forks/mirrors count")

    if f"Out of {public_total} public repositories across the lab" not in pages["fork-policy.html"]:
        errors.append(
            f"fork-policy.html missing canonical '{public_total} public repositories' statement"
        )
    if f"{public_total} public" not in pages["notebooks.html"]:
        errors.append(
            f"notebooks.html mentions 69 repositories without reconciling against the {public_total} public repositories canonical statistic"
        )

    # 2. Verify Hatchet 5-step lifecycle consistency across pages
    for mission_page in ("index.html", "start-here/index.html", "ai-agents/index.html"):
        if "5-phase durable mission pipeline" not in pages[mission_page]:
            errors.append(f"{mission_page} missing canonical '5-phase durable mission pipeline'")
    if "five Hatchet steps" not in pages["architecture.html"]:
        errors.append("architecture.html missing canonical 'five Hatchet steps'")
    if "same five\n          steps" not in pages["lifecycle.html"] and "five steps" not in pages["lifecycle.html"]:
        errors.append("lifecycle.html missing canonical five-step workflow reference")
    if "6-phase DAG" in pages["notebooks.html"] and "5 Hatchet" not in pages["notebooks.html"]:
        errors.append(
            "notebooks.html contains unqualified '6-phase DAG' without clarifying Kafka ingestion + 5 Hatchet phases"
        )

    # 3. Verify compliance / certification qualification consistency
    for compliance_page in ("index.html", "start-here/index.html", "ai-agents/index.html"):
        if "No third-party certification (EU AI Act, SOC 2 or other) is claimed." not in pages[compliance_page]:
            errors.append(f"{compliance_page} missing mandatory compliance qualification statement")
    for name, content in pages.items():
        if "SOC 2 Type II compliance in" in content:
            errors.append(
                f"{name} contains unqualified 'SOC 2 Type II compliance in' claim contradicting index.html"
            )

    # 4. Verify every canonical fact has non-empty evidence_source and valid status
    valid_statuses = {
        "designed",
        "implemented",
        "ci_tested",
        "live_observed",
        "independently_verified",
        "tested",
        "deployed",
        "runtime_verified",
        "verified",
        "experimental",
        "unverified",
    }

    factory_repo_root = (REPO_ROOT.parent / "rust_CACD_autonomous_factory").resolve()
    has_factory_repo = (factory_repo_root / "evidence").is_dir()

    for fact in canonical.get("canonical_facts", []):
        fid = fact.get("fact_id", "<unknown>")
        status = fact.get("verification_status")
        if status not in valid_statuses:
            errors.append(f"Fact {fid} has invalid verification_status '{status}'")
        evidence_src = fact.get("evidence_source", "")
        if not evidence_src.startswith("https://"):
            errors.append(f"Fact {fid} is missing a valid https:// evidence_source link")
        elif "/blob/main/" in evidence_src or "/tree/main/" in evidence_src:
            errors.append(f"Fact {fid} uses mutable main branch link in evidence_source: {evidence_src}")

        if status in ("verified", "runtime_verified", "live_observed") and has_factory_repo:
            if "live-gvisor-isolation.json" in evidence_src:
                rel_ev_file = "evidence/security/live-gvisor-isolation.json"
                ev_path = factory_repo_root / rel_ev_file
                if not ev_path.is_file():
                    errors.append(f"Fact {fid} references missing live evidence file: {rel_ev_file}")
                else:
                    try:
                        ev_data = json.loads(ev_path.read_text(encoding="utf-8"))
                        checks = ev_data.get("checks", [])
                        gvisor_checks = [
                            c for c in checks
                            if "gvisor" in c.get("check_id", "").lower()
                            or "runtime_verified" in c.get("classification", "").lower()
                        ]
                        if not gvisor_checks:
                            errors.append(f"Fact {fid} live-gvisor-isolation.json lacks verified gVisor runtime checks")
                    except Exception as e:
                        errors.append(f"Fact {fid} corrupt live evidence JSON {rel_ev_file}: {e}")
            elif "records/" in evidence_src or evidence_src.endswith(".json"):
                filename = evidence_src.split("/")[-1]
                rec_path = factory_repo_root / "evidence" / "records" / filename
                if rec_path.is_file():
                    try:
                        rec_data = json.loads(rec_path.read_text(encoding="utf-8"))
                        if rec_data.get("outcome") != "passed":
                            errors.append(f"Fact {fid} evidence record {filename} outcome is '{rec_data.get('outcome')}', expected 'passed'")
                        if rec_data.get("exit_code") != 0:
                            errors.append(f"Fact {fid} evidence record {filename} exit_code is {rec_data.get('exit_code')}, expected 0")
                        if rec_data.get("verification_class") == "mock":
                            errors.append(f"Fact {fid} backed by mock evidence class, forbidden for verified status")
                    except Exception as e:
                        errors.append(f"Fact {fid} corrupt evidence record {filename}: {e}")

    # 5. Verify evidence-manifest.json immutability & Auditor Pack as_of_date sync
    if not MANIFEST_PATH.is_file():
        errors.append(f"Missing evidence manifest: {MANIFEST_PATH}")
    else:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        for rec in manifest.get("records", []):
            rid = rec.get("id", "<unknown>")
            commit = rec.get("source_commit", "")
            if not SHA40_RE.match(commit):
                errors.append(f"Manifest {rid} source_commit '{commit}' is not a 40-char hex SHA")
            ev_url = rec.get("evidence_artifact", "")
            if "/blob/main/" in ev_url or "/tree/main/" in ev_url:
                errors.append(f"Manifest {rid} uses mutable main link: {ev_url}")
            if "mission-ingestion" in rec.get("claim", ""):
                errors.append(f"Manifest {rid} claim uses stale 'mission-ingestion' instead of 'mission-input'")
            last_checked = rec.get("last_checked", "")
            if last_checked.endswith("T00:00:00Z"):
                errors.append(f"Manifest {rid} uses hardcoded midnight timestamp: {last_checked}")
        if manifest.get("generated_at", "").endswith("T00:00:00Z"):
            errors.append(f"Manifest generated_at uses hardcoded midnight timestamp: {manifest.get('generated_at')}")

    for page_name, content in pages.items():
        for stale in ("status-verified", "status-deployed", "Production Kubernetes cluster", "281223f1", "7ce46c2d"):
            if stale in content:
                errors.append(f"{page_name} contains stale vocabulary/reference '{stale}'")

    as_of_date = canonical.get("as_of_date", "")
    for name in ("executive-summary", "architecture", "research", "metrics", "ecosystem"):
        doc_path = REPO_ROOT / "docs" / "auditor" / f"{name}.md"
        if not doc_path.is_file():
            errors.append(f"Missing Auditor Pack file: {doc_path}")
        elif f'as_of_date: "{as_of_date}"' not in doc_path.read_text(encoding="utf-8"):
            errors.append(f"{doc_path.relative_to(REPO_ROOT)} missing as_of_date: \"{as_of_date}\"")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(
        f"OK: Verified {len(canonical.get('canonical_facts', []))} canonical facts and repository statistics across {len(pages)} pages."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
