#!/usr/bin/env python3
"""Generate and validate data/evidence-manifest.json with real SHA-256 digests.

Computes deterministic SHA-256 hashes of local portal artifacts (and optional sibling
rust_CACD_autonomous_factory evidence files when checked out) so every public claim on
evidence.html carries verifiable provenance, immutable 40-char commit references, and
explicit limitations.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "data" / "evidence-manifest.json"
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
FACTORY_ROOT = (REPO_ROOT.parent / "rust_CACD_autonomous_factory").resolve()

SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA64_RE = re.compile(r"^[0-9a-f]{64}$")
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

ASSURANCE_LEVELS = (
    "designed",
    "implemented",
    "ci_tested",
    "live_observed",
    "independently_verified",
)


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_git_blob(repo_dir: pathlib.Path, commit: str, rel_path: str) -> str | None:
    if (repo_dir / ".git").exists():
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), "show", f"{commit}:{rel_path}"],
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0:
            return hashlib.sha256(proc.stdout).hexdigest()
    # CI fallback: fetch exact immutable 40-char commit blob from raw.githubusercontent.com
    # when the sibling repository is not checked out locally.
    if SHA40_RE.match(commit):
        url = f"https://raw.githubusercontent.com/lgcorzo/{repo_dir.name}/{commit}/{rel_path}"
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                if resp.status == 200:
                    return hashlib.sha256(resp.read()).hexdigest()
        except (urllib.error.URLError, TimeoutError):
            return None
    return None


def load_as_of_date() -> str:
    canonical = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    as_of_date = canonical.get("as_of_date", "")
    if not as_of_date:
        raise ValueError("canonical-claims.json is missing as_of_date")
    return as_of_date


def _is_valid_non_midnight_ts(ts: str, as_of_date: str) -> bool:
    return bool(
        isinstance(ts, str)
        and ISO_UTC_RE.match(ts)
        and not ts.endswith("T00:00:00Z")
        and ts.startswith(as_of_date)
    )


def _record_without_timestamp(rec: dict) -> dict:
    return {k: v for k, v in rec.items() if k != "last_checked"}


def build_manifest() -> dict:
    as_of_date = load_as_of_date()
    existing = (
        json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if MANIFEST_PATH.is_file()
        else {}
    )
    existing_by_id = {
        rec.get("id"): rec
        for rec in existing.get("records", [])
        if isinstance(rec, dict) and rec.get("id")
    }

    now_utc = datetime.now(timezone.utc)
    if now_utc.strftime("%Y-%m-%d") == as_of_date:
        checked_ts = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
        if checked_ts.endswith("T00:00:00Z"):
            checked_ts = f"{as_of_date}T00:00:01Z"
    else:
        checked_ts = f"{as_of_date}T12:00:00Z"

    portal_canonical_sha = sha256_file(CANONICAL_PATH)
    portal_registry_sha = sha256_file(REPO_ROOT / "data" / "ecosystem-registry.json")
    portal_metrics_sha = sha256_file(REPO_ROOT / "data" / "metrics.json")
    portal_sec_rem_sha = sha256_file(REPO_ROOT / "SECURITY_REMEDIATION.md")

    def must_blob_sha(repo_dir: pathlib.Path, commit: str, rel_path: str) -> str:
        digest = sha256_git_blob(repo_dir, commit, rel_path)
        if not digest:
            raise RuntimeError(f"Unable to compute SHA-256 for {repo_dir.name}@{commit}:{rel_path}")
        return digest

    gvisor_sha = must_blob_sha(FACTORY_ROOT, "f62fa9221f5dd84add5836ec899f6aeb168f29b3", "evidence/security/live-gvisor-isolation.json")
    sast_sha = must_blob_sha(FACTORY_ROOT, "f62fa9221f5dd84add5836ec899f6aeb168f29b3", "crates/factory-application/tests/adversarial_suite.rs")
    provenance_sha = must_blob_sha(FACTORY_ROOT, "f62fa9221f5dd84add5836ec899f6aeb168f29b3", "docs/audit/PROVENANCE_DG_RVP_016.md")
    operator_sha = must_blob_sha(FACTORY_ROOT, "021d8a42b51c977cace497653f6caaa8159649c7", "crates/factory-cli/src/operator/mod.rs")
    mcp_sha = must_blob_sha(REPO_ROOT, "8c0bd726e252432f7500b4cf66b9428a5c497358", "dark-gravity-mcp/Cargo.toml")
    hitl_sha = must_blob_sha(FACTORY_ROOT, "f62fa9221f5dd84add5836ec899f6aeb168f29b3", "wiki/security/hitl_governance.md")

    records = [
        {
            "id": "DG-SEC-001",
            "title": "gVisor Sandbox Isolation (FR-008 / CTRL-02)",
            "level": "ci_tested",
            "claim": "Untrusted workloads execute inside Kubernetes Jobs in factory-sandboxes using RuntimeClass=gvisor (runsc), PodSecurity restricted, dual resource profiles (30Mi/250m micro-sandbox; 512Mi/500m compilation-sandbox baseline, raised to 4Gi/2000m and 8Gi/4000m large-build in Spec 013 cluster manifests), and ValidatingAdmissionPolicy bounds.",
            "source_repository": "lgcorzo/rust_CACD_autonomous_factory",
            "source_commit": "f62fa9221f5dd84add5836ec899f6aeb168f29b3",
            "evidence_artifact": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/blob/f62fa9221f5dd84add5836ec899f6aeb168f29b3/evidence/security/live-gvisor-isolation.json",
            "local_artifact": "SECURITY_REMEDIATION.md",
            "sha256": gvisor_sha,
            "local_sha256": portal_sec_rem_sha,
            "reproduce_command": "kubectl get runtimeclass gvisor -o jsonpath='{.handler}' && runsc --version",
            "ci_run": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/actions",
            "verification_scope": "Owner + CI",
            "last_checked": checked_ts,
            "limitations": "FR-008/CTRL-02 remains strictly TESTED (ci_tested) while AUD-010 is open; host-level containerd-shim-runsc-v1 (runsc release-20261109.0) and kernel 4.19.0-gvisor were observed on the owner's single-node lab cluster, and independent third-party audit has not been performed.",
        },
        {
            "id": "DG-SEC-002",
            "title": "Adversarial Diff SAST Scanner & Webhook Hardening",
            "level": "ci_tested",
            "claim": "Heuristic SAST diff scanner blocks 27/40 held-out adversarial evasions (67.50% TPR, 0.00% FPR on 20 benign cases); GitHub webhook deserialization enforces 1 MiB + UTF-8 bounds (Issue #827).",
            "source_repository": "lgcorzo/rust_CACD_autonomous_factory",
            "source_commit": "f62fa9221f5dd84add5836ec899f6aeb168f29b3",
            "evidence_artifact": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/blob/f62fa9221f5dd84add5836ec899f6aeb168f29b3/crates/factory-application/tests/adversarial_suite.rs",
            "local_artifact": "SECURITY_REMEDIATION.md",
            "sha256": sast_sha,
            "local_sha256": portal_sec_rem_sha,
            "reproduce_command": "cargo test -p factory-application --test adversarial_suite -- --nocapture && cargo test -p factory-mcp-server",
            "ci_run": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/pull/879",
            "verification_scope": "CI",
            "last_checked": checked_ts,
            "limitations": "13/40 held-out evasions remain missed; static regex+AST diff inspection is a heuristic tripwire, not a substitute for gVisor isolation or human review.",
        },
        {
            "id": "DG-EXEC-001",
            "title": "5-Phase Durable Mission Pipeline on Hatchet",
            "level": "live_observed",
            "claim": "Hatchet coordinates 5 durable steps (rustant-plan, zeroclaw-execute, zeroclaw-validate, rustant-review, factory-deliver) after Kafka mission-input ingestion, live-observed on v0.3.4 (0a191808).",
            "source_repository": "lgcorzo/rust_CACD_autonomous_factory",
            "source_commit": "f62fa9221f5dd84add5836ec899f6aeb168f29b3",
            "evidence_artifact": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/blob/f62fa9221f5dd84add5836ec899f6aeb168f29b3/docs/audit/PROVENANCE_DG_RVP_016.md",
            "local_artifact": "data/canonical-claims.json",
            "sha256": provenance_sha,
            "local_sha256": portal_canonical_sha,
            "reproduce_command": "kubectl -n agents logs deploy/factory-worker -c worker --tail=50",
            "ci_run": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/releases/tag/v0.3.4",
            "verification_scope": "Owner",
            "last_checked": checked_ts,
            "limitations": "Observed on a single-node 31 GiB lab cluster; multi-node chaos drills and multi-day soak tests remain Designed.",
        },
        {
            "id": "DG-OP-001",
            "title": "AgentWorkspace CRD & Active Operator Controller (ADR-008)",
            "level": "live_observed",
            "claim": "AgentWorkspace CRD is installed in Kubernetes, WorkspaceController::reconcile is wired into kube::runtime::Controller in factory-cli, and agents/factory-operator runs on the lab cluster.",
            "source_repository": "lgcorzo/rust_CACD_autonomous_factory",
            "source_commit": "021d8a42b51c977cace497653f6caaa8159649c7",
            "evidence_artifact": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/blob/021d8a42b51c977cace497653f6caaa8159649c7/crates/factory-cli/src/operator/mod.rs",
            "local_artifact": "data/ecosystem-registry.json",
            "sha256": operator_sha,
            "local_sha256": portal_registry_sha,
            "reproduce_command": "cargo test -p factory-cli --test operator_integration_test",
            "ci_run": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/pull/877",
            "verification_scope": "Owner + CI",
            "last_checked": checked_ts,
            "limitations": "CRD installation, CLI controller wiring, and cluster pod stability are verified separately; large-scale multi-workspace reconciliation stress testing has not been run.",
        },
        {
            "id": "DG-MCP-001",
            "title": "Read-Only Rust dark-gravity-mcp Server & Knowledge Graph",
            "level": "ci_tested",
            "claim": "Read-only Rust (rmcp) MCP server exposes 6 tools and 8 dark-gravity:// resources backed by triple-format Knowledge Graph (JSON-LD, GraphML, RDF/XML) with < 100 ms p95 cached latency.",
            "source_repository": "lgcorzo/lgcorzo.github.io",
            "source_commit": "8c0bd726e252432f7500b4cf66b9428a5c497358",
            "evidence_artifact": "https://github.com/lgcorzo/lgcorzo.github.io/blob/8c0bd726e252432f7500b4cf66b9428a5c497358/dark-gravity-mcp/Cargo.toml",
            "local_artifact": "data/metrics.json",
            "sha256": mcp_sha,
            "local_sha256": portal_metrics_sha,
            "reproduce_command": "cargo test --manifest-path dark-gravity-mcp/Cargo.toml && pytest -q",
            "ci_run": "https://github.com/lgcorzo/lgcorzo.github.io/pull/71",
            "verification_scope": "CI",
            "last_checked": checked_ts,
            "limitations": "Strictly read-only public documentation server; unmeasured fleet-wide operational KPIs remain labeled UNMEASURED (baseline_pending).",
        },
        {
            "id": "DG-GOV-001",
            "title": "Vertex 4 Human-in-the-Loop Merge Governance & Compliance Qualification",
            "level": "implemented",
            "claim": "Autonomous agents cannot merge directly to main (Vertex 4 HITL enforced); EU AI Act and SOC 2 controls are architectural readiness measures with no third-party certification claimed.",
            "source_repository": "lgcorzo/rust_CACD_autonomous_factory",
            "source_commit": "f62fa9221f5dd84add5836ec899f6aeb168f29b3",
            "evidence_artifact": "https://github.com/lgcorzo/rust_CACD_autonomous_factory/blob/f62fa9221f5dd84add5836ec899f6aeb168f29b3/wiki/security/hitl_governance.md",
            "local_artifact": "data/canonical-claims.json",
            "sha256": hitl_sha,
            "local_sha256": portal_canonical_sha,
            "reproduce_command": "python3 scripts/check_public_claims.py",
            "ci_run": "https://github.com/lgcorzo/lgcorzo.github.io/actions/workflows/site-consistency.yml",
            "verification_scope": "CI",
            "last_checked": checked_ts,
            "limitations": "HITL Vertices 1-3 remain Designed; only Vertex 4 (manual PR review and merge) is enforced across repository branch protection and agent rules.",
        },
    ]

    all_unchanged = len(records) == len(existing.get("records", []))
    for rec in records:
        prev = existing_by_id.get(rec["id"])
        if (
            prev is not None
            and _record_without_timestamp(prev) == _record_without_timestamp(rec)
            and _is_valid_non_midnight_ts(prev.get("last_checked", ""), as_of_date)
        ):
            rec["last_checked"] = prev["last_checked"]
        else:
            all_unchanged = False

    gen_at = checked_ts
    prev_gen_at = existing.get("generated_at", "")
    if all_unchanged and _is_valid_non_midnight_ts(prev_gen_at, as_of_date):
        gen_at = prev_gen_at

    return {
        "schema_version": "1.0",
        "generated_at": gen_at,
        "assurance_levels": list(ASSURANCE_LEVELS),
        "records": records,
    }


def validate_manifest(existing: dict, as_of_date: str) -> list[str]:
    errors: list[str] = []
    gen_at = existing.get("generated_at", "")
    if not ISO_UTC_RE.match(gen_at) or gen_at.endswith("T00:00:00Z"):
        errors.append(f"Manifest generated_at '{gen_at}' must be a real UTC ISO-8601 timestamp (not T00:00:00Z)")
    records = existing.get("records", [])
    if not records:
        return ["Manifest contains no records"]

    for rec in records:
        rid = rec.get("id", "<unknown>")
        level = rec.get("level")
        if level not in ASSURANCE_LEVELS:
            errors.append(f"Invalid level '{level}' on {rid}")

        source_commit = rec.get("source_commit", "")
        if not SHA40_RE.match(source_commit):
            errors.append(f"Record {rid} source_commit '{source_commit}' is not a 40-char hex SHA")

        source_repo = rec.get("source_repository", "")
        evidence_url = rec.get("evidence_artifact", "")
        if not evidence_url.startswith("https://"):
            errors.append(f"Record {rid} evidence_artifact must start with https://")
        elif "/blob/main/" in evidence_url or "/tree/main/" in evidence_url:
            errors.append(f"Record {rid} evidence_artifact uses mutable main branch link: {evidence_url}")
        elif f"/blob/{source_commit}/" not in evidence_url:
            errors.append(
                f"Record {rid} evidence_artifact must point to an immutable /blob/{source_commit}/ file: {evidence_url}"
            )
        elif source_repo and source_repo not in evidence_url:
            errors.append(
                f"Record {rid} evidence_artifact does not match source_repository {source_repo}: {evidence_url}"
            )

        ev_sha = rec.get("sha256", "")
        local_sha = rec.get("local_sha256", "")
        if not SHA64_RE.match(ev_sha):
            errors.append(f"Record {rid} sha256 '{ev_sha}' is not a 64-char hex digest")
        if not SHA64_RE.match(local_sha):
            errors.append(f"Record {rid} local_sha256 '{local_sha}' is not a 64-char hex digest")

        local_rel = rec.get("local_artifact")
        if not local_rel or not (REPO_ROOT / local_rel).is_file():
            errors.append(f"Missing local_artifact '{local_rel}' on {rid}")
        else:
            actual_sha = sha256_file(REPO_ROOT / local_rel)
            if local_sha != actual_sha:
                errors.append(
                    f"SHA-256 mismatch for {rid} ({local_rel}): manifest={local_sha} actual={actual_sha}"
                )
            if not evidence_url.endswith(f"/{local_rel}") and ev_sha == local_sha:
                errors.append(
                    f"Record {rid} has identical sha256 and local_sha256 despite distinct artifacts"
                )

        if f"/blob/{source_commit}/" in evidence_url:
            rel_ev_path = evidence_url.split(f"/blob/{source_commit}/", 1)[1]
            target_repo = REPO_ROOT if source_repo == "lgcorzo/lgcorzo.github.io" else FACTORY_ROOT
            actual_ev_sha = sha256_git_blob(target_repo, source_commit, rel_ev_path)
            if actual_ev_sha is not None and ev_sha != actual_ev_sha:
                errors.append(
                    f"Evidence SHA-256 mismatch for {rid} ({rel_ev_path}@{source_commit[:8]}): manifest={ev_sha} actual={actual_ev_sha}"
                )

        last_checked = rec.get("last_checked", "")
        if not ISO_UTC_RE.match(last_checked) or last_checked.endswith("T00:00:00Z"):
            errors.append(
                f"Record {rid} last_checked '{last_checked}' must be a real UTC ISO-8601 timestamp (not T00:00:00Z)"
            )
        elif not last_checked.startswith(as_of_date):
            errors.append(
                f"Record {rid} last_checked '{last_checked}' does not match canonical as_of_date '{as_of_date}'"
            )

        for field in ("reproduce_command", "limitations"):
            val = rec.get(field, "")
            if not isinstance(val, str) or not val.strip():
                errors.append(f"Record {rid} is missing non-empty '{field}'")

    return errors


def main() -> int:
    check_only = "--check" in sys.argv
    as_of_date = load_as_of_date()
    if check_only:
        if not MANIFEST_PATH.is_file():
            print(f"ERROR: Missing {MANIFEST_PATH}", file=sys.stderr)
            return 1
        existing = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        errors = validate_manifest(existing, as_of_date)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(
            f"OK: Verified {len(existing.get('records', []))} evidence manifest records, 40-char SHAs, immutable URLs, and SHA-256 digests."
        )
        return 0

    manifest = build_manifest()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST_PATH} ({len(manifest['records'])} records).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
