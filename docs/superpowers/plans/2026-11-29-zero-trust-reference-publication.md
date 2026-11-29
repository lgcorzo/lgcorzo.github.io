# Zero Trust Reference Architecture Publication Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish the sanitized Zero Trust and FluxCD reference architecture as a canonical English markdown source, a static `/reference-architecture/` portal page, an MCP read-only resource, and R2R knowledge content.

**Architecture:** Keep `docs/zero-trust-network.md` as the canonical source. Render the static HTML page from that source using the existing site shell, expose the same file through `dark-gravity-mcp`, and register the same canonical URL/document in the R2R knowledge sync manifest.

**Tech Stack:** Markdown, existing vanilla HTML/CSS/ES2022 shell, Rust 2024 `rmcp`, Python RAG sync tooling, pytest, and cargo tests.

**Spec:** User-provided publication requirements in the current conversation.

## Global Constraints

- Maintain one canonical English source at `docs/zero-trust-network.md`; do not introduce a second independent copy of the architecture content.
- Publish the web page at `https://lgcorzo.github.io/reference-architecture/`.
- Add publication date `2026-11-29` and public document version `v1.0.0` to the canonical source and rendered page.
- Keep the sanitization notice prominent: live infrastructure definitions, secrets, environment-specific values, private topology details, and private repository names remain outside the public repository.
- Preserve strict read-only MCP behavior; expose no mutation tools or privileged infrastructure access.
- Add links from the README, Start Here portal, Architecture page, and canonical architecture document.
- Use the existing `DARK_GRAVITY_DATA_DIR`/HTTPS source behavior rather than duplicating document loading logic.
- Keep the MCP URI under the established `dark-gravity://` namespace.

## Review Focus

- Sanitized publication must not introduce private endpoints, workstation paths, secrets, or private repository names. Owned by `Task 1` and enforced by `verify_ecosystem_knowledge.py --public-only`.
- MCP resource metadata must identify the resource as the public sanitized reference; owned by `Task 3` and pinned by a resources/list assertion.
- RAG sync must ingest the canonical markdown, not the rendered HTML duplicate. Owned by `Task 4` and pinned by a manifest assertion.
- Static page links must resolve under `reference-architecture/index.html` and remain DOC-011-clean. Owned by `Task 2` and pinned by pytest/link checks.
- Canonical source and MCP/RAG records must agree on the same relative path and URI. Owned by `Tasks 1, 3, and 4` and pinned by cross-file assertions.

---

### Task 1: Canonicalize the public reference document

**Files:**
- Modify: `docs/zero-trust-network.md`
- Test: `scripts/verify_ecosystem_knowledge.py`

**Interfaces:**
- Consumes: The attached sanitized architecture text.
- Produces: One canonical English Markdown file with public publication metadata and a sanitization notice.

- [ ] **Step 1: Add publication metadata immediately below the title**

Add `**Public version:** v1.0.0 · **Published:** 2026-11-29`.

- [ ] **Step 2: Strengthen the existing notice**

Keep the existing public-reference statement and ensure the text explicitly says that live infrastructure definitions, secrets, environment-specific values, private endpoints, and private repository names remain in the private control plane.

- [ ] **Step 3: Verify the public boundary**

Run: `python3 scripts/verify_ecosystem_knowledge.py --public-only`

Expected: pass with `0` drift or `DOC-011` errors.

### Task 2: Publish the `/reference-architecture/` HTML page

**Files:**
- Create: `reference-architecture/index.html`
- Modify: `README.md`
- Modify: `index.html`
- Modify: `start-here/index.html`
- Modify: `architecture.html`
- Modify: `tools/sync_shell.py`

**Interfaces:**
- Consumes: `docs/zero-trust-network.md`.
- Produces: A complete static page at `/reference-architecture/` and discoverable links from the four public entry points.

- [ ] **Step 1: Write a failing link test**

In `tests/test_public_claims.py`, add assertions that `reference-architecture/index.html` exists and contains links to `../docs/zero-trust-network.md`, `v1.0.0`, `2026-11-29`, and the public sanitized notice.

- [ ] **Step 2: Run the test and confirm it fails**

Run: `pytest -q tests/test_public_claims.py`

Expected: FAIL because `reference-architecture/index.html` is absent or missing metadata.

- [ ] **Step 3: Create the static reference page**

Create `reference-architecture/index.html` using the existing site header/footer markers and render the canonical Markdown content into equivalent HTML sections/tables/Mermaid diagrams.

- [ ] **Step 4: Add portal links**

Add a `Reference Architecture` link to the README architecture deep-dive section, the home site-map, the Start Here Architecture Overview card, and `architecture.html`.

- [ ] **Step 5: Add the page to shell synchronization**

If `reference-architecture/index.html` should participate in header/footer synchronization, add `reference-architecture/index.html` to `PAGES` in `tools/sync_shell.py` and provide a pager label/description. Otherwise keep it as a compatible subdirectory and rely on marker synchronization without navigation sequencing.

- [ ] **Step 6: Run shell sync and link tests**

