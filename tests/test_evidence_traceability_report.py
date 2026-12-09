"""Tests for the saved DDR evidence traceability benchmark."""

import json
import unittest
from pathlib import Path


class TestEvidenceTraceabilityReport(unittest.TestCase):

    def setUp(self):
        project = Path(__file__).resolve().parents[1]
        self.report_path = (
            project
            / "reports"
            / "benchmarks"
            / "evidence_traceability_report.json"
        )

    def test_report_exists(self):
        self.assertTrue(self.report_path.is_file())

    def test_report_is_valid_json(self):
        report = json.loads(
            self.report_path.read_text(encoding="utf-8")
        )
        self.assertIsInstance(report, dict)

    def test_expected_field_counts(self):
        report = json.loads(
            self.report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(report["total_fields"], 24)
        self.assertEqual(report["fields_with_values"], 15)
        self.assertEqual(report["missing_fields"], 9)

    def test_all_extracted_fields_are_traceable(self):
        report = json.loads(
            self.report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["fully_traceable_fields"],
            report["fields_with_values"]
        )

    def test_integrity_audit_passed(self):
        report = json.loads(
            self.report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(report["integrity_status"], "passed")
        self.assertEqual(report["integrity_issues"], [])

    def test_validation_scope_is_disclosed(self):
        report = json.loads(
            self.report_path.read_text(encoding="utf-8")
        )

        self.assertEqual(
            report["validation_scope"],
            "single synthetic DDR document"
        )


if __name__ == "__main__":
    unittest.main()
