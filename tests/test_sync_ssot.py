from __future__ import annotations

import json
import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_sync_shell_check_passes() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sync_shell.py"), "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"sync_shell.py --check failed:\n{proc.stdout}\n{proc.stderr}"


def test_sync_ssot_check_passes() -> None:
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "sync_ssot.py"), "--check", "--offline"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"sync_ssot.py --check --offline failed:\n{proc.stdout}\n{proc.stderr}"


def test_llms_and_sitemap_invariants() -> None:
    canonical = json.loads((REPO_ROOT / "data" / "canonical-claims.json").read_text(encoding="utf-8"))
    as_of = canonical["as_of_date"]

    llms_txt = (REPO_ROOT / "llms.txt").read_text(encoding="utf-8")
    assert as_of in llms_txt
    assert "https://lgcorzo.github.io/docs/auditor/" in llms_txt

    llms_full = (REPO_ROOT / "llms-full.txt").read_text(encoding="utf-8")
    assert as_of in llms_full
    assert "lgcorzo/llmops-python-package` (DERIVED" in llms_full

    sitemap = (REPO_ROOT / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://lgcorzo.github.io/docs/auditor/" in sitemap
    assert "start-here.html" not in sitemap


def test_strict_consistency_passes_offline() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "check_strict_consistency.py"),
            "--strict",
            "--offline",
            "--portal",
            ".",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"check_strict_consistency.py failed:\n{proc.stdout}\n{proc.stderr}"
