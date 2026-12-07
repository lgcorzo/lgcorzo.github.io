import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestPublicationReadiness(unittest.TestCase):
    def test_duration_disambiguation_in_index_and_architecture(self):
        index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        arch_html = (ROOT / "architecture.html").read_text(encoding="utf-8")
        self.assertIn("10.1 s", index_html)
        self.assertIn("3m 03s", index_html)
        self.assertIn("3m 03s", arch_html)
        self.assertIn("10.1 s", arch_html)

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
        self.assertIn("delivery.pr_merge_delivery_rate_per_week", metrics_yaml)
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


if __name__ == "__main__":
    unittest.main()
