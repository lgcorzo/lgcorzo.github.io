import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestPublicationReadiness(unittest.TestCase):
    def test_duration_disambiguation_in_index_and_architecture(self):
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        arch_html = (ROOT / "architecture.html").read_text(encoding="utf-8")
        self.assertIn("Sandbox execution time", index_html)
        self.assertIn("End-to-end workflow duration", index_html)
        self.assertIn("End-to-end workflow duration", arch_html)
        self.assertIn("Sandbox execution time", arch_html)

    def test_snapshot_timestamps_match(self):
        import json
        metrics_json = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
        metrics_yaml = (ROOT / "metrics" / "metric-definitions.yaml").read_text(encoding="utf-8")
        ts = metrics_json.get("snapshot_timestamp") or metrics_json.get("generated_at")
        self.assertIsNotNone(ts)
        self.assertIn(f'snapshot_timestamp: "{ts}"', metrics_yaml)

    def test_metric_definitions_exists_and_has_required_fields(self):
        metrics_yaml = (ROOT / "metrics" / "metric-definitions.yaml").read_text(encoding="utf-8")
        for field in (
            "name:",
            "definition:",
            "mathematical_formula:",
            "numerator:",
            "denominator:",
            "unit:",
            "observation_period:",
            "data_source:",
            "collection_method:",
            "last_update:",
            "limitations:",
            "confidence_level:",
        ):
            self.assertIn(field, metrics_yaml)
        self.assertEqual(metrics_yaml.count("  - id: "), 13)
        self.assertIn("development.pr_merge_delivery_rate_per_week", metrics_yaml)
        self.assertNotIn("delivery.deployments_per_week", metrics_yaml)

    def test_publication_readiness_document_sections(self):
        doc = (ROOT / "PUBLICATION_READINESS.md").read_text(encoding="utf-8")
        for section in (
            "## A. Executive Summary",
            "## B. Repository Inventory",
            "## C. Issues Identified & Root Cause",
            "## D. Remediation Log",
            "## E. Validation Results",
            "## F. Remaining Limitations",
            "## G. Evidence References",
            "## H. Final Decision",
            "CONDITIONAL GO",
            "AUD-010",
        ):
            self.assertIn(section, doc)

    def test_third_audit_deliverables_and_denominators(self):
        schema_doc = (ROOT / "METRICS_SCHEMA.md").read_text(encoding="utf-8")
        audit_doc = (ROOT / "METRICS_AUDIT_REPORT.md").read_text(encoding="utf-8")
        inv_doc = (ROOT / "REPOSITORY_INVENTORY_AUDIT.md").read_text(encoding="utf-8")
        self.assertIn("development.pr_merge_delivery_rate_per_week", schema_doc)
        self.assertIn("42/114 = 36.8%", audit_doc)
        self.assertIn("43/115 = 37.4%", audit_doc)
        self.assertIn("505` merged / `524` closed", audit_doc)
        self.assertIn("66` = `64` active public + `2` archived public", inv_doc)
        metrics_yaml = (ROOT / "metrics" / "metric-definitions.yaml").read_text(encoding="utf-8")
        self.assertEqual(metrics_yaml.count("    value: "), 13)
        self.assertEqual(metrics_yaml.count("    measurement_status: "), 13)

    def test_cross_file_semantic_consistency(self):
        import json, re
        metrics_json_txt = (ROOT / "data" / "metrics.json").read_text(encoding="utf-8")
        metrics_html_txt = (ROOT / "metrics.html").read_text(encoding="utf-8")
        metrics_md_txt = (ROOT / "docs" / "auditor" / "metrics.md").read_text(encoding="utf-8")
        metrics_yaml_txt = (ROOT / "metrics" / "metric-definitions.yaml").read_text(encoding="utf-8")
        canonical = json.loads((ROOT / "data" / "canonical-claims.json").read_text(encoding="utf-8"))

        # No stale deployment_frequency_per_week in JSON, HTML, or Auditor Pack
        for name, txt in (("json", metrics_json_txt), ("html", metrics_html_txt), ("md", metrics_md_txt)):
            self.assertNotIn("development.deployment_frequency_per_week", txt, f"stale ID in {name}")
            self.assertIn("development.pr_merge_delivery_rate_per_week", txt, f"missing new ID in {name}")

        # Visible name and noscript fallback accuracy
        self.assertNotIn('"name": "Deployment Frequency"', metrics_json_txt)
        self.assertNotIn("remaining 10 multi-run aggregate KPIs are", metrics_html_txt)

        # 1-to-1 KPI ID parity between JSON and YAML
        metrics_data = json.loads(metrics_json_txt)
        json_ids = {m["metric_id"] for items in metrics_data["domains"].values() for m in items}
        yaml_ids = set(re.findall(r"^  - id: (\S+)$", metrics_yaml_txt, re.M))
        self.assertEqual(json_ids, yaml_ids)
        self.assertEqual(len(json_ids), 13)

        # Timestamp alignment
        ts = metrics_data.get("generated_at")
        self.assertIn(ts, metrics_md_txt)
        self.assertIn(f'snapshot_timestamp: "{ts}"', metrics_yaml_txt)

        # Inventory arithmetic alignment
        stats = canonical["repository_statistics"]
        self.assertEqual(stats["public_repositories_total"], 66)
        self.assertEqual(stats["active_public_repositories"] + stats["archived_public_repositories"], 66)
        self.assertEqual(stats["original_repositories"] + stats["total_public_forks"], 66)
        self.assertEqual(stats["active_original_repositories"] + stats["maintained_forks"], 64)


if __name__ == "__main__":
    unittest.main()
