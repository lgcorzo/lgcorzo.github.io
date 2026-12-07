# Metrics Audit Report (`METRICS_AUDIT_REPORT.md`)

**Mission:** `DG-PRE-PUBLICATION-003`  
**Date:** `2026-12-07`  
**Snapshot Timestamp:** `2026-12-05T13:35:00Z`

## 1. Reconciliation of All 13 Canonical KPIs

| Metric ID | KPI Name | Value | Status / Confidence | Scope & Notes |
| :--- | :--- | :--- | :--- | :--- |
| `development.lead_time_hours` | PR Merge Lead Time (Median) | `0.3 h` | `OBSERVED` (30d GitHub API) | Median open-to-merge (`N = 505` PRs, `2026-11-05`–`2026-12-05`); fleet-wide idea-to-prod `baseline_pending` |
| `development.pr_merge_delivery_rate_per_week` | PR Merge / Delivery Rate | `117.8 merges/week` | `OBSERVED` (30d GitHub API) | Renamed from `deployments_per_week`; measures GitHub PR merges, not k8s deployments |
| `development.change_failure_rate_pct` | Change Failure Rate | `UNMEASURED` (`null`) | `UNMEASURED` | Pending production release-incident correlation |
| `development.mttr_hours` | Mean Time to Recovery (MTTR) | `UNMEASURED` (`null`) | `UNMEASURED` | Pending incident telemetry |
| `quality.defect_density_per_kloc` | Defect Density | `UNMEASURED` (`null`) | `UNMEASURED` | Pending normalized KLOC counters |
| `quality.escaped_defects_count` | Escaped Defects | `UNMEASURED` (`null`) | `UNMEASURED` | Pending multi-release regression tracking |
| `quality.pr_acceptance_rate_pct` | PR Acceptance Rate | `96.4%` | `OBSERVED` (30d GitHub API) | `505` merged / `524` closed (`505 + 19` closed unmerged); includes human-assisted & Dependabot PRs |
| `security.vulnerabilities_found_count` | Vulnerabilities Detected | `3,369` | `PARTIAL` | Post-remediation Trivy snapshot (`396 CRITICAL + 2,973 HIGH`) |
| `security.vulnerabilities_fixed_count` | Vulnerabilities Remediated | `720` | `PARTIAL` | `EXP-2026-012` (`4,089` → `3,369`); distinct window from active `3,369` — do not divide `720/3369` |
| `security.mean_remediation_time_hours` | Mean Remediation Time | `UNMEASURED` (`null`) | `UNMEASURED` | Pending continuous Project 6 sweep |
| `agents.agent_success_rate_pct` | Agent Success Rate | `36.8%` | `HISTORICAL` | `42` completed / `114` terminal (`115` total = `42 + 72` failed + `1` stale `RUNNING`) |
| `agents.hitl_approval_rate_pct` | HITL Approval Rate | `UNMEASURED` (`null`) | `UNMEASURED` | Pending multi-mission Vertex 4 series |
| `agents.autonomous_completion_rate_pct` | Autonomous Completion Rate | `37.4%` | `HISTORICAL` | `43 / 115` reaching Stage 5 `factory-deliver` (stage reach ≠ terminal completion) |

## 2. Denominator Integrity

- **Hatchet Funnel**: `115` total = `42` completed + `72` failed + `1` stale `RUNNING` (`114` terminal → `42/114 = 36.8%`). Stage 5 reach is `43/115 = 37.4%`.
- **Security**: `720` remediated (`EXP-2026-012`) vs `3,369` active post-remediation Trivy findings are from distinct windows/scopes.
- **GitHub PRs**: `505` merged / `524` closed (`505 + 19` closed without merge) = `96.4%`.
