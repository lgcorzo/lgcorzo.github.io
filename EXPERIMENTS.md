# Dark Gravity — Structured Experiment Catalog (`EXP-2026-001` .. `EXP-2026-019`)

**Human Notebook**: <https://lgcorzo.github.io/notebooks.html> · **Research Questions**: [RESEARCH.md](RESEARCH.md) · **Auditor Research Summary**: [docs/auditor/research.md](docs/auditor/research.md)

Every entry below mirrors the verified empirical records published in `notebooks.html` and serves as a deterministic source for `knowledge_graph.{json,graphml,rdf}` and `dark-gravity-mcp` (`get_experiments`). Private infrastructure repositories are referenced generically as `Internal GitOps Control Plane` and `Internal Incident Remediation Service` under `DOC-011`.

## Summary Index

| ID | Date | Title | Outcome | Related RQs | Evidence Anchor |
|---|---|---|---|---|---|
| `EXP-2026-001` | `2026-09-18` | FluxCD CI Pipeline: Kubeconform Validation False Positives on Helm Values & Raw Pod Templates | `passed` | `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-001> |
| `EXP-2026-002` | `2026-10-13` | Cargo Audit Gates vs. Unmaintained Transitive Crates | `passed` | `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-002> |
| `EXP-2026-003` | `2026-10-01` | Durable Orchestration: Hatchet DAGs vs. In-House Actor State Machines | `baseline` | `RQ1`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-003> |
| `EXP-2026-004` | `2026-05-14` | Kubernetes Control Plane & Worker Node Hardening: CIS Benchmark Audit | `passed` | `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-004> |
| `EXP-2026-005` | `2026-06-22` | Asymmetric Secret Governance: SealedSecrets Key Rotation & Disaster Recovery | `passed` | `RQ2`, `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-005> |
| `EXP-2026-006` | `2026-07-09` | Durable Execution & Idempotency: Crash Resilience Under Node Termination | `passed` | `RQ1`, `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-006> |
| `EXP-2026-007` | `2026-08-11` | Zero-Trust Execution Boundary: Syscall Filtering and Calico Egress Blocking | `passed` | `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-007> |
| `EXP-2026-008` | `2026-08-29` | Verification Triad: Deterministic Pytest Suites vs. LLM-as-a-Judge Plausibility Bias | `passed` | `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-008> |
| `EXP-2026-009` | `2026-09-04` | AST Subgraphs vs. Raw Grep: Token Reduction and First-Pass Code Generation | `passed` | `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-009> |
| `EXP-2026-010` | `2026-09-27` | Predictable Cloud-Native Execution: Strict 512Mi Memory Clamping & Safe OOM Termination | `passed` | `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-010> |
| `EXP-2026-011` | `2026-10-20` | Autonomous Security Remediation at Scale Across Historical 69-Repo Portfolio (`ADR-008` ref `#exp-2026-011-adr008`) | `passed` | `RQ1`, `RQ2`, `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-011> |
| `EXP-2026-012` | `2026-10-25` | Supply Chain Upgrade Paradox: Critical Vulnerability Triage Across Fleet & Cluster | `passed` | `RQ1`, `RQ3` | <https://lgcorzo.github.io/notebooks.html#exp-2026-012> |
| `EXP-2026-013` | `2026-11-26` | End-to-End Autonomous Mission & Hatchet-Orchestrated R2R GraphRAG Memory (Mission `#476`) | `passed` | `RQ1`, `RQ2`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-013> |
| `EXP-2026-014` | `2026-11-26` | Parallel Autonomous Swarm Mode Execution & Contention-Free R2R GraphRAG (Mission `#478`) | `passed` | `RQ1`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-014> |
| `EXP-2026-015` | `2026-12-25` | Dark Gravity Factory v3: Shared MinIO Workspaces, Incremental `deepwiki-rs` AST Chaining & Token Telemetry (Missions `#275` & `#286`) | `passed` | `RQ1`, `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-015> |
| `EXP-2026-016` | `2026-12-25` | Incremental Tree-Sitter AST Semantic Equivalence, MinIO Fail-Closed Recovery & Full-Context Token Savings | `passed` | `RQ1`, `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-016> |
| `EXP-2026-017` | `2026-12-26` | Coding Factory v3 Hardening, Live Bug-Fix Campaign & Multi-Run Validation (`N = 11`) | `passed` | `RQ1`, `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-017> |
| `EXP-2026-018` | `2026-12-27` | Coding Factory v3 Durability, KEDA Multi-Replica Scaling, Live CRI `runsc` Attestation & FinOps Isolation | `passed` | `RQ1`, `RQ2`, `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-018> |
| `EXP-2026-019` | `2026-12-27` | Semantica Active Episodic Memory, MinIO-First Durability, Continuous Causal DAG, SpecKit Isolation & Prometheus Observability | `passed` | `RQ1`, `RQ2`, `RQ3`, `RQ4` | <https://lgcorzo.github.io/notebooks.html#exp-2026-019> |

