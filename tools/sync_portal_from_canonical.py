#!/usr/bin/env python3
"""Synchronize public portal pages and Auditor Pack from canonical SSOT files.

Reads data/canonical-claims.json and data/evidence-manifest.json and deterministically
updates marker-bounded regions in:
  - index.html (STATUS_LINE, CAPABILITIES, INVENTORY)
  - evidence.html (EVIDENCE_CARDS)
  - docs/auditor/{executive-summary,architecture,research,metrics,ecosystem}.md (as_of_date)

Run with --check in CI to fail on any drift.
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
MANIFEST_PATH = REPO_ROOT / "data" / "evidence-manifest.json"
INDEX_PATH = REPO_ROOT / "index.html"
EVIDENCE_PATH = REPO_ROOT / "evidence.html"
AUDITOR_FILES = [
    REPO_ROOT / "docs" / "auditor" / f"{name}.md"
    for name in ("executive-summary", "architecture", "research", "metrics", "ecosystem")
]

LEVEL_LABELS = {
    "designed": ("status-designed", "Designed"),
    "implemented": ("status-implemented", "Implemented"),
    "ci_tested": ("status-ci-tested", "CI tested"),
    "live_observed": ("status-live-observed", "Live observed"),
    "independently_verified": ("status-independently-verified", "Independently verified"),
}


def replace_marker_block(text: str, name: str, replacement: str) -> str:
    start_tag = f"<!--CANONICAL:{name}-->"
    end_tag = f"<!--/CANONICAL:{name}-->"
    pattern = re.compile(
        re.escape(start_tag) + r".*?" + re.escape(end_tag),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise ValueError(f"Missing marker pair {start_tag} ... {end_tag}")
    new_block = f"{start_tag}\n{replacement}\n{end_tag}"
    return pattern.sub(lambda _m: new_block, text, count=1)


def render_status_line(canonical: dict) -> str:
    as_of = html.escape(canonical["as_of_date"])
    src = canonical["source_repository"]
    tag = html.escape(src["release_tag"])
    rel_short = html.escape(src["release_commit_sha"][:8])
    main_short = html.escape(src["commit_sha"][:8])
    repo = html.escape(src["repository"])
    return (
        '        <p class="status-line" style="margin-top: 1.25rem;">\n'
        f"          <strong>Honest status (checked {as_of}):</strong> Experimental system &middot; Personal research lab &middot; "
        "No third-party certification (EU AI Act, SOC 2 or other) is claimed. Latest release is "
        f'<a href="https://github.com/{repo}/releases/tag/{tag}"><code>{tag}</code></a> '
        f"(tag commit <code>{rel_short}</code>); active <code>main</code> is at <code>{main_short}</code>. "
        "The <strong>5-phase durable mission pipeline</strong> has executed end-to-end on the lab cluster, "
        "while multi-node chaos drills and soak tests remain <code>Designed</code>.\n"
        "        </p>"
    )


def render_capabilities(canonical: dict, manifest: dict) -> str:
    as_of = html.escape(canonical["as_of_date"])
    src = canonical["source_repository"]
    tag = html.escape(src["release_tag"])
    rel_short = html.escape(src["release_commit_sha"][:8])
    main_short = html.escape(src["commit_sha"][:8])
    repo = html.escape(src["repository"])
    profiles = canonical["sandbox_profiles"]
    micro = profiles["micro_sandbox"]
    comp = profiles["compilation_sandbox"]
    micro_str = f"<code>{html.escape(micro['memory_limit'])}</code>/<code>{html.escape(micro['cpu_limit'])}</code> micro-sandbox"
    comp_str = f"<code>{html.escape(comp['memory_limit'])}</code>/<code>{html.escape(comp['cpu_limit'])}</code> compilation-sandbox"

    records = {rec["id"]: rec for rec in manifest["records"]}
    rows = [
        (
            "Rust 5-crate workspace &amp; quality gates",
            '<span class="status-tag status-ci-tested">CI tested</span>',
            "5-crate onion workspace (<code>factory-core</code>, <code>factory-application</code>, <code>factory-infrastructure</code>, <code>factory-mcp-server</code>, <code>factory-cli</code>) on Rust Edition 2024. <a href=\"evidence.html#DG-EXEC-001\"><code>DG-EXEC-001</code></a>",
        ),
        (
            "5-phase durable mission pipeline",
            '<span class="status-tag status-live-observed">Live observed</span>',
            "Hatchet coordinates <code>rustant-plan</code>, <code>zeroclaw-execute</code>, <code>zeroclaw-validate</code>, <code>rustant-review</code>, and <code>factory-deliver</code> after Kafka ingestion. <a href=\"evidence.html#DG-EXEC-001\"><code>DG-EXEC-001</code></a>",
        ),
        (
            "gVisor sandbox isolation (FR-008 / CTRL-02)",
            '<span class="status-tag {sec_cls}">{sec_label}</span>'.format(
                sec_cls=LEVEL_LABELS[records["DG-SEC-001"]["level"]][0],
                sec_label=LEVEL_LABELS[records["DG-SEC-001"]["level"]][1],
            ),
            f"<code>RuntimeClass=gvisor</code> (<code>runsc</code>), <code>PodSecurity=restricted</code>, dual resource profiles ({micro_str} and {comp_str} baseline; <code>4Gi</code>/<code>2000m</code> &amp; <code>8Gi</code>/<code>4000m</code> Spec 013), and ValidatingAdmissionPolicy bounds (remains <code>TESTED</code> pending <code>AUD-010</code>). <a href=\"evidence.html#DG-SEC-001\"><code>DG-SEC-001</code></a>",
        ),
        (
            "Adversarial SAST &amp; webhook hardening",
            '<span class="status-tag status-ci-tested">CI tested</span>',
            "Held-out SAST diff scanner: <code>27/40</code> blocked (<code>67.50%</code> TPR, <code>0.00%</code> FPR on <code>20</code> benign); webhook <code>1 MiB</code> + UTF-8 bounds (Issue #827). <a href=\"evidence.html#DG-SEC-002\"><code>DG-SEC-002</code></a>",
        ),
        (
            "AgentWorkspace (ADR-008) &mdash; CRD, controller &amp; pod",
            '<span class="status-tag status-ci-tested">CI tested</span> <span class="status-tag status-live-observed">Live observed</span>',
            "CRD installed (<code>Live observed</code>), <code>WorkspaceController::reconcile</code> wired in <code>factory-cli</code> (<code>CI tested</code>, PR #877), and <code>factory-operator</code> running. <a href=\"evidence.html#DG-OP-001\"><code>DG-OP-001</code></a>",
        ),
        (
            "Read-only Rust <code>dark-gravity-mcp</code> &amp; KG",
            '<span class="status-tag status-ci-tested">CI tested</span>',
            f"6 read-only tools &amp; 8 <code>dark-gravity://</code> resources over triple-format Knowledge Graph (<code>&lt; 100 ms</code> p95). <a href=\"evidence.html#{html.escape(records['DG-MCP-001']['id'])}\"><code>DG-MCP-001</code></a>",
        ),
        (
            "Vertex 4 HITL &amp; FinOps guardrails",
            '<span class="status-tag status-implemented">Implemented</span>',
            "Manual PR merge enforced (Vertex 4); Vertices 1&ndash;3 and multi-node chaos/soak tests remain <code>Designed</code>. <a href=\"evidence.html#DG-GOV-001\"><code>DG-GOV-001</code></a>",
        ),
    ]

    row_html = "\n".join(
        f"              <tr>\n"
        f"                <td><strong>{cap}</strong></td>\n"
        f"                <td>{badge}</td>\n"
        f"                <td>{summary}</td>\n"
        f"              </tr>"
        for cap, badge, summary in rows
    )

    return (
        f"        <h2>What Works Today (Checked {as_of})</h2>\n"
        "        <p>\n"
        f'          Reconciled against release <a href="https://github.com/{repo}/releases/tag/{tag}"><code>{tag}</code></a> '
        f"(<code>{rel_short}</code>) and current <code>main</code> (<code>{main_short}</code>). "
        'Full SHA-256 cards live on <a href="evidence.html">Evidence &amp; Assurance</a>.\n'
        "        </p>\n"
        '        <div class="table-container">\n'
        "          <table>\n"
        "            <thead>\n"
        '              <tr><th scope="col">Capability</th><th scope="col">Level</th><th scope="col">Summary &amp; Evidence Card</th></tr>\n'
        "            </thead>\n"
        "            <tbody>\n"
        f"{row_html}\n"
        "            </tbody>\n"
        "          </table>\n"
        "        </div>"
    )


def render_inventory(canonical: dict) -> str:
    as_of = html.escape(canonical["as_of_date"])
    stats = canonical["repository_statistics"]
    total = stats["public_repositories_total"]
    active = stats["active_public_repositories"]
    archived = stats["archived_public_repositories"]
    non_forks = stats["original_repositories"]
    forks = stats["total_public_forks"]
    hist = stats["historical_portfolio_total_with_private_and_archived"]
    return (
        "        <p>\n"
        f"          The ecosystem comprises <strong>{total} public repositories</strong> on GitHub "
        f"(<strong>{non_forks} non-fork</strong> [original + derived mirrors] + <strong>{forks} forks</strong> = "
        f"<strong>{active} active</strong> + <strong>{archived} archived</strong>; "
        f"historical EXP-2026-011/012 audits also included {hist - total} private/archived repositories = {hist} total), "
        f"reconciled on <code>{as_of}</code>:\n"
        "        </p>"
    )


def render_evidence_cards(canonical: dict, manifest: dict) -> str:
    as_of = html.escape(canonical["as_of_date"])
    cards_html: list[str] = []
    for rec in manifest["records"]:
        rid = html.escape(rec["id"])
        title = html.escape(rec["title"])
        cls, label = LEVEL_LABELS[rec["level"]]
        claim = html.escape(rec["claim"])
        repo = html.escape(rec["source_repository"])
        commit = html.escape(rec["source_commit"])
        commit_short = html.escape(rec["source_commit"][:8])
        ev_url = html.escape(rec["evidence_artifact"])
        ev_label = html.escape(rec["evidence_artifact"].rstrip("/").split("/")[-1])
        ev_sha = html.escape(rec["sha256"])
        local_art = html.escape(rec["local_artifact"])
        local_sha = html.escape(rec["local_sha256"])
        cmd = html.escape(rec["reproduce_command"])
        scope = html.escape(rec["verification_scope"])
        checked = html.escape(rec["last_checked"][:10])
        limits = html.escape(rec["limitations"])

        cards_html.append(
            f'          <article class="card" id="{rid}">\n'
            f"            <h3><code>{rid}</code> &mdash; {title}</h3>\n"
            f'            <p><span class="status-tag {cls}">{label}</span></p>\n'
            f"            <p><strong>Claim:</strong> {claim}</p>\n"
            "            <ul>\n"
            f'              <li><strong>Source commit:</strong> <a href="https://github.com/{repo}/commit/{commit}" rel="noopener noreferrer" target="_blank"><code>{commit_short}</code></a> (<code>{repo}</code>)</li>\n'
            f'              <li><strong>Immutable evidence:</strong> <a href="{ev_url}" rel="noopener noreferrer" target="_blank"><code>{ev_label}</code></a></li>\n'
            f'              <li><strong>Evidence SHA-256:</strong> <code title="{ev_sha}">{ev_sha[:16]}&hellip;</code> (<code>{ev_label}</code>)</li>\n'
            f'              <li><strong>Local snapshot SHA-256:</strong> <code title="{local_sha}">{local_sha[:16]}&hellip;</code> (<code>{local_art}</code>)</li>\n'
            f"              <li><strong>Reproduce:</strong> <code>{cmd}</code></li>\n"
            f"              <li><strong>Verification:</strong> {scope} &bull; <strong>Last checked:</strong> <code>{checked}</code></li>\n"
            f"              <li><strong>Limitations:</strong> {limits}</li>\n"
            "            </ul>\n"
            "          </article>"
        )

    joined = "\n\n".join(cards_html)
    return (
        f"        <h2>Verifiable Capability Cards (Checked {as_of})</h2>\n"
        '        <div class="grid-2">\n'
        f"{joined}\n"
        "        </div>"
    )


def sync_auditor_frontmatter(text: str, as_of_date: str) -> str:
    return re.sub(
        r'(?m)^as_of_date:\s*"[^"]*"',
        f'as_of_date: "{as_of_date}"',
        text,
        count=1,
    )


def main() -> int:
    check_only = "--check" in sys.argv
    canonical = json.loads(CANONICAL_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    as_of_date = canonical["as_of_date"]

    updates: dict[pathlib.Path, str] = {}

    index_orig = INDEX_PATH.read_text(encoding="utf-8")
    index_new = replace_marker_block(index_orig, "STATUS_LINE", render_status_line(canonical))
    index_new = replace_marker_block(index_new, "CAPABILITIES", render_capabilities(canonical, manifest))
    index_new = replace_marker_block(index_new, "INVENTORY", render_inventory(canonical))
    updates[INDEX_PATH] = index_new

    ev_orig = EVIDENCE_PATH.read_text(encoding="utf-8")
    ev_new = replace_marker_block(ev_orig, "EVIDENCE_CARDS", render_evidence_cards(canonical, manifest))
    updates[EVIDENCE_PATH] = ev_new

    for doc_path in AUDITOR_FILES:
        doc_orig = doc_path.read_text(encoding="utf-8")
        updates[doc_path] = sync_auditor_frontmatter(doc_orig, as_of_date)

    drifted: list[str] = []
    for path, new_text in updates.items():
        orig_text = path.read_text(encoding="utf-8")
        if orig_text != new_text:
            if check_only:
                drifted.append(str(path.relative_to(REPO_ROOT)))
            else:
                path.write_text(new_text, encoding="utf-8")
                print(f"Updated {path.relative_to(REPO_ROOT)}")

    if check_only:
        if drifted:
            print(
                f"ERROR: SSOT drift detected in {', '.join(drifted)}. Run python3 tools/sync_portal_from_canonical.py",
                file=sys.stderr,
            )
            return 1
        print(f"OK: Portal pages and {len(AUDITOR_FILES)} Auditor Pack files match canonical SSOT ({as_of_date}).")
        return 0

    if not drifted:
        print("OK: All SSOT-managed files already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
