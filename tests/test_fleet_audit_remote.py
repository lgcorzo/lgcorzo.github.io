from __future__ import annotations

import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import fleet_audit_remote as far  # noqa: E402


CANONICAL = {
    "repository_statistics": {
        "public_repositories_total": 3,
        "active_public_repositories": 2,
        "archived_public_repositories": 1,
        "total_public_forks": 1,
        "original_repositories": 2,
    }
}


def test_evaluate_repo_metadata_clean() -> None:
    repos = [
        {"name": "rust_CACD_autonomous_factory", "private": False, "archived": False, "fork": False, "has_wiki": True},
        {"name": "pkg", "private": False, "archived": False, "fork": False, "has_wiki": False},
        {"name": "kes", "private": False, "archived": True, "fork": True, "has_wiki": True},
    ]
    assert far.evaluate_repo_metadata(repos, CANONICAL) == []


def test_evaluate_repo_metadata_catches_count_wiki_and_kes_drift() -> None:
    repos = [
        {"name": "pkg", "private": False, "archived": False, "fork": False, "has_wiki": True},
        {"name": "kes", "private": False, "archived": False, "fork": True, "has_wiki": False},
    ]
    findings = far.evaluate_repo_metadata(repos, CANONICAL)
    assert any("[COUNT]" in f for f in findings)
    assert any("kes" in f and "FROZEN_READONLY" in f for f in findings)
    assert any("[WIKI]" in f and "pkg" in f for f in findings)


def test_evaluate_doc_text_catches_drift_and_passes_clean() -> None:
    assert far.evaluate_doc_text("pkg", "README.md", "## Dark Gravity & Sovereign Storage Ecosystem\n") == []
    assert far.evaluate_doc_text("pkg", "README.md", "## Sovereign MinIO Ecosystem (38 Repositories)\n")
    assert far.evaluate_doc_text("warp", "README.md", "Dark Gravity (V7.2 / V7.3)\n")
    assert far.evaluate_doc_text("minio", "DARK_GRAVITY_MANIFEST.md", "post-Kafka `mission-input` over 63 public repositories\n") == []
    assert far.evaluate_doc_text("minio", "DARK_GRAVITY_MANIFEST.md", "post-Kafka `mission-ingestion`\n")
    assert far.evaluate_doc_text("minio", "DARK_GRAVITY_MANIFEST.md", "across `66` public repositories\n")