---

## Detailed Records

### `EXP-2026-001` — FluxCD CI Pipeline: Kubeconform Validation False Positives
- **date**: `2026-09-18`
- **outcome**: `passed`
- **related_rqs**: `RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-001`
- **hypothesis**: Filtering raw Helm values and unrendered templates eliminates false-positive schema validation failures in GitOps CI while keeping rendered manifests strictly validated.
- **key_metrics**: `{"false_positive_ci_blocks": 0, "rendered_kustomize_validation": "passed"}`

### `EXP-2026-002` — Cargo Audit Gates vs. Unmaintained Transitive Crates
- **date**: `2026-10-13`
- **outcome**: `passed`
- **related_rqs**: `RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-002`
- **hypothesis**: Explicit risk-acceptance registries (`.cargo/audit.toml`) prevent unexploitable transitive Rust advisories from halting delivery without disabling CVE gates.
- **key_metrics**: `{"risk_register": ".cargo/audit.toml", "unexploitable_gate_bypass": false}`

### `EXP-2026-003` — Durable Orchestration: Hatchet DAGs vs. In-House Actor State Machines
- **date**: `2026-10-01`
- **outcome**: `baseline`
- **related_rqs**: `RQ1, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-003`
- **hypothesis**: Adopting Hatchet durable workflows backed by PostgreSQL eliminates bespoke scheduler crashes during worker node eviction.
- **key_metrics**: `{"orchestrator": "Hatchet + CloudNativePG", "status": "implemented_production"}`

### `EXP-2026-004` — Kubernetes Control Plane & Worker Node Hardening
- **date**: `2026-05-14`
- **outcome**: `passed`
- **related_rqs**: `RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-004`
- **hypothesis**: Systematic CIS Kubernetes benchmark auditing eliminates privileged service accounts and enforces least-privilege RBAC across namespaces.
- **key_metrics**: `{"audit_scope": "control-plane + worker-nodes", "privileged_sa_eliminated": true}`

### `EXP-2026-005` — Asymmetric Secret Governance: SealedSecrets Key Rotation & DR
- **date**: `2026-06-22`
- **outcome**: `passed`
- **related_rqs**: `RQ2, RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-005`
- **hypothesis**: Strict-scoped Bitnami SealedSecrets allow safe public/private GitOps declarative secrets without storing private decryption keys in Git.
- **key_metrics**: `{"scope": "strict", "git_plaintext_secrets": 0}`

### `EXP-2026-006` — Durable Execution & Idempotency Under Node Termination
- **date**: `2026-07-09`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-006`
- **hypothesis**: Hatchet step checkpointing resumes killed workflows automatically without corrupting repository state.
- **key_metrics**: `{"resume_latency_seconds": 8.4, "state_corruption": false}`

### `EXP-2026-007` — Zero-Trust Execution Boundary: Syscall Filtering & Calico Egress Blocking
- **date**: `2026-08-11`
- **outcome**: `passed`
- **related_rqs**: `RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-007`
- **hypothesis**: Combining gVisor user-space syscall interception with default-deny NetworkPolicies blocks raw sockets and unauthorized exfiltration attempts.
- **key_metrics**: `{"raw_socket_blocked": true, "egress_exfiltration_blocked": true}`

### `EXP-2026-008` — Verification Triad: Deterministic Pytest Suites vs. LLM-as-a-Judge
- **date**: `2026-08-29`
- **outcome**: `passed`
- **related_rqs**: `RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-008`
- **hypothesis**: Relying solely on LLM judges misses subtle logic defects, whereas mandatory deterministic test execution eliminates silent logic regressions.
- **key_metrics**: `{"llm_judge_false_negative_rate_pct": 44.0, "deterministic_suite_required": true}`

### `EXP-2026-009` — AST Subgraphs vs. Raw Grep
- **date**: `2026-09-04`
- **outcome**: `passed`
- **related_rqs**: `RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-009`
- **hypothesis**: 2-hop Tree-sitter AST neighborhood extraction reduces prompt context size while increasing first-pass code generation accuracy.
- **key_metrics**: `{"token_reduction_pct": 91.8, "first_pass_accuracy_pct": 94.0}`

### `EXP-2026-010` — Predictable Cloud-Native Execution: Strict 512Mi Memory Clamping
- **date**: `2026-09-27`
- **outcome**: `passed`
- **related_rqs**: `RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-010`
- **hypothesis**: Explicit cgroup memory limits (`512Mi` compilation profile, `30Mi` micro-sandbox) prevent noisy-neighbor OOM exhaustion on host nodes.
- **key_metrics**: `{"compilation_ram_limit": "512Mi", "micro_sandbox_ram_limit": "30Mi", "host_oom_incidents": 0}`

### `EXP-2026-011` — Autonomous Security Remediation at Scale
- **date**: `2026-10-20`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ2, RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-011`
- **hypothesis**: Separating meta-orchestration, credentialed factory controls, and surgical code-fix loops enables automated CVE remediation with sharp LLM token savings across the historical 69-repo portfolio (`64` public = `22` original + `42` maintained forks, plus `5` private/archived). Also links `ADR-008` (`#exp-2026-011-adr008`).
- **key_metrics**: `{"historical_repos_audited": 69, "public_repos_total": 64, "token_savings_pct": 85.0, "merged_remediation_prs": 10}`

