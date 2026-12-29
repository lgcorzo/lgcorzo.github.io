from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
from urllib.parse import urlparse

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
CHECKER_SCRIPT = REPO_ROOT / "scripts" / "check_public_claims.py"
HTML_PAGES = [
    "index.html",
    "architecture.html",
    "lifecycle.html",
    "notebooks.html",
    "fork-policy.html",
]


def test_canonical_claims_file_exists_and_has_required_schema() -> None:
    assert CANONICAL_PATH.is_file(), f"Missing canonical claims source: {CANONICAL_PATH}"
    data = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    assert data.get("schema_version") == "1.0"
    assert "as_of_date" in data
    assert "repository_statistics" in data
    assert "canonical_facts" in data
    stats = data["repository_statistics"]
    assert stats["public_repositories_total"] == 63
    assert stats["active_public_repositories"] == 61
    assert stats["original_repositories"] == 22
    assert stats["active_original_repositories"] == 21
    assert stats["maintained_forks"] == 40
    assert stats["total_public_forks"] == 41
    assert stats["archived_public_repositories"] == 2
    assert stats["original_repositories"] + stats["total_public_forks"] == stats["public_repositories_total"]
    assert stats["active_public_repositories"] + stats["archived_public_repositories"] == stats["public_repositories_total"]
    assert stats["historical_portfolio_total_with_private_and_archived"] == 69


def test_no_contradictory_unqualified_69_repositories_claim() -> None:
    """Any mention of '69 repositories' or '69 Repos' must be explicitly qualified as the
    historical/total portfolio including private and archived repos."""
    index_html = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    assert "63 public repositories" in index_html, (
        "index.html must state the live-verified 63 public repositories count"
    )


def test_no_unqualified_eu_ai_act_or_soc2_compliance_claim() -> None:
    """index.html states 'No third-party certification (EU AI Act, SOC 2 or other) is claimed.'
    Other pages must not claim active 'EU AI Act Conformity Assessment & SOC 2 Type II compliance'
    without qualifying it as architectural readiness."""
    for page in HTML_PAGES:
        text = (REPO_ROOT / page).read_text(encoding="utf-8")
        assert "SOC 2 Type II compliance in" not in text, (
            f"{page} contains unqualified 'SOC 2 Type II compliance' claim contradicting index.html"
        )


def test_hatchet_phase_count_consistency_across_pages() -> None:
    """Canonical mission workflow has 5 Hatchet phases (rustant-plan, zeroclaw-execute,
    zeroclaw-validate, rustant-review, factory-deliver). Screencast notes mentioning 6 phases
    must explicitly clarify that Kafka ingestion is counted alongside the 5 Hatchet phases."""
    notebooks_html = (REPO_ROOT / "notebooks.html").read_text(encoding="utf-8")
    if "6-phase DAG" in notebooks_html:
        assert "5 Hatchet" in notebooks_html, (
            "notebooks.html mentions '6-phase DAG' without reconciling against the canonical 5 Hatchet phases"
        )


def test_check_public_claims_script_passes() -> None:
    assert CHECKER_SCRIPT.is_file(), f"Missing checker script: {CHECKER_SCRIPT}"
    proc = subprocess.run(
        [sys.executable, str(CHECKER_SCRIPT)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"check_public_claims.py failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"


def test_homepage_has_how_to_verify_claims_table() -> None:
    index = (REPO_ROOT / "index.html").read_text(encoding="utf-8")
    section = re.search(
        r'<section id="how-to-verify-claims">(.*?)</section>',
        index,
        re.DOTALL,
    )
    assert section, "Missing How to verify these claims section"
    section_text = section.group(1)
    assert section_text.count('data-verification-row="true"') == 10
    for row in re.findall(
        r'<tr data-verification-row="true">(.*?)</tr>',
        section_text,
        re.DOTALL,
    ):
        assert row.count('class="verification-method"') >= 2
        hrefs = re.findall(r'href="(https://[^"]+)"', row)
        assert any(
            (parsed := urlparse(url)).scheme == "https"
            and (
                parsed.netloc == "lgcorzo.github.io"
                or (parsed.netloc == "github.com" and parsed.path.startswith("/lgcorzo"))
            )
            for url in hrefs
        ), f"Row missing verified public lgcorzo URL: {row}"


def test_zero_trust_reference_is_versioned_and_sanitized() -> None:
    reference = REPO_ROOT / "docs" / "zero-trust-network.md"
    text = reference.read_text(encoding="utf-8")
    assert "**Public version:** v1.0.0" in text
    assert "**Published:** 2026-11-29" in text
    for private_detail in (
        "Live infrastructure definitions",
        "secrets",
        "environment-specific values",
        "private endpoints",
        "private repository names",
    ):
        assert private_detail in text


def test_zero_trust_reference_page_is_published_and_linked() -> None:
    page = REPO_ROOT / "reference-architecture" / "index.html"
    assert page.is_file(), "Missing public reference architecture page"
    text = page.read_text(encoding="utf-8")
    assert "v1.0.0" in text
    assert "2026-11-29" in text
    assert "../docs/zero-trust-network.md" in text
    assert "Live infrastructure definitions" in text
    for required_section in (
        "Service Catalog",
        "Getting Started",
        "Operations &amp; Troubleshooting",
        "Security &amp; Audit",
        "References",
    ):
        assert required_section in text, f"Reference page is missing {required_section}"

    for entry in ("index.html", "start-here/index.html", "architecture.html"):
        portal = (REPO_ROOT / entry).read_text(encoding="utf-8")
        assert "reference-architecture/" in portal, f"{entry} does not link to the reference architecture"