Run: `python3 tools/sync_shell.py && pytest -q tests/test_public_claims.py`

Expected: shell sync succeeds and the new page/link assertions pass.

### Task 3: Expose the canonical document as a read-only MCP resource

**Files:**
- Modify: `dark-gravity-mcp/src/server.rs`
- Modify: `dark-gravity-mcp/README.md`
- Modify: `dark-gravity-mcp/tests/mcp_tools.rs`

**Interfaces:**
- Consumes: `docs/zero-trust-network.md` through `KnowledgeStore::read_text`.
- Produces: URI `dark-gravity://reference/zero-trust-network`, MIME type `text/markdown`, name `Zero Trust Network — OpenZiti & FluxCD Reference Architecture`, and public sanitized description.

- [ ] **Step 1: Add failing MCP metadata and read assertions**

Update `test_stdio_binary_initialize_list_and_call` to assert resources/list length `8`, find URI `dark-gravity://reference/zero-trust-network`, verify the description contains `public sanitized reference`, and read the URI to assert title, `v1.0.0`, and `2026-11-29`.

- [ ] **Step 2: Run the test and confirm it fails**

Run: `cargo test --manifest-path dark-gravity-mcp/Cargo.toml test_stdio_binary_initialize_list_and_call`

Expected: FAIL until resource metadata and/or assertions match the implementation.

- [ ] **Step 3: Make resource metadata explicit**

Replace the ambiguous four-field resource tuple with a five-field tuple containing URI, name, description, relative path, and MIME type. Set the new entry to description `Public sanitized reference architecture for the Dark Gravity Zero Trust network and FluxCD control plane; live infrastructure details remain private.` and relative path `docs/zero-trust-network.md`.

- [ ] **Step 4: Update MCP documentation**

Document the new URI and state that it serves the public sanitized version only.

- [ ] **Step 5: Run MCP tests**

Run: `cargo test --manifest-path dark-gravity-mcp/Cargo.toml`

Expected: all unit, integration, and doc tests pass.

### Task 4: Add the canonical reference to R2R RAG sync

**Files:**
- Modify: `tools/rag_pipeline/sync_knowledge_base.py`
- Test: `tests/test_rag_pipeline.py`

**Interfaces:**
- Consumes: `docs/zero-trust-network.md`.
- Produces: A public `architecture_doc` entry with canonical source key `architecture_doc:lgcorzo.github.io:docs/zero-trust-network.md`.

- [ ] **Step 1: Add a failing manifest assertion**

Assert `collect_documents(..., dry_run?)` or `collect_documents` manifest construction includes tuple key `architecture_doc:lgcorzo.github.io:docs/zero-trust-network.md`, category `architecture_doc`, visibility `public`, and relative path `docs/zero-trust-network.md`.

- [ ] **Step 2: Run the test and confirm it fails**

Run: `pytest -q tests/test_rag_pipeline.py::test_collect_covers_all_8_categories_and_doc011`

Expected: FAIL because the canonical reference is not registered.

- [ ] **Step 3: Register the canonical markdown**

Add one manifest entry for `docs/zero-trust-network.md` under `architecture_doc`, public visibility. Do not add `reference-architecture/index.html` or MCP-specific copies to the RAG manifest.

- [ ] **Step 4: Verify collection in dry-run mode**

Run: `python3 tools/rag_pipeline/sync_knowledge_base.py --data-dir . --dry-run --state-file /tmp/dark-gravity-rag-sync.json`

Expected: the document appears in collection output as upserted/current without any live R2R mutation; the tool reports no private endpoint or private repository data.

### Task 5: Run repository verification and prepare the branch

**Files:**
- Modify: only files changed by Tasks 1-4.
- Test: all mandatory portal and MCP checks.

- [ ] **Step 1: Run public claims and knowledge verification**

Run: `python3 scripts/check_public_claims.py && python3 scripts/verify_ecosystem_knowledge.py --public-only`

Expected: public facts and DOC-011 checks pass.

- [ ] **Step 2: Run the portal suite**

Run: `python3 tools/sync_shell.py && pytest -q tests/`

Expected: shell synchronization succeeds and all 21+ tests pass.

- [ ] **Step 3: Run MCP tests**

Run: `cargo test --manifest-path dark-gravity-mcp/Cargo.toml`

Expected: all MCP tests pass.

- [ ] **Step 4: Review the final diff**

Run: `git --no-pager diff --stat && git --no-pager diff --check && git --no-pager status --short --branch`

Expected: no whitespace errors, only intended files changed, and branch is `feat/add-zero-trust-reference-architecture`.

- [ ] **Step 5: Commit with the repository-required trailer**

Run: `git add docs/zero-trust-network.md reference-architecture/index.html README.md index.html start-here/index.html architecture.html tools/sync_shell.py dark-gravity-mcp/src/server.rs dark-gravity-mcp/README.md dark-gravity-mcp/tests/mcp_tools.rs tools/rag_pipeline/sync_knowledge_base.py tests/ && git diff --cached --check && git commit -m "docs: publish sanitized zero trust reference architecture" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"`

Expected: a single focused commit exists on the feature branch.