### `EXP-2026-012` — Supply Chain Upgrade Paradox Across Fleet & Cluster
- **date**: `2026-10-25`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ3`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-012`
- **hypothesis**: Synchronized lockfile exports and hash-pinned transitives prevent secondary vulnerabilities introduced by naive package bumps while reducing active Trivy cluster findings (`429 -> 396` CRITICAL, `3,660 -> 2,973` HIGH, `720` fixed).
- **key_metrics**: `{"trivy_critical_before": 429, "trivy_critical_after": 396, "trivy_high_before": 3660, "trivy_high_after": 2973, "vulnerabilities_fixed": 720}`

### `EXP-2026-013` — End-to-End Autonomous Mission & Hatchet-Orchestrated R2R GraphRAG (`Mission #476`)
- **date**: `2026-11-26`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ2, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-013`
- **hypothesis**: Post-merge-only R2R v3 GraphRAG ingestion orchestrated via Hatchet produces zero duplicate ingestions, reliable Leiden community graphs, and grounded MCP retrieval.
- **key_metrics**: `{"mission_id": 476, "pr_number": 477, "cycle_time_seconds": 177, "hatchet_r2r_tasks_completed": 87, "hatchet_r2r_tasks_failed": 0, "mlops_entities": 180, "mlops_relationships": 232, "mlops_communities": 17}`

### `EXP-2026-014` — Parallel Autonomous Swarm Mode & Contention-Free R2R GraphRAG (`Mission #478`)
- **date**: `2026-11-26`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-014`
- **hypothesis**: Parallel `[P]` execution across isolated gVisor lanes with `fan-in-synthesize` and read/write-split `r2r-reader` RO replicas increases throughput without Postgres/pgvector lock contention.
- **key_metrics**: `{"mission_id": 478, "pr_number": 479, "swarm_mode": true, "peak_parallel_lanes": 3, "r2r_reader_replicas": 3, "mlops_collection_docs": 5}`

### `EXP-2026-015` — Dark Gravity Factory v3: Shared MinIO Workspaces, Incremental `deepwiki-rs` AST Chaining & Token Telemetry (`Missions #275 & #286`)
- **date**: `2026-12-25`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-015`
- **hypothesis**: Replacing partial file slices with full zstd-compressed repository archives in MinIO (`factory-workspaces`, strict TLS), SHA-256-verified incremental `deepwiki-rs` AST chaining (`parent_sha -> latest_sha`), offline `rustfmt`, and exact `changes.patch` handoff eliminates blind deletions while keeping token consumption compact across Kafka `mission-input` ingestion, `repo-fetch`, and the 5 Hatchet mission phases.
- **key_metrics**: `{"mission_ids": [275, 286], "pr_numbers": [285, 287], "factory_commit": "916c561b4a490b5267bfe2ccde924c2ec1ed14fb", "mission_275_additions": 65, "mission_275_deletions": 0, "mission_286_additions": 72, "mission_286_deletions": 0, "cycle_time_seconds": 54, "ast_parent_sha": "c50889a7acd4446f3655b168d7a76eb090bfc5c9", "ast_latest_sha": "df6acb15a0000dd5da784eee14f09561d52b33e1", "ast_file_count": 48, "ast_symbol_count": 163, "ast_sha256_verified": true, "ast_slice_tokens_m286": 112, "llm_calls_m286": 3, "prompt_tokens_m286": 12626, "completion_tokens_m286": 2171, "total_tokens_m286": 14797, "spend_usd_m286": 0.0, "llm_duration_ms_m286": 18619, "r2r_indexed": true}`

### `EXP-2026-016` — Incremental Tree-Sitter AST Semantic Equivalence, MinIO Fail-Closed Recovery & Full-Context Token Savings
- **date**: `2026-12-25`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-016`
- **hypothesis**: Upgrading `deepwiki-rs` to schema `v1.1` with real `tree-sitter` CST extraction (Rust, Python, TypeScript/TSX, JavaScript/JSX, Go), SHA-256 content-addressed caching, always-recomputed cross-file relationship edges, atomic writes, and fail-closed MinIO pointer/archive verification ensures incremental updates match clean full rebuilds with zero dangling edges, recover cleanly from interrupted uploads, and drastically cut prompt context size versus full-repository baselines.
- **key_metrics**: `{"deepwiki_rs_commit": "50fd66be7f4916ad972cd4cda87594c1afe89154", "factory_commit": "6f7197281c2d60e930774f7ceea88b14cdad9018", "schema_version": "1.1", "extractor_version": "tree-sitter-1.1", "synthetic_mutations_passed": "7/7", "real_repo_replays_passed": "2/2", "dangling_edges": 0, "context_slice_parity_pct": 100.0, "fastapi_autogen_team_speedup_incremental": 1.59, "fastapi_autogen_team_speedup_warm": 2.95, "factory_repo_files": 174, "factory_repo_symbols": 1700, "factory_repo_edges": 535, "factory_repo_speedup_incremental": 7.65, "factory_repo_speedup_warm": 10.7, "minio_recovery_unit_passed": "5/5", "minio_recovery_live_cluster_passed": "5/5", "sample_size": 16, "tokenizer": "chars_div_4_deterministic_estimate", "total_full_context_tokens": 3606296, "total_grep_baseline_tokens": 526501, "total_ast_slice_tokens": 9137, "aggregate_savings_vs_full_pct": 99.75, "aggregate_savings_vs_grep_pct": 98.26, "mean_savings_vs_full_pct": 99.54, "median_savings_vs_full_pct": 99.63, "mean_savings_vs_grep_pct": -24.37, "median_savings_vs_grep_pct": 92.78, "evidence_sha256": "335a21686a323d0fd65301cd1c52418e85c90f6cd36af9c0ef1bb813b1480a19"}`

