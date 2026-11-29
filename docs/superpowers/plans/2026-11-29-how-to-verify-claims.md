# How to Verify Claims Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a recruiter-facing, auditable verification section to the public homepage.

**Architecture:** Extend `index.html` with a semantic 10-row table in the existing page container. Add one focused pytest assertion to `tests/test_public_claims.py`; no JavaScript or build-time dependencies are needed.

**Tech Stack:** HTML5, existing `assets/site.css`, pytest.

**Spec:** Approved design from the 2026-11-29 conversation: 10 claims, 2-3 exact repository/path/command or URL checks per claim, public evidence only.

## Global Constraints

- Never push directly to `main`; work stays on `feat/how-to-verify-claims`.
- Preserve the public DOC-011 boundary: no private repository names, workstation paths, secrets, or internal endpoints.
- Reuse only claims already classified in `PUBLIC_CLAIMS_AUDIT.md`, `FACT_LIST.md`, or `index.html`.
- Keep the implementation static and accessible.

## Review Focus

- Public accuracy: every linked path and command must resolve to public evidence or a public repository.
- Claim count: the section must contain exactly 10 audit rows.
- Auditability: every row must include at least two concrete verification methods.
- Table accessibility: use `<table>`, `<thead>`, `<tbody>`, `<th scope="col">`, and the existing `.table-container` wrapper.
- Navigation: update the homepage table of contents so the section is discoverable.

---

### Task 1: Add the homepage verification contract test

**Files:**
- Modify: `tests/test_public_claims.py`

- [ ] **Step 1: Add assertions for the section, row count, and verification methods**

```python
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
        assert "github.com/lgcorzo/" in row or "lgcorzo.github.io/" in row
```

- [ ] **Step 2: Run the test and confirm it fails before implementation**

Run: `python3 -m pytest -q tests/test_public_claims.py::test_homepage_has_how_to_verify_claims_table`

Expected: FAIL because `id="how-to-verify-claims"` is absent.

### Task 2: Add the verification table to the homepage

**Files:**
- Modify: `index.html`

- [ ] **Step 1: Add a table of contents entry after the status-tag entry**

Add:

```html
<li><a href="#how-to-verify-claims">How to verify these claims</a></li>
```

- [ ] **Step 2: Add exactly 10 verification rows after the `status-tags` section**

Each `<tr>` must have `data-verification-row="true"` and each row must contain at least two elements with `class="verification-method"`.

Use public repositories and exact public paths/commands. At minimum, cover:
1. The 64-public-repository count.
2. The 42 maintained forks.
3. The 5-crate Rust workspace.
4. The 5-step Hatchet mission pipeline.
5. gVisor sandbox isolation.
6. Memory credential zeroization.
7. FinOps budget controls.
8. Human-in-the-loop merge governance.
9. Ed25519 NHI and W3C VC evidence.
10. Public auditor-pack and release provenance.

- [ ] **Step 3: Run the focused pytest test**

Run: `python3 -m pytest -q tests/test_public_claims.py::test_homepage_has_how_to_verify_claims_table`

Expected: PASS with exactly 10 rows and at least two verification methods per row.

### Task 3: Run repository verification

**Files:**
- Verify: `index.html`, `tests/test_public_claims.py`

- [ ] **Step 1: Check public claims**

Run: `python3 scripts/check_public_claims.py`

Expected: exit code 0.

- [ ] **Step 2: Verify ecosystem knowledge**

Run: `python3 scripts/verify_ecosystem_knowledge.py --public-only`

Expected: exit code 0.

- [ ] **Step 3: Run the test suite**

Run: `pytest -q tests/`

Expected: all tests pass.

- [ ] **Step 4: Review the final diff**

Run: `git --no-pager diff --stat && git --no-pager diff -- index.html tests/test_public_claims.py`

Expected: only the requested homepage and test changes, with no private or workstation references.
