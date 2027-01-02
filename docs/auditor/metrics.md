---
title: "Dark Gravity AI Auditor Pack — Platform Metrics & Epistemic Status"
doc_role: "metrics"
schema_version: "1.0"
as_of_date: "2027-01-02"
verification_status: "mixed"
verified: "false"
visibility: "public"
canonical_sources:
  - "https://lgcorzo.github.io/data/metrics.json"
  - "https://lgcorzo.github.io/metrics.html"
  - "https://github.com/lgcorzo/rust_CACD_autonomous_factory/tree/main/evidence/records"
---

# Platform KPIs & Verified Baselines

Snapshot timestamp: `2026-12-28T18:54:00Z` (`rolling_30d_and_exp_2026_016_to_019`). All unmeasured aggregates are strictly marked **`UNMEASURED` (`baseline_pending`)** with `value: null`. **`FR-008` / `CTRL-02` remains labeled `TESTED` while `AUD-010` is open.**

## Development KPIs (`development`)

| Metric ID | KPI | Value | Unit | Status | Evidence & Notes |
|---|---|---|---|---|---|
| `development.lead_time_hours` | Lead Time for Changes | `0.3` | `hours` | `partial` | Measured across 64 active public repositories via GitHub REST API (historical 2026-11-05 to 2026-12-05 window; current portfolio: 63 public = 61 active + 2 archived): median 0.3 h (18 min) created_at -> merged_at across N=505 merged PRs. |
| `development.cycle_time_hours` | Cycle Time | `0.049` | `hours` | `partial` | Observed 2m57s (0.049 h) end-to-end 5-step Hatchet DAG run in Mission #476 (EXP-2026-013; target < 60 min). Scope N=1 single run; fleet rolling average pending. |
| `development.mttr_hours` | Mean Time to Recovery (MTTR) | `UNMEASURED` (`null`) | `hours` | `baseline_pending` | UNMEASURED (baseline_pending): Architecture target is < 45 s and Hatchet crash resume measured 8.4 s (EXP-2026-006); multi-incident rolling remediation MTTR pending. |
| `development.pr_merge_delivery_rate_per_week` | PR Merge / Delivery Rate | `117.8` | `merges_per_week` | `partial` | Measured across 64 active public repositories via GitHub REST API (historical 2026-11-05 to 2026-12-05 window; current portfolio: 63 public = 61 active + 2 archived): 505 merged PRs over 30 days (117.8 merges/week). Measures GitHub PR merges, not Kubernetes production deployments (production deployment frequency remains UNMEASURED). |

## Quality KPIs (`quality`)

| Metric ID | KPI | Value | Unit | Status | Evidence & Notes |
|---|---|---|---|---|---|
| `quality.defect_density_per_kloc` | Defect Density | `UNMEASURED` (`null`) | `per_kloc` | `baseline_pending` | UNMEASURED (baseline_pending): Requires normalized KLOC counters paired with CodeQL/linters across all 63 public repositories. |
| `quality.escaped_defects_count` | Escaped Defects | `UNMEASURED` (`null`) | `count` | `baseline_pending` | UNMEASURED (baseline_pending): Post-release regression/hotfix issue classification across factory targets pending multi-release tracking. |
| `quality.pr_acceptance_rate_pct` | PR Acceptance Rate | `96.4` | `percent` | `partial` | Measured across 64 active public repositories via GitHub REST API (historical 2026-11-05 to 2026-12-05 window; current portfolio: 63 public = 61 active + 2 archived): 505 merged / 524 closed PRs (96.4%; 19 closed-unmerged). |

## Security KPIs (`security`)

