#!/usr/bin/env python3
"""Unified deterministic SSOT orchestrator for lgcorzo.github.io.

Coordinates:
  1. tools/build_evidence_manifest.py
  2. tools/sync_portal_from_canonical.py
  3. tools/sync_shell.py
  4. tools/knowledge_graph/build_knowledge_graph.py (--out-dir . --refresh-auditor)
  5. Deterministic rendering of llms.txt, llms-full.txt, and sitemap.xml

Modes:
  python3 tools/sync_ssot.py [--offline]         # regenerate in place (idempotent)
  python3 tools/sync_ssot.py --check [--offline] # fail with exit 1 on any drift
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
KG_JSON_PATH = REPO_ROOT / "knowledge_graph.json"
KG_GRAPHML_PATH = REPO_ROOT / "knowledge_graph.graphml"
KG_RDF_PATH = REPO_ROOT / "knowledge_graph.rdf"
LLMS_TXT_PATH = REPO_ROOT / "llms.txt"
LLMS_FULL_TXT_PATH = REPO_ROOT / "llms-full.txt"
SITEMAP_PATH = REPO_ROOT / "sitemap.xml"
FACTORY_ROOT = (REPO_ROOT.parent / "rust_CACD_autonomous_factory").resolve()

SITEMAP_PATHS = (
    "/",
    "/start-here/",
    "/ai-agents/",
    "/architecture.html",
    "/lifecycle.html",
    "/evidence.html",
    "/fork-policy.html",
    "/metrics.html",
    "/notebooks.html",
    "/reference-architecture/",
    "/audit/",
    "/docs/auditor/",
)


def load_canonical() -> dict:
    return json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))


def render_llms_txt(canonical: dict) -> str:
    as_of = canonical["as_of_date"]
    src = canonical["source_repository"]
    release_tag = src["release_tag"]
    repo = src["repository"]
    stats = canonical["repository_statistics"]
    pub_total = stats["public_repositories_total"]
    active_total = stats["active_public_repositories"]
    archived_total = stats["archived_public_repositories"]
    non_forks = stats["original_repositories"]
    total_forks = stats["total_public_forks"]
    maintained_forks = stats["maintained_forks"]
    archived_forks = total_forks - maintained_forks
    profiles = canonical["sandbox_profiles"]
    micro = profiles["micro_sandbox"]
    comp = profiles["compilation_sandbox"]

    return (
        "# Dark Gravity — Autonomous Portfolio Engineering (lgcorzo.github.io)\n"
        "\n"
        f"> Independent personal research and engineering lab by `@lgcorzo`, operating a Kubernetes-native autonomous software engineering factory in Rust (`rust_CACD_autonomous_factory`) across a heterogeneous {pub_total}-repository public portfolio. **AI agents operate. Sandboxes contain. Evidence proves. Humans govern.**\n"
        "\n"
        f"## Canonical Facts (checked {as_of})\n"
        f"- **Core Repository**: https://github.com/{repo} (Apache-2.0, Rust Edition 2024, 5 crates, release `{release_tag}`)\n"
        "- **Pipeline**: 5 durable Hatchet steps (`rustant-plan`, `zeroclaw-execute`, `zeroclaw-validate`, `rustant-review`, `factory-deliver`) after Kafka `mission-input` ingestion (6 stages end to end).\n"
        '- **Portfolio Execution Waves (Spec 004)**: Sequential ("one by one") rollout across **Wave 0 (Canary)**, **Wave 1 (Owned Apps)**, **Wave 2 (Strategic Forks)**, **Wave 3 (Infrastructure)**, and **Wave 4 (Public Portal)** — plus explicit "When NOT to Act" guardrails (`lgcorzo/kes` `FROZEN_READONLY`, self-referential safety guard, and non-intrusive `MAINTAINED_FORK_PROFILE`).\n'
        f"- **Isolation**: `gVisor` (`runsc`) container sandboxing; micro-sandbox (`{micro['memory_limit']}` RAM / `{micro['cpu_limit']}` CPU) and compilation sandbox (`{comp['memory_limit']}` RAM / `{comp['cpu_limit']}` CPU; updated to `4Gi`/`8Gi` in Spec 013 cluster manifests).\n"
        "- **Human-in-the-Loop (HITL)**: Agents never auto-merge to `main`.\n"
        "- **Compliance**: Aligned with / informed by EU AI Act, SOC 2, and ISO/IEC/IEEE 42010; **no third-party certification is claimed**.\n"
        f"- **Portfolio**: {pub_total} public repositories ({active_total} active + {archived_total} archived [`lgcorzo/kes`, `lgcorzo/devops_job_shop_scheduling`]) = {non_forks} non-fork (original + derived mirrors) + {total_forks} forks ({maintained_forks} active + {archived_forks} archived `kes`).\n"
        "\n"
        "## Key Pages\n"
        "- [Home](https://lgcorzo.github.io/)\n"
        "- [Start Here](https://lgcorzo.github.io/start-here/)\n"
        "- [AI Agents Entry](https://lgcorzo.github.io/ai-agents/)\n"
        "- [AI Auditor Pack](https://lgcorzo.github.io/docs/auditor/)\n"
        "- [External Audit Verification](https://lgcorzo.github.io/audit/)\n"
        "- [Architecture](https://lgcorzo.github.io/architecture.html)\n"
        "- [Evidence](https://lgcorzo.github.io/evidence.html)\n"
        "- [Fork Policy](https://lgcorzo.github.io/fork-policy.html)\n"
        "- [Canonical Claims JSON](https://lgcorzo.github.io/data/canonical-claims.json)\n"
    )


def render_llms_full_txt(canonical: dict) -> str:
    as_of = canonical["as_of_date"]
    src = canonical["source_repository"]
    repo = src["repository"]
    release_tag = src["release_tag"]
    stats = canonical["repository_statistics"]
    pub_total = stats["public_repositories_total"]
    active_total = stats["active_public_repositories"]
    archived_total = stats["archived_public_repositories"]
    non_forks = stats["original_repositories"]
    active_non_forks = stats["active_original_repositories"]
    total_forks = stats["total_public_forks"]
    maintained_forks = stats["maintained_forks"]
    archived_forks = total_forks - maintained_forks
    levels = canonical["assurance_levels"]

    return (
        f"# Dark Gravity Lab — Full Agent Context (`llms-full.txt`, checked {as_of})\n"
        "\n"
        "## Overview\n"
        "Dark Gravity Lab is an independent personal research and engineering project by `@lgcorzo`.\n"
        f"Its core system (`{repo}`, release `{release_tag}`) is a 5-crate Rust workspace (`factory-core`, `factory-application`, `factory-mcp-server`, `factory-infrastructure`, `factory-cli`) running on Kubernetes with `gVisor` (`runsc`) sandboxing, Kafka `mission-input` event ingestion, and 5 durable Hatchet workflow steps (`rustant-plan`, `zeroclaw-execute`, `zeroclaw-validate`, `rustant-review`, `factory-deliver`) — 6 stages end to end.\n"
        f"The public portfolio comprises {pub_total} public repositories ({active_total} active: {active_non_forks} non-fork + {maintained_forks} maintained forks; {archived_total} archived: `lgcorzo/kes` [{archived_forks} archived fork, `FROZEN_READONLY`] and `lgcorzo/devops_job_shop_scheduling`).\n"
        "\n"
        "## Assurance Levels\n"
        "Only five assurance levels are used across this site:\n"
        f"1. `Designed` — {levels['designed']}\n"
        f"2. `Implemented` — {levels['implemented']}\n"
        f"3. `CI tested` — {levels['ci_tested']}\n"
        f"4. `Live observed` — {levels['live_observed']}\n"
        f"5. `Independently verified (none claimed)` — {levels['independently_verified']}\n"
        "\n"
        "## Flagship Repositories\n"
        "1. `lgcorzo/rust_CACD_autonomous_factory` (ORIGINAL, Apache-2.0) — Core 5-crate Rust CA/CD orchestrator.\n"
        "2. `lgcorzo/mlops-python-package` (DERIVED from `fmind/mlops-python-package`, MIT) — Deterministic MLOps reference package.\n"
        "3. `lgcorzo/llmops-python-package` (DERIVED from `fmind/mlops-python-package`, MIT) — LLMOps evaluation, prompt linting, and Hatchet DSLs, structured per ISO/IEC/IEEE 42010 (no formal certification claimed).\n"
        "4. `lgcorzo/fastapi-autogen-team` (ORIGINAL, MIT) — Native Rust (`Axum` + `Rig`) streaming SSE multi-agent service.\n"
        "5. `lgcorzo/speckit-superpowers-bridge` (FORK of `lihan3238/speckit-superpowers-bridge`, MIT) — Spec-Kit to Superpowers workflow bridge.\n"
        "6. `lgcorzo/lgcorzo.github.io` (ORIGINAL, MIT) — Public engineering portal, evidence manifest, and auditor hub.\n"
        "\n"
        f"## Portfolio Reconciliation (`data/canonical-claims.json`, {as_of})\n"
        f"- Total public repositories: `{pub_total}` (`{non_forks}` non-fork + `{total_forks}` forks)\n"
        f"- Active public repositories: `{active_total}` (`{active_non_forks}` non-fork + `{maintained_forks}` active maintained forks)\n"
        f"- Archived public repositories: `{archived_total}` (`lgcorzo/kes`, `lgcorzo/devops_job_shop_scheduling`)\n"
    )


def render_sitemap_xml() -> str:
    entries = "\n".join(
        f"  <url><loc>https://lgcorzo.github.io{path}</loc></url>"
        for path in SITEMAP_PATHS
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
        "</urlset>\n"
    )


def stable_kg_timestamp(as_of_date: str) -> str:
    if KG_JSON_PATH.is_file():
        try:
            existing = json.loads(KG_JSON_PATH.read_text(encoding="utf-8"))
            ts = existing.get("generated_at", "")
            if isinstance(ts, str) and ts.startswith(as_of_date):
                return ts
        except Exception:
            pass
    return f"{as_of_date}T12:00:00Z"


def run_step(args: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(REPO_ROOT),
        capture_output=capture,
        text=True,
        check=False,
    )


def write_if_changed(path: pathlib.Path, content: str) -> bool:
    orig = path.read_text(encoding="utf-8") if path.is_file() else None
    if orig != content:
        path.write_text(content, encoding="utf-8")
        print(f"Updated {path.relative_to(REPO_ROOT)}")
        return True
    return False


def check_mode(canonical: dict) -> int:
    errors: list[str] = []
    subchecks = [
        ("build_evidence_manifest", ["tools/build_evidence_manifest.py", "--check"]),
        ("sync_portal_from_canonical", ["tools/sync_portal_from_canonical.py", "--check"]),
        ("sync_shell", ["tools/sync_shell.py", "--check"]),
    ]
    for label, cmd in subchecks:
        proc = run_step(cmd, capture=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            errors.append(f"{label} failed: {detail}")
        else:
            print(proc.stdout.strip())

    rendered_targets = [
        (LLMS_TXT_PATH, render_llms_txt(canonical)),
        (LLMS_FULL_TXT_PATH, render_llms_full_txt(canonical)),
        (SITEMAP_PATH, render_sitemap_xml()),
    ]
    for path, expected in rendered_targets:
        actual = path.read_text(encoding="utf-8") if path.is_file() else None
        if actual != expected:
            errors.append(
                f"Drift detected in {path.relative_to(REPO_ROOT)}. Run python3 tools/sync_ssot.py"
            )

    for kg_path in (KG_JSON_PATH, KG_GRAPHML_PATH, KG_RDF_PATH):
        if not kg_path.is_file():
            errors.append(f"Missing Knowledge Graph artifact: {kg_path.relative_to(REPO_ROOT)}")
    if KG_JSON_PATH.is_file():
        try:
            kg = json.loads(KG_JSON_PATH.read_text(encoding="utf-8"))
            if not kg.get("nodes") or not kg.get("edges"):
                errors.append("knowledge_graph.json is missing nodes or edges")
        except Exception as exc:
            errors.append(f"knowledge_graph.json failed to parse: {exc}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print(f"OK: Unified SSOT hub verified cleanly ({canonical['as_of_date']}).")
    return 0


def sync_mode(canonical: dict, *, offline: bool) -> int:
    as_of_date = canonical["as_of_date"]

    # 1. Deterministic Knowledge Graph + Auditor Pack refresh with stable timestamp
    #    (runs before sync_portal_from_canonical.py so canonical as_of_date wins in frontmatter)
    kg_ts = stable_kg_timestamp(as_of_date)
    proc = run_step(
        [
            "tools/knowledge_graph/build_knowledge_graph.py",
            "--out-dir",
            ".",
            "--refresh-auditor",
            "--generated-at",
            kg_ts,
        ]
    )
    if proc.returncode != 0:
        return proc.returncode

    # 2. Evidence manifest (skip rebuild when --offline and sibling factory repo absent & check passes)
    if offline and not (FACTORY_ROOT / ".git").exists():
        chk = run_step(["tools/build_evidence_manifest.py", "--check"], capture=True)
        if chk.returncode != 0:
            print(chk.stdout + chk.stderr, file=sys.stderr)
            return chk.returncode
    else:
        proc = run_step(["tools/build_evidence_manifest.py"])
        if proc.returncode != 0:
            return proc.returncode

    # 3. Portal canonical marker & Auditor Pack as_of_date sync
    proc = run_step(["tools/sync_portal_from_canonical.py"])
    if proc.returncode != 0:
        return proc.returncode

    # 4. Shell header/footer/pager sync
    proc = run_step(["tools/sync_shell.py"])
    if proc.returncode != 0:
        return proc.returncode

    # 5. Deterministic llms.txt, llms-full.txt, and sitemap.xml
    write_if_changed(LLMS_TXT_PATH, render_llms_txt(canonical))
    write_if_changed(LLMS_FULL_TXT_PATH, render_llms_full_txt(canonical))
    write_if_changed(SITEMAP_PATH, render_sitemap_xml())

    print(f"OK: SSOT sync complete ({as_of_date}).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Unified SSOT hub sync and drift checker.")
    parser.add_argument("--check", action="store_true", help="Fail with exit 1 on any drift without writing files.")
    parser.add_argument("--offline", action="store_true", help="Avoid network calls when sibling factory repo is absent.")
    args = parser.parse_args(argv)

    if not CANONICAL_PATH.is_file():
        print(f"ERROR: Missing {CANONICAL_PATH}", file=sys.stderr)
        return 1

    canonical = load_canonical()
    if args.check:
        return check_mode(canonical)
    return sync_mode(canonical, offline=args.offline)


if __name__ == "__main__":
    raise SystemExit(main())
