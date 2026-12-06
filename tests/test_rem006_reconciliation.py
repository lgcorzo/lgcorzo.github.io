import json
import pathlib
import subprocess
import xml.etree.ElementTree as ET

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
SITEMAP_PATH = REPO_ROOT / "sitemap.xml"
BASE_URL = "https://lgcorzo.github.io"


def test_public_repo_count_matches_github_api() -> None:
    """T6a: Compare live GitHub public repo count against data/canonical-claims.json.
    Skips gracefully when network or gh CLI is unavailable.
    """
    try:
        proc = subprocess.run(
            [
                "gh",
                "repo",
                "list",
                "lgcorzo",
                "--limit",
                "100",
                "--json",
                "name,isFork,visibility",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        pytest.skip(f"gh CLI unavailable or timed out: {exc}")

    if proc.returncode != 0:
        pytest.skip(f"gh CLI failed (network/auth unavailable): {proc.stderr.strip()}")

    repos = json.loads(proc.stdout)
    public_count = sum(1 for r in repos if r.get("visibility") == "PUBLIC")

    canonical = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    expected_total = canonical["repository_statistics"]["public_repositories_total"]
    assert public_count == expected_total, (
        f"GitHub API reports {public_count} public repos, "
        f"but canonical-claims.json has {expected_total}"
    )


def test_sitemap_urls_exist_and_start_here_canonical() -> None:
    """T6b: Validate every URL in sitemap.xml maps to an existing file/index.html
    and that start-here.html is a redirect stub to /start-here/.
    """
    tree = ET.parse(SITEMAP_PATH)
    root = tree.getroot()
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [el.text for el in root.findall("sm:url/sm:loc", ns) if el.text]
    assert locs, "sitemap.xml contains no <loc> entries"

    assert f"{BASE_URL}/start-here/" in locs
    assert f"{BASE_URL}/notebooks.html" in locs
    assert f"{BASE_URL}/reference-architecture/" in locs
    assert f"{BASE_URL}/start-here.html" not in locs

    for loc in locs:
        assert loc.startswith(BASE_URL), f"Unexpected origin in sitemap: {loc}"
        rel = loc[len(BASE_URL):].lstrip("/")
        if not rel or rel.endswith("/"):
            target = REPO_ROOT / rel / "index.html"
        else:
            target = REPO_ROOT / rel
        assert target.exists(), f"Sitemap URL {loc} -> missing {target}"

    stub = (REPO_ROOT / "start-here.html").read_text(encoding="utf-8")
    assert 'href="https://lgcorzo.github.io/start-here/"' in stub
    assert 'http-equiv="refresh"' in stub