| Metric ID | KPI | Value | Unit | Status | Evidence & Notes |
|---|---|---|---|---|---|
| `security.vulnerabilities_found_count` | Vulnerabilities Found | `3369` | `count` | `partial` | Cluster Trivy snapshot post-remediation: 396 CRITICAL + 2,973 HIGH active findings (down from 429 CRITICAL + 3,660 HIGH). FR-008/CTRL-02 remains TESTED while AUD-010 is open (CTRL-04/05/07/08 runtime_verified). |
| `security.vulnerabilities_fixed_count` | Vulnerabilities Fixed | `720` | `count` | `partial` | Verified Trivy CRITICAL+HIGH vulnerabilities remediated (EXP-2026-012), alongside 9/11 audit findings (AUD-001..009) closed and 54.2 ns ZeroizeOnDrop memory wipe verified. FR-008/CTRL-02 kept TESTED pending AUD-010. |
| `security.mean_remediation_time_hours` | Mean Remediation Time | `337.9` | `hours` | `partial` | Measured across 64 active public repositories via GitHub REST API (historical 2026-11-05 to 2026-12-05 window; current portfolio: 63 public = 61 active + 2 archived): mean 337.9 h created_at -> fixed_at across N=260 fixed Dependabot alerts. |

## Agents KPIs (`agents`)

| Metric ID | KPI | Value | Unit | Status | Evidence & Notes |
|---|---|---|---|---|---|
| `agents.agent_success_rate_pct` | Agent Success Rate | `36.8` | `percent` | `partial` | Live observed on lab Kubernetes Hatchet OLAP (2026-11-06 to 2026-12-05): 42 COMPLETED / 114 terminal runs (36.8%; 72 FAILED, 1 stale RUNNING) for darkgravitymission-dev-lgcorzo. Combined 30d cluster Hatchet total: 523 runs (265 COMPLETED, 248 FAILED, 51.7% terminal), 395 DAGs, 1,437 tasks. |
| `agents.hitl_approval_rate_pct` | HITL Approval Rate | `96.8` | `percent` | `partial` | Measured across 64 active public repositories via GitHub REST API (historical 2026-11-05 to 2026-12-05 window; current portfolio: 63 public = 61 active + 2 archived): 391 merged / 404 closed automated/agent PRs (96.8%; 13 closed-unmerged) under Vertex 4 HITL. |
| `agents.autonomous_completion_rate_pct` | Autonomous Completion Rate | `37.4` | `percent` | `partial` | Live observed on lab Kubernetes Hatchet OLAP (2026-11-06 to 2026-12-05): 43 / 115 runs (37.4%) reached Stage 5 factory-deliver (72 CANCELLED by upstream sandbox/validation gates). 5-step funnel: rustant-plan (101) -> zeroclaw-execute (62) -> zeroclaw-validate (44) -> rustant-review (43) -> factory-deliver (43). |

## Live Kubernetes Hatchet Snapshot (`2026-11-06` to `2026-12-05`, `Live observed`)

- **Autonomous factory (`darkgravitymission-dev-lgcorzo`)**: `115` runs (`42 COMPLETED`, `72 FAILED`, `1` stale `RUNNING` → `36.8%` terminal completion).
- **5-step funnel**: `rustant-plan` (`101` completed, `13` failed) → `zeroclaw-execute` (`62` completed, `40` failed, `13` cancelled) → `zeroclaw-validate` (`44` completed, `18` failed, `53` cancelled) → `rustant-review` (`43` completed, `1` failed, `71` cancelled) → `factory-deliver` (`43` completed, `72` cancelled → `37.4%` delivery reach).
- **Cluster Hatchet totals (including R2R ingestion/graph workflows)**: `523` runs (`265 COMPLETED`, `248 FAILED`, `9 RUNNING`, `1 QUEUED`), `395` DAGs, `1,437` tasks.

## 30-Day Public GitHub API Snapshot (`2026-11-05` to `2026-12-05`, `Live observed`)

- **`development.lead_time_hours`**: `0.3 h` median (`N = 505` merged PRs across 64 active public repos in historical 2026-11-05..2026-12-05 window; current portfolio: 61 active + 2 archived).
- **`development.pr_merge_delivery_rate_per_week`**: `117.8 merges / week` (`505` merged PRs over 30 days; not production deployments).
- **`quality.pr_acceptance_rate_pct`**: `96.4%` (`505` merged / `524` closed PRs; `19` closed-unmerged).
- **`agents.hitl_approval_rate_pct`**: `96.8%` (`391` merged / `404` closed automated/agent PRs under Vertex 4 HITL).
- **`security.mean_remediation_time_hours`**: `337.9 h` mean (`N = 260` fixed Dependabot alerts).
