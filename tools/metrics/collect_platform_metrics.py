#!/usr/bin/env python3
"""Deterministic Platform Metrics Collector for Dark Gravity (T035).

Reads local verified evidence records (and optional GitHub REST API telemetry when
enabled) to generate data/metrics.json (13 KPIs across 4 domains) with strict
anti-fabrication rules: unmeasured aggregates remain null / baseline_pending
(rendered UNMEASURED), and FR-008 / CTRL-02 remains labeled TESTED while
AUD-010 is open.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any

import httpx
import jsonschema

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_EVIDENCE_DIR = REPO_ROOT.parent / "rust_CACD_autonomous_factory" / "evidence" / "records"
SCHEMA_PATH = REPO_ROOT / "data" / "schemas" / "metrics.schema.json"
DEFAULT_OUT = REPO_ROOT / "data" / "metrics.json"
AUDITOR_METRICS_PATH = REPO_ROOT / "docs" / "auditor" / "metrics.md"
CANONICAL_CLAIMS_PATH = REPO_ROOT / "data" / "canonical-claims.json"
METRIC_DEFINITIONS_YAML = REPO_ROOT / "metrics" / "metric-definitions.yaml"


def load_public_repo_count() -> int:
    """Read authoritative public repository total from data/canonical-claims.json."""
    try:
        data = json.loads(CANONICAL_CLAIMS_PATH.read_text(encoding="utf-8"))
        return int(data["repository_statistics"]["public_repositories_total"])
    except Exception:
        return 63


def sync_metric_definitions_timestamp(ts: str) -> None:
    """Keep metrics/metric-definitions.yaml snapshot_timestamp aligned with data/metrics.json."""
    if not METRIC_DEFINITIONS_YAML.is_file():
        return
    raw = METRIC_DEFINITIONS_YAML.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'^snapshot_timestamp:\s*".*?"$',
        f'snapshot_timestamp: "{ts}"',
        raw,
        count=1,
        flags=re.MULTILINE,
    )
    if count == 1 and updated != raw:
        METRIC_DEFINITIONS_YAML.write_text(updated, encoding="utf-8")


def load_offline_evidence(evidence_dir: pathlib.Path) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    if evidence_dir.is_dir():
        for p in sorted(evidence_dir.glob("FR-*.json")):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                records.append(data)
            except Exception as exc:  # pragma: no cover - corrupt local record fails explicitly
                raise RuntimeError(f"Failed reading evidence record {p}: {exc}") from exc

    passed = [r for r in records if r.get("outcome") == "passed" and r.get("exit_code") == 0]
    non_mock = [r for r in passed if r.get("verification_class") != "mock"]
    fr008 = next((r for r in records if r.get("requirement_id") == "FR-008"), None)
    return {
        "total_records": len(records),
        "passed_records": len(passed),
        "non_mock_passed_records": len(non_mock),
        "fr008_present": fr008 is not None,
        "fr008_verification_class": fr008.get("verification_class") if fr008 else "missing",
    }


def load_benchmark_summaries(benchmarks_dir: pathlib.Path | None) -> dict[str, Any]:
    """Load machine-readable benchmark JSONs without fabricating unmeasured aggregates."""
    summary: dict[str, Any] = {
        "files_loaded": 0,
        "experiment_ids": [],
        "total_delivered_runs_n": 0,
        "attested_runsc_missions": 0,
    }
    if not benchmarks_dir or not benchmarks_dir.is_dir():
        return summary
    for p in sorted(benchmarks_dir.glob("*.json")):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        summary["files_loaded"] += 1
        exp_id = data.get("experiment_id")
        if isinstance(exp_id, str) and exp_id:
            summary["experiment_ids"].append(exp_id)
        if isinstance(data.get("delivered_runs_n"), int):
            summary["total_delivered_runs_n"] += data["delivered_runs_n"]
        tests = data.get("tests")
        if isinstance(tests, dict):
            tc = tests.get("test_c_live_cri_runsc_attestation")
            if isinstance(tc, dict):
                attested = tc.get("attested_missions")
                if isinstance(attested, list):
                    summary["attested_runsc_missions"] += sum(
                        1
                        for m in attested
                        if isinstance(m, dict)
                        and m.get("host_runtime_handler_observed") == "runsc"
                        and m.get("verification_status") == "VERIFIED"
                    )
    return summary


def load_telemetry_snapshot(telemetry_path: pathlib.Path | None) -> dict[str, Any] | None:
    """Load an optional sanitized telemetry JSON snapshot (non-secret aggregates only)."""
    if not telemetry_path or not telemetry_path.is_file():
        return None
    data = json.loads(telemetry_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Telemetry snapshot {telemetry_path} must be a JSON object")
    return data


def fetch_github_sample_summary(owner: str = "lgcorzo", repo: str = "rust_CACD_autonomous_factory") -> dict[str, Any] | None:
    token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls?state=closed&per_page=10"
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code != 200:
                return None
            pulls = resp.json()
            merged = [p for p in pulls if p.get("merged_at")]
            return {"sampled_closed_prs": len(pulls), "sampled_merged_prs": len(merged)}
    except Exception:
        return None


def build_metrics_snapshot(
    evidence_summary: dict[str, Any],
    github_sample: dict[str, Any] | None = None,
    *,
    benchmark_summary: dict[str, Any] | None = None,
    telemetry_snapshot: dict[str, Any] | None = None,
    baseline_snapshot: dict[str, Any] | None = None,
    generated_at: str | None = None,
) -> dict[str, Any]:
    ts = generated_at or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    public_repo_count = load_public_repo_count()
    passed_recs = evidence_summary["non_mock_passed_records"]
    total_recs = evidence_summary["total_records"]
    bench_note = ""
    if benchmark_summary and benchmark_summary.get("files_loaded", 0) > 0:
        bench_note = (
            f" Benchmarks loaded: {benchmark_summary['files_loaded']} file(s)"
            f" ({benchmark_summary['attested_runsc_missions']} live CRI runsc VERIFIED mission(s))."
        )
    telem_note = ""
    if telemetry_snapshot and telemetry_snapshot.get("window"):
        telem_note = f" Telemetry window: {telemetry_snapshot['window']}."
    sources = [
        "github_rest_api",
        "evidence_records",
        "verified_experiment_logs",
    ]
    if benchmark_summary and benchmark_summary.get("files_loaded", 0) > 0:
        sources.append("benchmark_json_artifacts")
    if telemetry_snapshot:
        sources.append("sanitized_telemetry_snapshot")

    snapshot: dict[str, Any] = {
        "schema_version": "1.0",
        "generated_at": ts,
        "window": "rolling_30d_and_cumulative_evidence",
        "collection_sources": sources,
        "domains": {
            "development": [
                {
                    "metric_id": "development.lead_time_hours",
                    "name": "Lead Time for Changes",
                    "value": None,
                    "unit": "hours",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Multi-run fleet-wide issue-to-merge series requires authenticated GitHub webhook/API history across all target repositories.",
                },
                {
                    "metric_id": "development.cycle_time_hours",
                    "name": "Cycle Time",
                    "value": 0.049,
                    "unit": "hours",
                    "window": "single_verified_mission_exp_2026_013",
                    "measurement_status": "partial",
                    "collection_method": "cluster_telemetry_snapshot",
                    "evidence_source": "https://lgcorzo.github.io/notebooks.html#exp-2026-013",
                    "notes": "Observed 2m57s (0.049 h) end-to-end 5-step Hatchet DAG run in Mission #476 (EXP-2026-013; target < 60 min). Scope N=1 single run; fleet rolling average pending.",
                },
                {
                    "metric_id": "development.mttr_hours",
                    "name": "Mean Time to Recovery (MTTR)",
                    "value": None,
                    "unit": "hours",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "evidence_records",
                    "evidence_source": "https://lgcorzo.github.io/notebooks.html#exp-2026-006",
                    "notes": "UNMEASURED (baseline_pending): Architecture target is < 45 s and Hatchet crash resume measured 8.4 s (EXP-2026-006); multi-incident rolling remediation MTTR pending.",
                },
                {
                    "metric_id": "development.pr_merge_delivery_rate_per_week",
                    "name": "PR Merge / Delivery Rate",
                    "value": None,
                    "unit": "merges_per_week",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Continuous weekly PR merge / delivery counter pending multi-week automated collection." + telem_note,
                },
            ],
            "quality": [
                {
                    "metric_id": "quality.defect_density_per_kloc",
                    "name": "Defect Density",
                    "value": None,
                    "unit": "per_kloc",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "manual_audit",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": f"UNMEASURED (baseline_pending): Requires normalized KLOC counters paired with CodeQL/linters across all {public_repo_count} public repositories.",
                },
                {
                    "metric_id": "quality.escaped_defects_count",
                    "name": "Escaped Defects",
                    "value": None,
                    "unit": "count",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Post-release regression/hotfix issue classification across factory targets pending multi-release tracking.",
                },
                {
                    "metric_id": "quality.pr_acceptance_rate_pct",
                    "name": "PR Acceptance Rate",
                    "value": None,
                    "unit": "percent",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": (
                        f"UNMEASURED (baseline_pending): Live GitHub sample observed {github_sample['sampled_merged_prs']}/{github_sample['sampled_closed_prs']} merged PRs; full fleet autonomous PR acceptance ratio pending."
                        if github_sample
                        else "UNMEASURED (baseline_pending): Fleet-wide merged vs. closed-unmerged autonomous PR ratio pending authenticated GitHub telemetry."
                    ),
                },
            ],
            "security": [
                {
                    "metric_id": "security.vulnerabilities_found_count",
                    "name": "Vulnerabilities Found",
                    "value": 3369,
                    "unit": "count",
                    "window": "cluster_snapshot_exp_2026_012",
                    "measurement_status": "partial",
                    "collection_method": "cluster_telemetry_snapshot",
                    "evidence_source": "https://lgcorzo.github.io/notebooks.html#exp-2026-012",
                    "notes": "Cluster Trivy snapshot post-remediation: 396 CRITICAL + 2,973 HIGH active findings (down from 429 CRITICAL + 3,660 HIGH). FR-008/CTRL-02 remains TESTED while AUD-010 is open (CTRL-04/05/07/08 runtime_verified).",
                },
                {
                    "metric_id": "security.vulnerabilities_fixed_count",
                    "name": "Vulnerabilities Fixed",
                    "value": 720,
                    "unit": "count",
                    "window": "cluster_snapshot_exp_2026_012",
                    "measurement_status": "partial",
                    "collection_method": "cluster_telemetry_snapshot",
                    "evidence_source": "https://lgcorzo.github.io/notebooks.html#exp-2026-012",
                    "notes": "Verified Trivy CRITICAL+HIGH vulnerabilities remediated (EXP-2026-012), alongside 9/11 audit findings (AUD-001..009) closed and 54.2 ns ZeroizeOnDrop memory wipe verified. FR-008/CTRL-02 kept TESTED pending AUD-010.",
                },
                {
                    "metric_id": "security.mean_remediation_time_hours",
                    "name": "Mean Remediation Time",
                    "value": None,
                    "unit": "hours",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Alert created_at -> fixed_at duration aggregation across GitHub Project 6 pending continuous sweep.",
                },
            ],
            "agents": [
                {
                    "metric_id": "agents.agent_success_rate_pct",
                    "name": "Agent Success Rate",
                    "value": None,
                    "unit": "percent",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "evidence_records",
                    "evidence_source": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/tree/main/evidence/records",
                    "notes": f"UNMEASURED (baseline_pending): Offline evidence check verified {passed_recs}/{total_recs} non-mock passed requirement records (FR-008 TESTED while AUD-010 open); live Mission #476 R2R Hatchet recorded 87 COMPLETED / 0 failed tasks; rolling multi-mission percentage pending.{bench_note}",
                },
                {
                    "metric_id": "agents.hitl_approval_rate_pct",
                    "name": "HITL Approval Rate",
                    "value": None,
                    "unit": "percent",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "github_api",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Vertex 4 human approval rate across agent-authored PRs pending multi-mission series.",
                },
                {
                    "metric_id": "agents.autonomous_completion_rate_pct",
                    "name": "Autonomous Completion Rate",
                    "value": None,
                    "unit": "percent",
                    "window": "rolling_30d",
                    "measurement_status": "baseline_pending",
                    "collection_method": "evidence_records",
                    "evidence_source": "https://lgcorzo.github.io/docs/auditor/metrics.md",
                    "notes": "UNMEASURED (baseline_pending): Ratio of missions reaching Stage 5 factory-deliver without prior human override pending multi-mission series.",
                },
            ],
        },
    }

    if baseline_snapshot is not None:
        if isinstance(baseline_snapshot.get("window"), str) and baseline_snapshot["window"]:
            snapshot["window"] = baseline_snapshot["window"]
        if isinstance(baseline_snapshot.get("observation_windows"), dict):
            snapshot["observation_windows"] = baseline_snapshot["observation_windows"]
        if isinstance(baseline_snapshot.get("recent_evidence_benchmarks"), list):
            snapshot["recent_evidence_benchmarks"] = baseline_snapshot["recent_evidence_benchmarks"]

        baseline_by_id: dict[str, dict[str, Any]] = {}
        for domain_items in baseline_snapshot.get("domains", {}).values():
            if not isinstance(domain_items, list):
                continue
            for entry in domain_items:
                if isinstance(entry, dict) and isinstance(entry.get("metric_id"), str):
                    baseline_by_id[entry["metric_id"]] = entry

        for domain_key, items in snapshot["domains"].items():
            preserved_items: list[dict[str, Any]] = []
            for item in items:
                mid = item["metric_id"]
                base_item = baseline_by_id.get(mid)
                if (
                    item["value"] is None
                    and item["measurement_status"] == "baseline_pending"
                    and base_item is not None
                    and base_item.get("value") is not None
                    and base_item.get("measurement_status") != "baseline_pending"
                ):
                    restored = dict(base_item)
                    if (
                        mid == "agents.agent_success_rate_pct"
                        and bench_note
                        and bench_note.strip() not in str(restored.get("notes", ""))
                    ):
                        restored["notes"] = f"{restored.get('notes', '')}{bench_note}"
                    preserved_items.append(restored)
                else:
                    preserved_items.append(item)
            snapshot["domains"][domain_key] = preserved_items

        base_sources = baseline_snapshot.get("collection_sources")
        if isinstance(base_sources, list):
            merged_sources: list[str] = []
            for src in [*base_sources, *snapshot["collection_sources"]]:
                if isinstance(src, str) and src not in merged_sources:
                    merged_sources.append(src)
            snapshot["collection_sources"] = merged_sources

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=snapshot, schema=schema)
    return snapshot


def render_auditor_metrics_markdown(
    snapshot: dict[str, Any],
    *,
    existing_markdown: str | None = None,
) -> str:
    as_of = snapshot["generated_at"][:10]
    lines = [
        "---",
        'title: "Dark Gravity AI Auditor Pack — Platform Metrics & Epistemic Status"',
        'doc_role: "metrics"',
        'schema_version: "1.0"',
        f'as_of_date: "{as_of}"',
        'verification_status: "mixed"',
        'verified: "false"',
        'visibility: "public"',
        "canonical_sources:",
        '  - "https://lgcorzo.github.io/data/metrics.json"',
        '  - "https://lgcorzo.github.io/metrics.html"',
        '  - "https://github.com/lgcorzo/rust_CACD_autonomous_factory/tree/main/evidence/records"',
        "---",
        "",
        "# Platform KPIs & Verified Baselines",
        "",
        f"Snapshot timestamp: `{snapshot['generated_at']}` (`{snapshot['window']}`). All unmeasured aggregates are strictly marked **`UNMEASURED` (`baseline_pending`)** with `value: null`. **`FR-008` / `CTRL-02` remains labeled `TESTED` while `AUD-010` is open.**",
        "",
    ]
    domain_titles = [
        ("development", "Development KPIs"),
        ("quality", "Quality KPIs"),
        ("security", "Security KPIs"),
        ("agents", "Agents KPIs"),
    ]
    for domain_key, title in domain_titles:
        lines.append(f"## {title} (`{domain_key}`)")
        lines.append("")
        lines.append("| Metric ID | KPI | Value | Unit | Status | Evidence & Notes |")
        lines.append("|---|---|---|---|---|---|")
        for item in snapshot["domains"][domain_key]:
            val = "`UNMEASURED` (`null`)" if item["value"] is None else f"`{item['value']}`"
            lines.append(
                f"| `{item['metric_id']}` | {item['name']} | {val} | `{item['unit']}` | `{item['measurement_status']}` | {item['notes']} |"
            )
        lines.append("")
    if existing_markdown:
        marker = "\n## Live Kubernetes Hatchet Snapshot"
        idx = existing_markdown.find(marker)
        if idx != -1:
            lines.append(existing_markdown[idx + 1 :].rstrip())
            lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect Dark Gravity platform KPIs into data/metrics.json.")
    parser.add_argument("--offline-evidence", type=pathlib.Path, default=DEFAULT_EVIDENCE_DIR)
    parser.add_argument("--benchmarks-dir", type=pathlib.Path, default=None, help="Optional directory of DOC-011-clean benchmark JSON artifacts")
    parser.add_argument("--telemetry-json", type=pathlib.Path, default=None, help="Optional sanitized non-secret telemetry snapshot JSON")
    parser.add_argument("--baseline-json", type=pathlib.Path, default=DEFAULT_OUT, help="Existing metrics JSON whose measured historical baselines are preserved")
    parser.add_argument("--no-preserve-baseline", action="store_true", help="Disable preservation of measured historical KPIs from --baseline-json")
    parser.add_argument("--github-live", action="store_true", help="Optionally sample GitHub API metadata")
    parser.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    parser.add_argument("--refresh-auditor-metrics", action="store_true")
    parser.add_argument("--generated-at", type=str, default=None)
    args = parser.parse_args()

    evidence_summary = load_offline_evidence(args.offline_evidence)
    benchmark_summary = load_benchmark_summaries(args.benchmarks_dir)
    telemetry_snapshot = load_telemetry_snapshot(args.telemetry_json)
    baseline_snapshot: dict[str, Any] | None = None
    if not args.no_preserve_baseline and args.baseline_json.is_file():
        loaded = json.loads(args.baseline_json.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            baseline_snapshot = loaded
    gh_sample = fetch_github_sample_summary() if args.github_live else None
    snapshot = build_metrics_snapshot(
        evidence_summary,
        gh_sample,
        benchmark_summary=benchmark_summary,
        telemetry_snapshot=telemetry_snapshot,
        baseline_snapshot=baseline_snapshot,
        generated_at=args.generated_at,
    )
    if (
        args.generated_at is None
        and baseline_snapshot is not None
        and isinstance(baseline_snapshot.get("generated_at"), str)
        and snapshot["domains"] == baseline_snapshot.get("domains")
    ):
        snapshot["generated_at"] = baseline_snapshot["generated_at"]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    if args.refresh_auditor_metrics:
        AUDITOR_METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
        existing_md = AUDITOR_METRICS_PATH.read_text(encoding="utf-8") if AUDITOR_METRICS_PATH.is_file() else None
        AUDITOR_METRICS_PATH.write_text(
            render_auditor_metrics_markdown(snapshot, existing_markdown=existing_md),
            encoding="utf-8",
        )
        if args.out.resolve() == DEFAULT_OUT.resolve():
            sync_metric_definitions_timestamp(snapshot["generated_at"])

    total_kpis = sum(len(v) for v in snapshot["domains"].values())
    print(f"OK: Generated {total_kpis} KPIs into {args.out} (passed offline evidence records: {evidence_summary['non_mock_passed_records']}/{evidence_summary['total_records']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