### `EXP-2026-017` — Coding Factory v3 Hardening, Live Bug-Fix Campaign & Multi-Run Validation (`N = 11`)
- **date**: `2026-12-26`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-017`
- **hypothesis**: Hardening `factory-poller` with Postgres-backed cursors and circuit breaking, hydrating air-gapped gVisor PVCs from presigned MinIO archives with warmed Rust/Python caches, enabling TDD self-repair, Swarm `[P]` splitting, HITL `/retry` + `/refine` directives, and CI auto-remediation sustains real multi-repo autonomous deliveries (`N >= 10`) while surfacing real operational failure modes honestly.
- **key_metrics**: `{"factory_image_sha": "de2127cd33be3bb9e39d94fcb605f61a8fdaee46", "evidence_commit": "1134fbd104bc831f3627a79a13b0955384ac3e45", "evidence_sha256": "ce120e848103c2843ce253463b77b79199a1bedfb61c8cdfff2c25a85a83a01b", "delivered_runs_n": 11, "distinct_merged_prs": 9, "follow_up_same_pr_deliveries": 2, "rust_runs": 9, "python_runs": 2, "first_attempt_gvisor_passes": 10, "tdd_self_repair_passes": 1, "python_xdist_speedup_pct": 35.6, "swarm_peak_parallel_lanes": 2, "live_bugs_fixed_prs": [947, 948, 949, 950, 951], "hatchet_factory_completed": 13, "hatchet_factory_failed": 6, "hatchet_factory_completed_avg_sec": 271.1, "poller_events_total": 111, "litellm_shared_proxy_calls": 1592, "litellm_shared_proxy_total_tokens": 19086230, "litellm_shared_proxy_spend_usd": 0.0, "orphaned_pvc_from_chaos_rpc": 1, "keda_burst_scaled": false, "aud010_guest_uname": "4.19.0-gvisor", "host_kernel": "7.0.0-56-generic", "host_runtime_handler_observed": null, "fr008_ctrl02_status": "TESTED"}`

### `EXP-2026-018` — Coding Factory v3 Durability, KEDA Multi-Replica Scaling, Live CRI `runsc` Attestation & FinOps Isolation
- **date**: `2026-12-27`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ2, RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-018`
- **hypothesis**: Externalizing Hatchet step outputs to MinIO with atomic Job `ownerReference` PVC cascade + hourly GC, adding a read-only Hatchet Postgres KEDA trigger, deploying a non-root read-only CRI attestor DaemonSet (`GET /v1/attest/sandboxes`), isolating LiteLLM spend behind a dedicated `dark-gravity-factory` virtual key with `x-vtags`, and bounding R2R graph search with a 5 s chunk-only fallback eliminates every operational gap documented in `EXP-2026-017`.
- **key_metrics**: `{"wave1_factory_sha": "764ff9ab838b13a5797dfb4aa462ab5a63d93597", "wave2_3_factory_sha": "3c88ec451655680e0e1a5f3a6f493490c7401ca2", "evidence_commit": "0d20d14910bc9cdae569630b78c54f86060c066f", "evidence_sha256": "558f0647f80f9b591737226d42f9f215aaaccd42ac2d533ea277b7c19f1986bd", "hardening_prs": [953, 954], "test_a_chaos_pr": 305, "test_a_merged_sha": "da9e62681d8ec609334a8990b7e731681fd77e1c", "test_a_offline_tests": "45/45", "delivery_blocked_count": 0, "orphan_pvcs_remaining": 0, "keda_min_replicas": 1, "keda_peak_replicas": 2, "burst_issues_dispatched": 3, "burst_prs_merged": 2, "burst_failed_issue_307_reason": "concurrent_speckit_init_contention", "cri_attestation_before": "UNVERIFIED", "cri_attestation_after": "VERIFIED", "host_runtime_handler_observed": "runsc", "effective_runtime_is_gvisor": true, "attested_mission_prs": [308, 497], "litellm_factory_virtual_key_calls": 6, "litellm_excluded_default_calls": 297, "r2r_fallback_elapsed_sec": 5, "r2r_unhandled_hangs": 0}`

