# Canonical Metrics Schema (`METRICS_SCHEMA.md`)

**Authoritative Source:** `metrics/metric-definitions.yaml`  
**Snapshot Timestamp:** `2026-12-05T13:35:00Z`

## 1. Required Fields per KPI

Every KPI in `metrics/metric-definitions.yaml` must define:
- `id` (`metric_id`): Stable dot-namespaced identifier.
- `name`: Human-readable KPI name.
- `definition`: Exact scope and what is/is not measured.
- `mathematical_formula`: Explicit numerator/denominator formula.
- `numerator` & `denominator`: Exact counts or `null (baseline_pending)`.
- `unit`: `hours`, `merges/week`, `percent`, `per_kloc`, `count`.
- `observation_period`: Exact UTC window or `baseline_pending`.
- `data_source` & `collection_method`: Traceable source file/API and script.
- `last_update`: ISO-8601 UTC timestamp.
- `confidence_level`: `VERIFIED`, `OBSERVED`, `PARTIAL`, `UNMEASURED`, or `HISTORICAL`.
- `limitations`: Explicit caveats and scope boundaries.

## 2. Canonical Naming & Identifier Mapping

- **Renamed Identifier**: `development.deployment_frequency_per_week` → `development.pr_merge_delivery_rate_per_week` (*PR Merge / Delivery Rate*).
  - **Reason**: `117.8/week` (`505` merged PRs / `4.2857` weeks) measures GitHub PR merges, not production Kubernetes deployments.
  - **Production Deployment Frequency**: Remains `UNMEASURED` until verified release/FluxCD rollout events are collected.
- **Null Handling**: Missing or unmeasured values must remain `null` / `UNMEASURED` and never be rendered as `0`.
