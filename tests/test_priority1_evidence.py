
"""Integration tests for Priority 1 DDR field evidence."""

import unittest

from src.extraction import build_all_field_evidence


class TestPriority1EvidenceIntegration(unittest.TestCase):

    def build(self, text):
        return build_all_field_evidence([
            {
                "source_document": "integration_test.pdf",
                "source_page": 1,
                "text": text
            }
        ])

    def test_missing_unit_withholds_consolidated_value(self):
        result = self.build("Torque: 25000")

        evidence = result["torque_knm"]

        self.assertIsNone(evidence["value"])
        self.assertEqual(evidence["verification_status"], "needs_review")
        self.assertIn("unit_missing", evidence["review_reasons"])

    def test_unsupported_unit_withholds_consolidated_value(self):
        result = self.build("Torque: 25000 kg.m")

        evidence = result["torque_knm"]

        self.assertIsNone(evidence["value"])
        self.assertEqual(evidence["verification_status"], "needs_review")
        self.assertIn("unsupported_unit", evidence["review_reasons"])

    def test_invalid_numeric_value_is_withheld(self):
        result = self.build("Bit Size: unknown mm")

        evidence = result["bit_size_in"]

        self.assertIsNone(evidence["value"])
        self.assertEqual(evidence["verification_status"], "needs_review")
        self.assertIn(
            "invalid_numeric_value",
            evidence["review_reasons"]
        )

    def test_conflicting_values_require_human_review(self):
        result = self.build(
            "Torque: 25000 N.m\n"
            "Torque: 30000 N.m"
        )

        evidence = result["torque_knm"]

        self.assertAlmostEqual(evidence["value"], 25.0)
        self.assertEqual(evidence["verification_status"], "needs_review")
        self.assertEqual(len(evidence["additional_occurrences"]), 1)
        self.assertAlmostEqual(
            evidence["additional_occurrences"][0]["value"], 30.0
        )

    def test_equivalent_values_remain_unverified(self):
        result = self.build(
            "Torque: 25000 N.m\n"
            "Torque: 25 kN.m"
        )

        evidence = result["torque_knm"]

        self.assertAlmostEqual(evidence["value"], 25.0)
        self.assertEqual(evidence["verification_status"], "unverified")
        self.assertEqual(len(evidence["additional_occurrences"]), 1)

    def test_original_source_evidence_is_preserved(self):
        result = self.build("TVD: 2.5 km")

        evidence = result["true_vertical_depth_m"]

        self.assertEqual(
            evidence["source_document"], "integration_test.pdf"
        )
        self.assertEqual(evidence["source_page"], 1)
        self.assertEqual(evidence["supporting_text"], "TVD: 2.5 km")
        self.assertEqual(evidence["raw_unit"], "km")
        self.assertEqual(evidence["canonical_unit"], "m")
        self.assertAlmostEqual(evidence["value"], 2500.0)

    def test_text_field_preserves_original_description(self):
        description = "Motor, MWD and stabilizer"

        result = self.build(
            f"BHA Description: {description}"
        )

        evidence = result["bha_description"]

        self.assertEqual(evidence["value"], description)
        self.assertEqual(evidence["supporting_text"],
                         f"BHA Description: {description}")
        self.assertEqual(evidence["verification_status"], "unverified")

    def test_absent_priority_one_field_is_identified(self):
        result = self.build("Well Name: TAURA-01")

        evidence = result["flow_rate_lpm"]

        self.assertIsNone(evidence["value"])
        self.assertIsNone(evidence["source_document"])
        self.assertIsNone(evidence["source_page"])
        self.assertIsNone(evidence["supporting_text"])
        self.assertEqual(
            evidence["verification_status"], "missing_evidence"
        )


if __name__ == "__main__":
    unittest.main()