### `EXP-2026-019` — Semantica Active Episodic Memory, MinIO-First Durability, Continuous Causal DAG, SpecKit Isolation & Prometheus Observability
- **date**: `2026-12-27`
- **outcome**: `passed`
- **related_rqs**: `RQ1, RQ2, RQ3, RQ4`
- **evidence_url**: `https://lgcorzo.github.io/notebooks.html#exp-2026-019`
- **hypothesis**: Upgrading `svc:semantica` to a 3-tier MinIO-first durable store (`s3://semantica-provenance` + `2Gi` SQLite WAL crash buffer) with fixed Kafka Fetch v4/`ListOffsets v1` ingestion, exposing bounded active episodic memory (`GET /v1/memory/query`) and read-only MCP tool `query_semantica_memory`, enforcing real directed DAG continuity in `verify_provenance` embedded into PR bodies and `evidence/missions/`, fixing the Internal Incident Remediation Service `SEMANTICA_URL` fallback, isolating SpecKit CLI `init` per `mission_id`, and adding Prometheus scraping/alerts transforms Semantica from a write-only log into a live active-memory feedback loop.
- **key_metrics**: `{"wave2_causal_dag_sha": "7d639ca62c02849a65fc94c8b0a71ccaedcf3875", "wave_b_active_memory_sha": "f0d2628e718af0e0df1881fd5624aff44032d6e3", "evidence_commit": "b74b557da9a22c7b71294341731938bc172f8c44", "evidence_sha256": "4667170e39d0670fd5b19deab023d192e28ebebee3501b81d0649a16ee6427cd", "hardening_prs": [956, 957], "semantica_manifest_pr": 162, "portal_alignment_pr": 106, "chaos_drill_1_wal_nodes": 1318, "chaos_drill_2_minio_bootstrapped_nodes": 1318, "chaos_drill_2_kafka_offsets": 6, "mission_309_pr": 310, "mission_309_merged_sha": "1049b36", "mission_309_edges": 5, "mission_311_pr": 312, "mission_311_merged_sha": "4a3ba009a27e32b25964e654009760d568255fd1", "worker_memory_hits_logged": 6, "mcp_tools_count": 18, "mcp_smoke_total_matched": 6, "active_edges_total": 10, "minio_exports_total": 7, "kafka_errors_total": 0, "minio_export_errors_total": 0, "memory_queries_total": 2, "memory_hits_total": 2, "prometheus_target_health": "up", "prometheus_firing_alerts": 0, "pre_pr_provenance_embedded": true, "dag_continuous": true, "orphan_sandbox_resources": 0}`
