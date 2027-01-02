#!/usr/bin/env python3
"""Deterministic fleet documentation synchronizer for Dark Gravity & Sovereign Storage repos.

Reads data/canonical-claims.json from lgcorzo.github.io as the single source of truth
and applies idempotent, DOC-011-safe normalizations across spoke repositories:

  1. Replace duplicated "38 Repositories" catalog tables in README.md with a
     marker-bounded canonical pointer block (<!--DG:ECOSYSTEM-POINTER-->).
     Only the heading, brief intro prose, and contiguous Markdown table are
     replaced; surrounding prose, Mermaid/ASCII diagrams, and subsections are preserved.
  2. Strip obsolete "V7.2 / V7.3" version branding from README.md.
  3. Reconcile stale portfolio counts (66/64/42) and Kafka topic (mission-ingestion)
     inside spoke DARK_GRAVITY_MANIFEST.md (enforcing < 1,200 token budget).
  4. Reconcile stale Kafka topic (mission-ingestion) inside spoke AGENTS.md and
     REPOSITORIES.md while preserving marker blocks.

Default mode is --check (read-only; exits 1 on drift or DOC-011 errors).
Use --apply to write changes deterministically.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CANONICAL_PATH = REPO_ROOT / "data" / "canonical-claims.json"
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from verify_ecosystem_knowledge import detect_doc011_leaks, estimate_tokens  # noqa: E402

POINTER_START = "<!--DG:ECOSYSTEM-POINTER-->"
POINTER_END = "<!--/DG:ECOSYSTEM-POINTER-->"
POINTER_BLOCK_RE = re.compile(
    re.escape(POINTER_START) + r".*?" + re.escape(POINTER_END),
    re.DOTALL,
)

# Strictly excluded repositories (frozen/archived/private)
ALWAYS_EXCLUDED = {
    "kes",
    "devops_job_shop_scheduling",
    "gitops_internal_lgcorzo",
    "Jules_remediator",
    "la_consulta_de_marta",
    "vscode_developer",
    "gpu-unlock",
    "Microk8s_lgcorzo",
    "dark-gravity-portfolio-audit",
}

CATALOG_HEADING_RE = re.compile(
    r"^#{2,3}\s+(?:🏛️\s*)?(?:\d+\.\s*)?"
    r"(?:"
    r"38-Repo\s+Sovereign\s+Ecosystem"
    r"|Sovereign\s+(?:MinIO\s+)?Ecosystem"
    r"(?:\s+(?:Architecture\s*&\s*Repositories|Repositories|Component\s+Map)|:\s*Maintained\s+Repositories[^\n]*)?"
    r"(?:\s*\(38\s+Repositories\))?"
    r")\s*$"
)

INLINE_38_REPLACEMENTS = [
    (
        re.compile(r"\ball\s+38\s+repositories\s+in\s+the\s+`@lgcorzo`\s+[Ss]overeign(?:\s+[Mm]inIO)?\s+[Ee]cosystem\b"),
        "the `@lgcorzo` Sovereign Storage & Dark Gravity ecosystem",
    ),
    (
        re.compile(r"\ball\s+38\s+repositories\s+in\s+the\s+Sovereign\s+MinIO\s+Ecosystem\s+under\s+`@lgcorzo`"),
        "the `@lgcorzo` Sovereign Storage & Dark Gravity ecosystem",
    ),
    (
        re.compile(r"\ball\s+38\s+repositories\s+in\s+`@lgcorzo`"),
        "the `@lgcorzo` Sovereign Storage & Dark Gravity ecosystem",
    ),
    (
        re.compile(r"\ba\s+suite\s+of\s+38\s+interconnected(?:,\s+high-performance)?\s+repositories\b"),
        "a maintained sovereign storage and Dark Gravity repository ecosystem",
    ),
    (
        re.compile(r"\(38\s+interconnected\s+repositories\s+maintained\s+under\s+`@lgcorzo`\)"),
        "(part of the `@lgcorzo` Sovereign Storage & Dark Gravity ecosystem)",
    ),
    (
        re.compile(r"\ball\s+38\s+repositories\s+are\s+managed\b"),
        "the repositories in this ecosystem are managed",
    ),
]

V7_PATTERNS = [
    re.compile(r"\s*\(`V7\.2\s*/\s*V7\.3`\)"),
    re.compile(r"\s*\(V7\.2\s*/\s*V7\.3\)"),
    re.compile(r"\s*`V7\.2\s*/\s*V7\.3`"),
    re.compile(r"\s*V7\.2/V7\.3"),
]


def load_canonical(path: pathlib.Path = CANONICAL_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def render_ecosystem_pointer(canonical: dict[str, Any]) -> str:
    stats = canonical["repository_statistics"]
    pub = stats["public_repositories_total"]
    active = stats["active_public_repositories"]
    archived = stats["archived_public_repositories"]
    non_fork = stats["original_repositories"]
    forks = stats["total_public_forks"]
    return "\n".join(
        [
            POINTER_START,
            "## Dark Gravity & Sovereign Storage Ecosystem",
            "",
            (
                "This repository is an actively maintained component of the "
                "**@lgcorzo Sovereign Storage & Dark Gravity Portfolio** "
                f"(`{pub}` public repositories: `{active}` active + `{archived}` archived; "
                f"`{non_fork}` non-fork + `{forks}` forks, with `lgcorzo/kes` archived `FROZEN_READONLY`)."
            ),
            "",
            (
                "Rather than duplicating the full multi-repository catalog inside each fork, "
                "the canonical, CI-verified repository map and fork governance policy are maintained in one place:"
            ),
            "- **Canonical Repository Map**: <https://lgcorzo.github.io/REPOSITORIES.md>",
            "- **Fork Governance & Policy**: <https://lgcorzo.github.io/fork-policy.html>",
            "- **Unified Ecosystem Portal**: <https://lgcorzo.github.io/start-here/>",
            POINTER_END,
        ]
    )


def replace_catalog_table(text: str, pointer_block: str) -> tuple[str, bool, list[str]]:
    actions: list[str] = []

    if POINTER_BLOCK_RE.search(text):
        updated = POINTER_BLOCK_RE.sub(lambda _m: pointer_block, text, count=1)
        if updated != text:
            actions.append("updated_ecosystem_pointer")
            return updated, True, actions
        return text, False, actions

    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        stripped = line.rstrip("\r\n")
        if not CATALOG_HEADING_RE.match(stripped):
            continue

        # Scan past optional blank lines and up to 4 brief intro prose lines to reach the table
        j = i + 1
        prose_seen = 0
        table_start = None
        while j < len(lines):
            s = lines[j].strip()
            if not s:
                j += 1
                continue
            if s.startswith("|"):
                table_start = j
                break
            if s.startswith(("#", "```", "---", "===")) or prose_seen >= 4:
                break
            prose_seen += 1
            j += 1

        if table_start is None:
            continue

        # Consume contiguous Markdown table rows only (preserve subsections, diagrams, Setext headings)
        table_end = table_start
        while table_end < len(lines) and lines[table_end].lstrip().startswith("|"):
            table_end += 1

        table_text = "".join(lines[table_start:table_end])
        table_rows = table_end - table_start
        lower_table = table_text.lower()
        lower_heading = stripped.lower()
        has_ref = "minio" in lower_table or "lgcorzo" in lower_table
        is_catalog = ("38" in lower_heading or "38" in "".join(lines[i:table_start]) or table_rows >= 5)
        if not (has_ref and is_catalog):
            continue

        newline = "\r\n" if line.endswith("\r\n") else "\n"
        block = pointer_block.replace("\n", newline) + newline
        new_lines = lines[:i] + [block] + lines[table_end:]
        updated = "".join(new_lines)
        actions.append("replaced_38_table")
        return updated, True, actions

    return text, False, actions


def transform_readme(text: str, canonical: dict[str, Any]) -> tuple[str, list[str]]:
    actions: list[str] = []
    updated = text
    pointer = render_ecosystem_pointer(canonical)
    had_38_or_sovereign = bool(
        re.search(r"38\s+Repositor|Sovereign\s+MinIO\s+Ecosystem|all\s+38\s+repositories|<!--DG:ECOSYSTEM-POINTER-->", text, re.I)
    )

    updated, replaced, tbl_actions = replace_catalog_table(updated, pointer)
    actions.extend(tbl_actions)

    if had_38_or_sovereign:
        for pat, repl in INLINE_38_REPLACEMENTS:
            new_text = pat.sub(repl, updated)
            if new_text != updated:
                updated = new_text
                if "normalized_inline_38" not in actions:
                    actions.append("normalized_inline_38")

    for pat in V7_PATTERNS:
        new_text = pat.sub("", updated)
        if new_text != updated:
            updated = new_text
            if "stripped_v7_version" not in actions:
                actions.append("stripped_v7_version")

    return updated, actions


def transform_manifest(text: str, canonical: dict[str, Any]) -> tuple[str, list[str]]:
    stats = canonical["repository_statistics"]
    pub = stats["public_repositories_total"]
    active = stats["active_public_repositories"]
    archived = stats["archived_public_repositories"]
    non_fork = stats["original_repositories"]
    forks = stats["total_public_forks"]
    actions: list[str] = []
    updated = text

    if "mission-ingestion" in updated:
        updated = updated.replace("mission-ingestion", "mission-input")
        actions.append("fixed_kafka_topic")

    replacements = [
        (
            re.compile(r"\*\*66 public repositories\*\*\s*\(`64` active \+ `2` archived\)"),
            f"**{pub} public repositories** (`{active}` active + `{archived}` archived)",
        ),
        (
            re.compile(r"`66` public repositories\s*\(`64` active \+ `2` archived\)"),
            f"`{pub}` public repositories (`{active}` active + `{archived}` archived)",
        ),
        (
            re.compile(r"`64` public repos\s*=\s*`22` original \+ `42` maintained forks"),
            f"`{pub}` public repositories (`{active}` active + `{archived}` archived = `{non_fork}` non-fork + `{forks}` forks)",
        ),
        (
            re.compile(r"\b66 public repositories\b"),
            f"{pub} public repositories",
        ),
        (
            re.compile(r"`66` public repositories"),
            f"`{pub}` public repositories",
        ),
        (
            re.compile(r"`64` public repos\b"),
            f"`{pub}` public repositories",
        ),
        (
            re.compile(r"\(`64` active \+ `2` archived\)"),
            f"(`{active}` active + `{archived}` archived)",
        ),
        (
            re.compile(r"\b64 active \+ 2 archived\b"),
            f"{active} active + {archived} archived",
        ),
    ]
    for pat, repl in replacements:
        new_text = pat.sub(repl, updated)
        if new_text != updated:
            updated = new_text
            if "reconciled_manifest_counts" not in actions:
                actions.append("reconciled_manifest_counts")

    return updated, actions


def transform_context_doc(text: str) -> tuple[str, list[str]]:
    actions: list[str] = []
    updated = text
    if "mission-ingestion" in updated:
        updated = updated.replace("mission-ingestion", "mission-input")
        actions.append("fixed_kafka_topic")
    return updated, actions


def discover_repos(repo_paths: list[pathlib.Path], repos_root: pathlib.Path | None) -> list[pathlib.Path]:
    seen: dict[str, pathlib.Path] = {}
    for p in repo_paths:
        rp = p.resolve()
        if (rp / ".git").exists():
            seen[rp.name] = rp
    if repos_root is not None:
        root = repos_root.resolve()
        for base in (root, root / "Minio_project", root / "R2R_project"):
            if not base.is_dir():
                continue
            for child in sorted(base.iterdir()):
                if child.is_dir() and (child / ".git").exists() and child.name not in seen:
                    seen[child.name] = child
    return [seen[k] for k in sorted(seen)]


def process_repo(
    repo_dir: pathlib.Path,
    canonical: dict[str, Any],
    *,
    apply: bool,
    is_hub: bool,
) -> dict[str, Any]:
    name = repo_dir.name
    result: dict[str, Any] = {
        "repo": name,
        "path": str(repo_dir),
        "changed_files": [],
        "actions": {},
        "errors": [],
    }

    targets: list[tuple[str, Any]] = []
    if (repo_dir / "README.md").is_file():
        targets.append(("README.md", lambda t: transform_readme(t, canonical)))
    if not is_hub:
        if (repo_dir / "DARK_GRAVITY_MANIFEST.md").is_file():
            targets.append(("DARK_GRAVITY_MANIFEST.md", lambda t: transform_manifest(t, canonical)))
        for doc_name in ("AGENTS.md", "REPOSITORIES.md"):
            if (repo_dir / doc_name).is_file():
                targets.append((doc_name, transform_context_doc))

    for rel_name, fn in targets:
        file_path = repo_dir / rel_name
        orig = file_path.read_text(encoding="utf-8", errors="replace")
        updated, actions = fn(orig)
        if updated == orig:
            continue

        # Enforce full-file DOC-011 check on Dark Gravity-owned files and on
        # newly introduced lines in upstream-derived README.md files (so
        # pre-existing upstream CLI examples like /mnt/drive1 or 10.0.0.1 do
        # not block cleanup of duplicated catalogs).
        if rel_name == "README.md" and not is_hub:
            orig_lines = set(orig.splitlines())
            added_text = "\n".join(line for line in updated.splitlines() if line not in orig_lines)
            leaks = detect_doc011_leaks(added_text, f"{name}/{rel_name}") if added_text else []
        else:
            leaks = detect_doc011_leaks(updated, f"{name}/{rel_name}")
        if leaks:
            result["errors"].extend(leaks)
            continue

        if rel_name == "DARK_GRAVITY_MANIFEST.md":
            tokens = estimate_tokens(updated)
            if tokens >= 1200:
                result["errors"].append(f"{name}/{rel_name}: estimated {tokens} tokens >= 1200 limit")
                continue

        result["changed_files"].append(rel_name)
        result["actions"][rel_name] = actions
        if apply:
            file_path.write_text(updated, encoding="utf-8")

    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Dark Gravity fleet doc synchronizer.")
    parser.add_argument("--repo-path", type=pathlib.Path, action="append", default=[])
    parser.add_argument("--repos-root", type=pathlib.Path, default=None)
    parser.add_argument("--only", type=str, default="", help="Comma-separated repo names to include")
    parser.add_argument("--exclude", type=str, default="", help="Comma-separated repo names to exclude")
    parser.add_argument("--apply", action="store_true", help="Write changes to disk (default is --check)")
    parser.add_argument("--check", action="store_true", help="Read-only drift check (exits 1 on drift)")
    parser.add_argument("--json-report", type=pathlib.Path, default=None)
    args = parser.parse_args(argv)

    apply = bool(args.apply) and not bool(args.check)
    canonical = load_canonical()
    only_set = {x.strip() for x in args.only.split(",") if x.strip()}
    exclude_set = ALWAYS_EXCLUDED | {x.strip() for x in args.exclude.split(",") if x.strip()}

    repos = discover_repos(args.repo_path, args.repos_root)
    results: list[dict[str, Any]] = []
    skipped: list[str] = []
    errors_total = 0
    drifted_repos = 0

    for repo_dir in repos:
        if repo_dir.name in exclude_set:
            skipped.append(repo_dir.name)
            continue
        if only_set and repo_dir.name not in only_set:
            continue
        is_hub = repo_dir.name == "lgcorzo.github.io"
        res = process_repo(repo_dir, canonical, apply=apply, is_hub=is_hub)
        results.append(res)
        if res["errors"]:
            errors_total += len(res["errors"])
            for err in res["errors"]:
                print(f"ERROR: {err}", file=sys.stderr)
        if res["changed_files"]:
            drifted_repos += 1
            mode_label = "UPDATED" if apply else "DRIFT"
            print(f"[{mode_label}] {res['repo']}: {', '.join(res['changed_files'])} ({res['actions']})")

    summary = {
        "mode": "apply" if apply else "check",
        "as_of_date": canonical["as_of_date"],
        "scanned": len(results),
        "skipped": skipped,
        "drifted_or_updated": drifted_repos,
        "errors": errors_total,
        "results": results,
    }
    if args.json_report:
        args.json_report.parent.mkdir(parents=True, exist_ok=True)
        args.json_report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(
        f"fleet_doc_sync ({summary['mode']}): scanned={len(results)}, "
        f"drifted_or_updated={drifted_repos}, skipped={len(skipped)}, errors={errors_total}"
    )

    if errors_total:
        return 1
    if not apply and drifted_repos:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
