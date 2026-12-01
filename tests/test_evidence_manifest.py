from __future__ import annotations

import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_evidence_manifest_sha256_integrity() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "build_evidence_manifest.py"), "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"build_evidence_manifest.py --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_evidence_page_has_all_cards_and_levels() -> None:
    text = (REPO_ROOT / "evidence.html").read_text(encoding="utf-8")
    for card_id in ("DG-SEC-001", "DG-SEC-002", "DG-EXEC-001", "DG-OP-001", "DG-MCP-001", "DG-GOV-001"):
        assert card_id in text, f"evidence.html missing card {card_id}"
    for level in ("Designed", "Implemented", "CI tested", "Live observed", "Independently verified"):
        assert level in text, f"evidence.html missing assurance level {level}"


def test_index_reconciles_credibility_items() -> None:
    text = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    assert "281223f1" not in text
    assert "2026-11-10" not in text
    assert "10 original source repositories + 54 maintained forks" not in text
    assert "2026-12-01" in text
    assert "0a191808" in text
    assert "f62fa922" in text
    assert "Resource-Constrained Autonomous Engineering" in text


def test_ai_agents_renders_markdown_via_github_and_keeps_raw() -> None:
    text = (REPO_ROOT / "ai-agents" / "index.html").read_text(encoding="utf-8")
    assert "https://github.com/lgcorzo/lgcorzo.github.io/blob/main/DARK_GRAVITY_MANIFEST.md" in text
    assert "https://github.com/lgcorzo/lgcorzo.github.io/blob/main/docs/auditor/executive-summary.md" in text
    assert "../DARK_GRAVITY_MANIFEST.md" in text
    assert "../docs/auditor/executive-summary.md" in text
