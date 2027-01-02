from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")


def test_evidence_manifest_sha256_integrity() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "build_evidence_manifest.py"), "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"build_evidence_manifest.py --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_sync_portal_from_canonical_check() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sync_portal_from_canonical.py"), "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"sync_portal_from_canonical.py --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_evidence_manifest_immutable_links_and_fields() -> None:
    manifest = json.loads((REPO_ROOT / "data" / "evidence-manifest.json").read_text(encoding="utf-8"))
    iso_utc_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
    gen_at = manifest.get("generated_at", "")
    assert iso_utc_re.match(gen_at) and not gen_at.endswith("T00:00:00Z"), f"Invalid generated_at: {gen_at}"
    records = manifest.get("records", [])
    assert len(records) == 6
    sha64_re = re.compile(r"^[0-9a-f]{64}$")
    for rec in records:
        assert SHA40_RE.match(rec["source_commit"]), f"Non-40-char SHA on {rec['id']}"
        assert sha64_re.match(rec["sha256"]), f"Invalid sha256 on {rec['id']}"
        assert sha64_re.match(rec["local_sha256"]), f"Invalid local_sha256 on {rec['id']}"
        assert rec["sha256"] != rec["local_sha256"], f"Distinct artifacts must have distinct hashes on {rec['id']}"
        assert iso_utc_re.match(rec["last_checked"]) and not rec["last_checked"].endswith("T00:00:00Z")
        assert "/blob/main/" not in rec["evidence_artifact"]
        assert "/tree/main/" not in rec["evidence_artifact"]
        assert rec["reproduce_command"].strip()
        assert rec["limitations"].strip()
        if rec["id"] == "DG-EXEC-001":
            assert "mission-input" in rec["claim"]
            assert "mission-ingestion" not in rec["claim"]


def test_auditor_pack_dates_synchronized() -> None:
    as_of_date = json.loads((REPO_ROOT / "data" / "canonical-claims.json").read_text(encoding="utf-8"))["as_of_date"]
    for name in ("executive-summary", "architecture", "research", "metrics", "ecosystem"):
        text = (REPO_ROOT / "docs" / "auditor" / f"{name}.md").read_text(encoding="utf-8")
        assert f'as_of_date: "{as_of_date}"' in text
        assert 'verified: "false"' in text


def test_evidence_page_has_all_cards_and_levels() -> None:
    text = (REPO_ROOT / "evidence.html").read_text(encoding="utf-8")
    for card_id in ("DG-SEC-001", "DG-SEC-002", "DG-EXEC-001", "DG-OP-001", "DG-MCP-001", "DG-GOV-001"):
        assert card_id in text, f"evidence.html missing card {card_id}"
    for level in ("Designed", "Implemented", "CI tested", "Live observed", "Independently verified"):
        assert level in text, f"evidence.html missing assurance level {level}"
    cards_block = text.split("<!--CANONICAL:EVIDENCE_CARDS-->", 1)[1].split("<!--/CANONICAL:EVIDENCE_CARDS-->", 1)[0]
    assert "/blob/main/" not in cards_block
    assert "/tree/main/" not in cards_block
    assert "30Mi/250m" in text
    assert "512Mi/500m" in text


def test_index_reconciles_credibility_items() -> None:
    as_of_date = json.loads((REPO_ROOT / "data" / "canonical-claims.json").read_text(encoding="utf-8"))["as_of_date"]
    text = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    assert "281223f1" not in text
    assert "2026-11-10" not in text
    assert "10 original source repositories + 54 maintained forks" not in text
    assert as_of_date in text
    assert "af839a12" in text
    assert "f62fa922" in text
    assert "Resource-Constrained Autonomous Engineering" in text
    assert "diag-mission-1794303600-1794303618" in text
    assert "sandbox-job-544c1af1-q6k2k" in text
    assert "30Mi" in text and "250m" in text
    assert "512Mi" in text and "500m" in text


def test_ai_agents_renders_markdown_via_github_and_keeps_raw() -> None:
    text = (REPO_ROOT / "ai-agents" / "index.html").read_text(encoding="utf-8")
    assert "https://github.com/lgcorzo/lgcorzo.github.io/blob/main/DARK_GRAVITY_MANIFEST.md" in text
    assert "https://github.com/lgcorzo/lgcorzo.github.io/blob/main/docs/auditor/executive-summary.md" in text
    assert "../DARK_GRAVITY_MANIFEST.md" in text
    assert "../docs/auditor/executive-summary.md" in text


def test_architecture_and_notebooks_use_5_level_tags_and_lab_wording() -> None:
    arch = (REPO_ROOT / "architecture.html").read_text(encoding="utf-8")
    assert "281223f1" not in arch
    assert "status-verified" not in arch
    assert "status-deployed" not in arch
    assert "server.internal.lgcorzo" not in arch

    nb = (REPO_ROOT / "notebooks.html").read_text(encoding="utf-8")
    assert "Production Kubernetes cluster" not in nb
    assert "status-verified" not in nb
    assert "status-deployed" not in nb
    assert "· VERIFIED" not in nb
    assert '<span class="status-tag status-demonstration">Demonstration</span>' in nb
    assert '<span class="status-tag status-ci-tested">CI tested</span>' in nb
    assert "Owner-operated Kubernetes lab cluster" in nb

    ref = (REPO_ROOT / "reference-architecture" / "index.html").read_text(encoding="utf-8")
    assert "status-verified" not in ref
    assert "status-deployed" not in ref

    for doc_name in ("DARK_GRAVITY_MANIFEST.md", "AGENTS.md"):
        assert "mission-ingestion" not in (REPO_ROOT / doc_name).read_text(encoding="utf-8")
