#!/usr/bin/env python3
"""Keep the header, footer and prev/next pager identical on every page.

Each page holds three marker pairs, e.g.
  <!--SHELL:HEADER--> ... <!--/SHELL:HEADER-->
This script rewrites what sits between the markers using depth-aware relative URLs
so root pages and subdirectory pages (/start-here/, /ai-agents/) stay consistent.
Run after editing: python3 tools/sync_shell.py
Check without modifying files: python3 tools/sync_shell.py --check
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CANONICAL_PATH = ROOT / "data" / "canonical-claims.json"


def load_canonical() -> dict:
    return json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))


def build_pages(canonical: dict) -> list[tuple[str, str, str, str | None]]:
    stats = canonical.get("repository_statistics", {})
    maintained = stats.get("maintained_forks", 40)
    total_forks = stats.get("total_public_forks", maintained)
    archived_forks = max(0, total_forks - maintained)
    fork_title = (
        f"Dependency governance: {maintained} independently maintained active forks "
        f"(+ {archived_forks} archived) &amp; hardened mirrors"
    )
    return [  # (file, nav label, one-line description used by the pager, title tooltip)
        ("index.html", "Home", "What Dark Gravity is, what works today", None),
        ("start-here/index.html", "Start Here", "Unified ecosystem entry portal for engineers &amp; auditors", "5-minute onboarding across repos, RQs, metrics & MCP"),
        ("ai-agents/index.html", "AI Agents", "Machine-readable Auditor Pack, KG, Manifest &amp; Rust MCP", "Quick-entry portal for external AI coding agents"),
        ("evidence.html", "Evidence &amp; Audit", "Verifiable claims, SHA-256 digests, and reproduction commands", "Assurance cards, SHA-256 hashes, and independent verification boundaries"),
        ("architecture.html", "Architecture", "How the system is built and where it runs", None),
        ("reference-architecture/index.html", "Reference Architecture", "Sanitized Zero Trust and FluxCD control-plane reference", None),
        ("lifecycle.html", "Lifecycle", "How one mission goes from issue to pull request", "Mission flow: from issue to human-reviewed PR"),
        ("fork-policy.html", "Fork policy", "Why the lab forks open-source projects", fork_title),
        ("metrics.html", "Metrics", "Permanent 13-KPI dashboard across 4 factory domains", "Development, Quality, Security &amp; Agents KPIs"),
        ("notebooks.html", "Lab notebook", "Experiments, failures and lessons", None),
    ]


COMPAT_PAGES: list[str] = []

LOGO = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'aria-hidden="true"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>'
)


def rel_prefix(cur: str) -> str:
    depth = len(pathlib.PurePosixPath(cur).parts) - 1
    return "../" * depth


def header(cur: str, pages: list[tuple[str, str, str, str | None]]) -> str:
    prefix = rel_prefix(cur)
    lines = []
    for f, l, _, t in pages:
        cur_attr = ' aria-current="page"' if f == cur else ""
        title_attr = f' title="{t}"' if t else ""
        lines.append(f'          <li><a href="{prefix}{f}" class="nav-link"{cur_attr}{title_attr}>{l}</a></li>')
    lines.append('          <li><a href="https://github.com/lgcorzo" class="nav-link" title="GitHub profile and ecosystem overview (@lgcorzo)">GitHub Overview</a></li>')
    items = "\n".join(lines)
    return f'''
  <header class="site-header">
    <div class="container">
      <nav class="site-nav" aria-label="Main">
        <a href="{prefix}index.html" class="site-brand">{LOGO}<span>Dark Gravity Lab</span></a>
        <ul class="nav-menu">
{items}
        </ul>
      </nav>
    </div>
  </header>
  '''


def footer(
    cur: str,
    pages: list[tuple[str, str, str, str | None]],
    canonical: dict,
) -> str:
    prefix = rel_prefix(cur)
    src = canonical.get("source_repository", {})
    src_repo = src.get("repository", "lgcorzo/rust_CACD_autonomous_factory")
    release_tag = src.get("release_tag", "v0.3.7")
    links = "\n".join(f'            <li><a href="{prefix}{f}">{l}</a></li>' for f, l, _, _ in pages)
    return f'''
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-col">
          <p class="footer-title">About this site</p>
          <p>A public engineering notebook. Every claim carries a status tag;
          see <a href="{prefix}index.html#status-tags">what the tags mean</a> and the
          <a href="{prefix}index.html#glossary">glossary</a>.</p>
        </div>
        <div class="footer-col">
          <p class="footer-title">Pages</p>
          <ul class="footer-links">
{links}
          </ul>
        </div>
        <div class="footer-col">
          <p class="footer-title">Sources</p>
          <ul class="footer-links">
            <li><a href="https://github.com/lgcorzo/rust_CACD_autonomous_factory">Main repository</a></li>
            <li><a href="https://github.com/lgcorzo/rust_CACD_autonomous_factory/tree/main/evidence">Evidence folder</a></li>
            <li><a href="https://github.com/lgcorzo">All public repositories</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>Site content: MIT License. Original repositories: Apache-2.0 or MIT (see each repo's LICENSE). Forked/derived repositories: respective upstream licenses.</span>
        <span>Version: <a href="https://github.com/{src_repo}/releases/tag/{release_tag}">{release_tag}</a></span>
      </div>
    </div>
  </footer>
  '''


def pager(cur: str, pages: list[tuple[str, str, str, str | None]]) -> str:
    prefix = rel_prefix(cur)
    page_files = [f for f, _, _, _ in pages]
    if cur not in page_files:
        f, l, d, _ = pages[1]
        return (
            '\n      <nav class="pager" aria-label="Reading order">\n        '
            f'<a class="next" href="{prefix}{f}" rel="next"><small>Canonical Portal &rarr;</small><strong>{l}</strong><br><span class="note">{d}</span></a>'
            "\n      </nav>\n      "
        )
    i = page_files.index(cur)
    out = []
    if i > 0:
        f, l, d, _ = pages[i - 1]
        out.append(f'<a class="prev" href="{prefix}{f}" rel="prev"><small>&larr; Previous</small><strong>{l}</strong><br><span class="note">{d}</span></a>')
    if i < len(pages) - 1:
        f, l, d, _ = pages[i + 1]
        out.append(f'<a class="next" href="{prefix}{f}" rel="next"><small>Next &rarr;</small><strong>{l}</strong><br><span class="note">{d}</span></a>')
    return '\n      <nav class="pager" aria-label="Reading order">\n        ' + "\n        ".join(out) + '\n      </nav>\n      '


def sub(text: str, tag: str, body: str) -> str:
    pat = re.compile(rf"(<!--SHELL:{tag}-->).*?(<!--/SHELL:{tag}-->)", re.S)
    if not pat.search(text):
        raise SystemExit(f"marker SHELL:{tag} missing")
    return pat.sub(lambda m: m.group(1) + body + m.group(2), text)


def main() -> int:
    check_only = "--check" in sys.argv
    canonical = load_canonical()
    pages = build_pages(canonical)
    targets = [f for f, _, _, _ in pages] + [f for f in COMPAT_PAGES if (ROOT / f).is_file()]
    drifted: list[str] = []
    for f in targets:
        p = ROOT / f
        orig = p.read_text(encoding="utf-8")
        updated = sub(orig, "HEADER", header(f, pages))
        updated = sub(updated, "FOOTER", footer(f, pages, canonical))
        updated = sub(updated, "PAGER", pager(f, pages))
        if updated != orig:
            if check_only:
                drifted.append(f)
            else:
                p.write_text(updated, encoding="utf-8")
                print("synced", f)

    if check_only:
        if drifted:
            print(
                f"ERROR: Shell drift detected in {', '.join(drifted)}. Run python3 tools/sync_shell.py",
                file=sys.stderr,
            )
            return 1
        print(f"OK: All {len(targets)} shell-managed HTML pages are in sync.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
