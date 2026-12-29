from __future__ import annotations

import json
import pathlib
import sys

import jsonschema

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import verify_ecosystem_knowledge as vek  # noqa: E402

METRICS_PATH = REPO_ROOT / "data" / "metrics.json"
METRICS_SCHEMA = REPO_ROOT / "data" / "schemas" / "metrics.schema.json"
AUDITOR_METRICS_MD = REPO_ROOT / "docs" / "auditor" / "metrics.md"

REQUIRED_KPIS = {
    "development": {
        "development.lead_time_hours",
        "development.cycle_time_hours",
        "development.mttr_hours",
        "development.pr_merge_delivery_rate_per_week",
    },
    "quality": {
        "quality.defect_density_per_kloc",
        "quality.escaped_defects_count",
        "quality.pr_acceptance_rate_pct",
    },
    "security": {
        "security.vulnerabilities_found_count",
        "security.vulnerabilities_fixed_count",
        "security.mean_remediation_time_hours",
    },
    "agents": {
        "agents.agent_success_rate_pct",
        "agents.hitl_approval_rate_pct",
        "agents.autonomous_completion_rate_pct",
    },
}


def test_metrics_schema_and_all_13_kpis_present() -> None:
    raw = METRICS_PATH.read_text(encoding="utf-8")
    assert not vek.detect_doc011_leaks(raw, "data/metrics.json")

    snapshot = json.loads(raw)
    schema = json.loads(METRICS_SCHEMA.read_text(encoding="utf-8"))
    jsonschema.validate(instance=snapshot, schema=schema)

    for domain, expected_ids in REQUIRED_KPIS.items():
        actual_ids = {item["metric_id"] for item in snapshot["domains"][domain]}
        assert actual_ids == expected_ids


def test_metrics_anti_fabrication_and_epistemic_rules() -> None:
    snapshot = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    all_items = [item for items in snapshot["domains"].values() for item in items]

    for item in all_items:
        if item["measurement_status"] == "baseline_pending":
            assert item["value"] is None, f"{item['metric_id']}: baseline_pending must set value=null"
            assert "UNMEASURED" in item["notes"]
        else:
            assert item["value"] is not None
        assert item["measurement_status"] in {"verified", "partial", "baseline_pending"}

    sec_text = json.dumps(snapshot["domains"]["security"])
    assert "TESTED" in sec_text and "AUD-010" in sec_text


def test_auditor_metrics_markdown_synced_with_json() -> None:
    snapshot = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    md = AUDITOR_METRICS_MD.read_text(encoding="utf-8")
    assert not vek.detect_doc011_leaks(md, "docs/auditor/metrics.md")
    for expected_ids in REQUIRED_KPIS.values():
        for mid in expected_ids:
            assert mid in md, f"docs/auditor/metrics.md missing KPI {mid}"
    assert snapshot["generated_at"][:10] in md


def test_collector_benchmarks_and_telemetry_flags_preserve_null_baselines(tmp_path: pathlib.Path) -> None:
    import importlib.util

    collector_path = REPO_ROOT / "tools" / "metrics" / "collect_platform_metrics.py"
    spec = importlib.util.spec_from_file_location("collect_platform_metrics", collector_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    bench_dir = tmp_path / "benchmarks"
    bench_dir.mkdir()
    (bench_dir / "sample.json").write_text(
        json.dumps(
            {
                "experiment_id": "EXP-2026-018",
                "delivered_runs_n": 3,
                "tests": {
                    "test_c_live_cri_runsc_attestation": {
                        "attested_missions": [
                            {"host_runtime_handler_observed": "runsc", "verification_status": "VERIFIED"}
                        ]
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    telem_file = tmp_path / "telemetry.json"
    telem_file.write_text(json.dumps({"window": "2026-12-27_burst"}), encoding="utf-8")

    bench = mod.load_benchmark_summaries(bench_dir)
    telem = mod.load_telemetry_snapshot(telem_file)
    snap = mod.build_metrics_snapshot(
        {"total_records": 1, "passed_records": 1, "non_mock_passed_records": 1, "fr008_present": True, "fr008_verification_class": "live_runtime"},
        benchmark_summary=bench,
        telemetry_snapshot=telem,
        generated_at="2026-12-27T11:10:00Z",
    )
    assert "benchmark_json_artifacts" in snap["collection_sources"]
    assert "sanitized_telemetry_snapshot" in snap["collection_sources"]
    dev_ids = {item["metric_id"] for item in snap["domains"]["development"]}
    assert dev_ids == REQUIRED_KPIS["development"]
    for items in snap["domains"].values():
        for item in items:
            if item["measurement_status"] == "baseline_pending":
                assert item["value"] is None
                assert "UNMEASURED" in item["notes"]
    agent_notes = json.dumps(snap["domains"]["agents"])
    assert "1 live CRI runsc VERIFIED mission(s)" in agent_notes


def test_collector_preserves_measured_historical_baselines() -> None:
    import importlib.util

    collector_path = REPO_ROOT / "tools" / "metrics" / "collect_platform_metrics.py"
    spec = importlib.util.spec_from_file_location("collect_platform_metrics", collector_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    existing = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    snap = mod.build_metrics_snapshot(
        {"total_records": 1, "passed_records": 1, "non_mock_passed_records": 1, "fr008_present": True, "fr008_verification_class": "live_runtime"},
        baseline_snapshot=existing,
        generated_at=existing["generated_at"],
    )
    by_id = {item["metric_id"]: item["value"] for items in snap["domains"].values() for item in items}
    assert by_id["development.lead_time_hours"] == 0.3
    assert by_id["development.pr_merge_delivery_rate_per_week"] == 117.8
    assert by_id["quality.pr_acceptance_rate_pct"] == 96.4
    assert by_id["security.mean_remediation_time_hours"] == 337.9
    assert by_id["agents.agent_success_rate_pct"] == 36.8
    assert by_id["agents.hitl_approval_rate_pct"] == 96.8
    assert by_id["agents.autonomous_completion_rate_pct"] == 37.4
    assert "observation_windows" in snap
    assert "recent_evidence_benchmarks" in snap
    rendered = json.dumps(snap)
    assert "66 public repositories" not in rendered
    assert "63 public repositories" in rendered
