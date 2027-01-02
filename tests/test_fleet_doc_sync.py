from __future__ import annotations

import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import fleet_doc_sync as fds  # noqa: E402


CANONICAL = fds.load_canonical()


def test_replace_38_table_multiple_heading_styles_and_idempotent() -> None:
    samples = [
        (
            "## Sovereign MinIO Ecosystem (38 Repositories)\n\n"
            "Intro sentence about the ecosystem.\n\n"
            "| Category | Repository |\n"
            "| --- | --- |\n"
            "| Core | `lgcorzo/minio` |\n"
            "| Client | `lgcorzo/mc` |\n\n"
            "---\n\n"
            "## Overview\n\nKeep this prose.\n"
        ),
        (
            "### Sovereign Ecosystem Component Map\n\n"
            "| Component | Repos |\n"
            "| --- | --- |\n"
            "| Core | `minio` |\n"
            "| SDK | `minio-go` |\n"
            "| KMS | `kms-go` |\n"
            "| CLI | `mc` |\n\n"
            "### Keep This Subsection\n\nImportant details.\n"
        ),
        (
            "### 4. Sovereign MinIO Ecosystem: Maintained Repositories in `@lgcorzo`\n\n"
            "| Repo | Role |\n"
            "| --- | --- |\n"
            "| `lgcorzo/minio` | Storage |\n"
            "| `lgcorzo/operator` | K8s |\n"
            "| `lgcorzo/mc` | CLI |\n\n"
            "### 5. Sovereign Maintenance Protocol\n\n"
            "```mermaid\nflowchart TD\n  A --> B\n```\n"
        ),
    ]

    for sample in samples:
        once, actions = fds.transform_readme(sample, CANONICAL)
        assert "replaced_38_table" in actions
        assert "<!--DG:ECOSYSTEM-POINTER-->" in once
        assert "<!--/DG:ECOSYSTEM-POINTER-->" in once
        assert "https://lgcorzo.github.io/REPOSITORIES.md" in once
        assert "Keep this prose." in once or "Keep This Subsection" in once or "mermaid" in once

        twice, actions2 = fds.transform_readme(once, CANONICAL)
        assert twice == once
        assert actions2 == []


def test_preserves_architecture_diagram_and_setext_sections() -> None:
    sample = (
        "## Sovereign MinIO Ecosystem Architecture\n\n"
        "```\n+---+\n| A |\n+---+\n```\n\n"
        "## Sovereign Ecosystem Repositories (38 Repositories)\n\n"
        "| Category | Repo |\n"
        "| --- | --- |\n"
        "| Core | `lgcorzo/minio` |\n\n"
        "Initialize a MinIO Client Object\n"
        "--------------------------------\n\n"
        "Keep this Go example!\n"
    )
    out, _ = fds.transform_readme(sample, CANONICAL)
    assert "## Sovereign MinIO Ecosystem Architecture" in out
    assert "+---+" in out
    assert "Initialize a MinIO Client Object" in out
    assert "Keep this Go example!" in out
    assert "<!--DG:ECOSYSTEM-POINTER-->" in out


def test_strips_v7_version_branding() -> None:
    sample = "Part of **Dark Gravity Autonomous CA/CD Software Factory (V7.2 / V7.3)** and (`V7.2 / V7.3`).\n"
    out, actions = fds.transform_readme(sample, CANONICAL)
    assert "V7.2" not in out
    assert "V7.3" not in out
    assert "stripped_v7_version" in actions


def test_reconciles_manifest_counts_and_kafka_topic() -> None:
    sample = (
        "---\nplatform: Dark Gravity\n---\n"
        "Operating over **66 public repositories** (`64` active + `2` archived) "
        "post-Kafka `mission-ingestion`.\n"
        "Context: `64` public repos = `22` original + `42` maintained forks.\n"
    )
    out, actions = fds.transform_manifest(sample, CANONICAL)
    assert "66" not in out
    assert "mission-ingestion" not in out
    assert "mission-input" in out
    assert "**63 public repositories** (`61` active + `2` archived)" in out
    assert "reconciled_manifest_counts" in actions
    assert "fixed_kafka_topic" in actions
    assert fds.estimate_tokens(out) < 1200


def test_skips_frozen_kes_repo(tmp_path: pathlib.Path) -> None:
    kes = tmp_path / "kes"
    (kes / ".git").mkdir(parents=True)
    readme = kes / "README.md"
    readme.write_text("## Sovereign MinIO Ecosystem (38 Repositories)\n\n| Repo |\n| --- |\n| `lgcorzo/minio` |\n", encoding="utf-8")
    rc = fds.main(["--repos-root", str(tmp_path), "--apply"])
    assert rc == 0
    assert "38 Repositories" in readme.read_text(encoding="utf-8")


def test_rejects_doc011_leak_in_output(tmp_path: pathlib.Path) -> None:
    repo = tmp_path / "sample-spoke"
    (repo / ".git").mkdir(parents=True)
    manifest = repo / "DARK_GRAVITY_MANIFEST.md"
    manifest.write_text(
        "Connect to 10.20.30.40 over mission-ingestion.\n",
        encoding="utf-8",
    )
    rc = fds.main(["--repo-path", str(repo), "--apply"])
    assert rc == 1
    assert "mission-ingestion" in manifest.read_text(encoding="utf-8")


def test_allows_preexisting_upstream_readme_examples(tmp_path: pathlib.Path) -> None:
    repo = tmp_path / "dperf"
    (repo / ".git").mkdir(parents=True)
    readme = repo / "README.md"
    readme.write_text(
        "## Sovereign MinIO Ecosystem (38 Repositories)\n\n"
        "| Repo |\n| --- |\n| `lgcorzo/minio` |\n\n"
        "Example: `./dperf /mnt/drive1`\n",
        encoding="utf-8",
    )
    rc = fds.main(["--repo-path", str(repo), "--apply"])
    assert rc == 0
    out = readme.read_text(encoding="utf-8")
    assert "<!--DG:ECOSYSTEM-POINTER-->" in out
    assert "./dperf /mnt/drive1" in out
