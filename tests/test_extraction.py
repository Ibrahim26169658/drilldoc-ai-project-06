"""Unit tests for the recovered extraction module."""

import os
import tempfile
import unittest

from src.extraction import (
    extract_all_ddr_fields,
    extract_depths_with_evidence,
    build_all_field_evidence,
    extract_measured_depth_safely,
    extract_pdf_pages,
)


class TestDepthExtraction(unittest.TestCase):
    def test_current_depth_extraction(self):
        pages = [{
            "source_document": "test.pdf",
            "source_page": 1,
            "text": "Measured Depth: 2,500 m"
        }]
        result = extract_depths_with_evidence(pages)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["value_m"], 2500.0)
        self.assertEqual(result[0]["field_label"], "measured_depth")

    def test_previous_depth_classification(self):
        pages = [{
            "source_document": "test.pdf",
            "source_page": 1,
            "text": "Previous Measured Depth: 2,400 m"
        }]
        result = extract_depths_with_evidence(pages)
        self.assertEqual(result[0]["field_label"], "previous_measured_depth")
        self.assertEqual(result[0]["value_m"], 2400.0)

    def test_repeated_depth_occurrences(self):
        pages = [{
            "source_document": "test.pdf",
            "source_page": 1,
            "text": "Measured Depth: 2,500 m\\nMeasured Depth: 2,500 m"
        }]
        result = extract_depths_with_evidence(pages)
        self.assertEqual(len(result), 2)

    def test_source_evidence_is_preserved(self):
        pages = [{
            "source_document": "daily_report.pdf",
            "source_page": 3,
            "text": "Measured Depth: 2,500 m"
        }]
        result = extract_depths_with_evidence(pages)
        self.assertEqual(result[0]["source_document"], "daily_report.pdf")
        self.assertEqual(result[0]["source_page"], 3)
        self.assertIn("Measured Depth", result[0]["supporting_text"])

    def test_pdf_page_extraction(self):
        pdf_path = os.path.join(
            os.path.dirname(__file__), "..", "data", "raw", "sample_ddr.pdf"
        )
        pages = extract_pdf_pages(os.path.abspath(pdf_path))
        self.assertEqual(len(pages), 1)
        self.assertIn("TAURA-01", pages[0]["text"])
        self.assertEqual(pages[0]["source_page"], 1)

    def test_missing_pdf_raises_error(self):
        with self.assertRaises(FileNotFoundError):
            extract_pdf_pages("this_file_does_not_exist.pdf")

    def test_conflicting_depths_require_review(self):
        result = extract_measured_depth_safely(
            "Measured Depth: 2,500 m\\nMeasured Depth: 2,550 m"
        )
        self.assertEqual(result["verification_status"], "needs_review")
        self.assertIsNone(result["selected_value_m"])

    def test_identical_repeated_depths(self):
        result = extract_measured_depth_safely(
            "Measured Depth: 2,500 m\\nMeasured Depth: 2,500 m"
        )
        self.assertEqual(result["verification_status"], "verified_candidate")
        self.assertEqual(result["selected_value_m"], 2500.0)

    def test_missing_measured_depth(self):
        result = extract_measured_depth_safely("No depth reported.")
        self.assertEqual(result["verification_status"], "missing")
        self.assertIsNone(result["selected_value_m"])



class TestFieldEvidence(unittest.TestCase):

    def setUp(self):
        self.page = {
            "source_document": "sample_ddr.pdf",
            "source_page": 1,
            "text": """DAILY DRILLING REPORT
Well Name: TAURA-01
Report Date: 2026-12-01
Report Number: DDR-001
Operator: DrillDoc Energy
Rig Name: TAURA RIG-01
Measured Depth: 2500 m
Daily Footage: 120 m
Rate of Penetration: 5.0 m/hr
Mud Weight: 1.20 SG
Weight on Bit: 12 tonnes
Rotary Speed: 120 RPM
Pump Pressure: 180 bar
NPT Hours: 2.5
NPT Cause: Equipment maintenance
DAILY OPERATIONS
Drilled from 2380 m to 2500 m, circulated fluid and completed checks."""
        }

    def test_all_24_fields_have_evidence_or_missing_status(self):
        result = build_all_field_evidence([self.page])

        self.assertEqual(len(result), 24)

        for field, evidence in result.items():
            with self.subTest(field=field):
                if evidence["verification_status"] == "missing_evidence":
                    self.assertIsNone(evidence["supporting_text"])
                else:
                    self.assertIsNotNone(evidence["supporting_text"])


    def test_source_document_and_page_are_preserved(self):
        result = build_all_field_evidence([self.page])

        for field, evidence in result.items():
            with self.subTest(field=field):
                if evidence["verification_status"] == "missing_evidence":
                    self.assertIsNone(evidence["source_document"])
                    self.assertIsNone(evidence["source_page"])
                else:
                    self.assertEqual(
                        evidence["source_document"], "sample_ddr.pdf"
                    )
                    self.assertEqual(evidence["source_page"], 1)


    def test_missing_measured_depth_evidence_is_identified(self):
        page = {
            "source_document": "missing_depth.pdf",
            "source_page": 2,
            "text": "Well Name: TAURA-01"
        }

        result = build_all_field_evidence([page])

        self.assertIsNone(result["measured_depth_m"]["supporting_text"])
        self.assertEqual(
            result["measured_depth_m"]["verification_status"],
            "missing_evidence"
        )

    def test_daily_operations_support_contains_actual_description(self):
        result = build_all_field_evidence([self.page])

        evidence = result["daily_operations"]

        self.assertIn("Drilled from 2380 m", evidence["supporting_text"])
        self.assertNotEqual(
            evidence["supporting_text"], "DAILY OPERATIONS"
        )

    def test_evidence_remains_unverified(self):
        result = build_all_field_evidence([self.page])

        for field, evidence in result.items():
            with self.subTest(field=field):
                expected_status = (
                    "missing_evidence"
                    if evidence["supporting_text"] is None
                    else "unverified"
                )
                self.assertEqual(
                    evidence["verification_status"], expected_status
                )



class TestMultiPageEvidence(unittest.TestCase):

    def test_evidence_is_preserved_across_pages(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Daily Footage: 120 m"
            }
        ]

        result = build_all_field_evidence(pages)

        self.assertEqual(result["measured_depth_m"]["value"], 2500.0)
        self.assertEqual(result["measured_depth_m"]["source_page"], 1)
        self.assertEqual(result["daily_footage_m"]["value"], 120.0)
        self.assertEqual(result["daily_footage_m"]["source_page"], 2)

    def test_conflicting_cross_page_values_require_review(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Measured Depth: 2520 m"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertEqual(depth["verification_status"], "needs_review")
        self.assertIsNone(depth["value"])
        self.assertEqual(len(depth["additional_occurrences"]), 1)
        self.assertEqual(
            depth["additional_occurrences"][0]["value"], 2520.0
        )

    def test_identical_cross_page_values_remain_unverified(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Measured Depth: 2500 m"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertEqual(depth["verification_status"], "unverified")
        self.assertEqual(len(depth["additional_occurrences"]), 1)
        self.assertEqual(
            depth["additional_occurrences"][0]["source_page"], 2
        )


    def test_equivalent_metres_and_kilometres_remain_unverified(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Measured Depth: 2.5 km"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertEqual(depth["value"], 2500.0)
        self.assertEqual(depth["verification_status"], "unverified")
        self.assertAlmostEqual(
            depth["additional_occurrences"][0]["value"], 2500.0
        )

    def test_equivalent_metres_and_feet_remain_unverified(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Measured Depth: 8202.1 ft"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertEqual(depth["verification_status"], "unverified")
        self.assertAlmostEqual(
            depth["additional_occurrences"][0]["value"],
            2500.0,
            delta=0.01
        )

    def test_genuine_conflict_across_units_requires_review(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Measured Depth: 2500 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Measured Depth: 2.6 km"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertIsNone(depth["value"])
        self.assertEqual(depth["verification_status"], "needs_review")
        self.assertAlmostEqual(
            depth["additional_occurrences"][0]["value"], 2600.0
        )

    def test_normalized_depth_preserves_original_source_evidence(self):
        pages = [
            {
                "source_document": "depth_report.pdf",
                "source_page": 4,
                "text": "Measured Depth: 8202.1 ft"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertAlmostEqual(depth["value"], 2500.00008)
        self.assertEqual(depth["source_document"], "depth_report.pdf")
        self.assertEqual(depth["source_page"], 4)
        self.assertEqual(
            depth["supporting_text"], "Measured Depth: 8202.1 ft"
        )

    def test_missing_evidence_across_pages_is_identified(self):
        pages = [
            {
                "source_document": "test.pdf",
                "source_page": 1,
                "text": "Daily Footage: 120 m"
            },
            {
                "source_document": "test.pdf",
                "source_page": 2,
                "text": "Mud Weight: 1.20 SG"
            }
        ]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertIsNone(depth["value"])
        self.assertIsNone(depth["source_page"])
        self.assertEqual(
            depth["verification_status"], "missing_evidence"
        )

if __name__ == "__main__":
    unittest.main()


class TestRestoredRegressionCoverage(unittest.TestCase):

    def test_conflicting_well_names_across_pages_require_review(self):
        pages = [
            {"source_document": "test.pdf", "source_page": 1,
             "text": "Well Name: TAURA-01"},
            {"source_document": "test.pdf", "source_page": 2,
             "text": "Well Name: KANO-02"},
        ]
        result = build_all_field_evidence(pages)
        item = result["well_name"]
        self.assertEqual(item["verification_status"], "needs_review")

    def test_multiple_missing_fields_are_identified(self):
        pages = [
            {"source_document": "test.pdf", "source_page": 1,
             "text": "Well Name: TAURA-01"}
        ]
        result = build_all_field_evidence(pages)
        for field in ("report_date", "report_number", "operator"):
            self.assertEqual(result[field]["verification_status"], "missing_evidence")

    def test_five_common_abbreviations_are_extracted(self):
        text = (
            "MD: 3000 m\n"
            "ROP: 25 m/hr\n"
            "MW: 1.20 SG\n"
            "WOB: 12 tonnes\n"
            "RPM: 120"
        )
        result = extract_all_ddr_fields(text)
        self.assertEqual(result["measured_depth_m"], 3000.0)
        self.assertEqual(result["rate_of_penetration_m_hr"], 25.0)
        self.assertEqual(result["mud_weight_sg"], 1.20)
        self.assertEqual(result["weight_on_bit_tonnes"], 12.0)
        self.assertEqual(result["rotary_speed_rpm"], 120.0)

    def test_abbreviation_evidence_is_preserved(self):
        pages = [
            {"source_document": "test.pdf", "source_page": 1,
             "text": "MD: 3000 m"}
        ]
        result = build_all_field_evidence(pages)
        item = result["measured_depth_m"]
        self.assertTrue(item["supporting_text"])
        self.assertIn("MD", item["supporting_text"])

    def test_full_and_abbreviated_labels_conflict_require_review(self):
        pages = [
            {"source_document": "test.pdf", "source_page": 1,
             "text": "Mud Weight: 1.20 SG\nMW: 1.35 SG"}
        ]
        result = build_all_field_evidence(pages)
        self.assertEqual(result["mud_weight_sg"]["verification_status"], "needs_review")

    def test_identical_same_page_field_values_remain_unverified(self):
        pages = [
            {"source_document": "test.pdf", "source_page": 1,
             "text": "Mud Weight: 1.20 SG\nMW: 1.20 SG"}
        ]
        result = build_all_field_evidence(pages)
        item = result["mud_weight_sg"]
        self.assertEqual(item["verification_status"], "unverified")
        self.assertGreaterEqual(len(item["additional_occurrences"]), 1)


class TestMalformedLegacyNumericValues(unittest.TestCase):

    def test_malformed_depth_grouping_is_retained_for_review(self):
        pages = [{
            "source_document": "test.pdf",
            "source_page": 1,
            "text": "Measured Depth: 1,23 m"
        }]
        result = extract_depths_with_evidence(pages)

        self.assertEqual(len(result), 1)
        self.assertIsNone(result[0]["value_m"])
        self.assertEqual(
            result[0]["field_label"], "measured_depth"
        )
        self.assertEqual(
            result[0]["supporting_text"], "Measured Depth: 1,23 m"
        )
        self.assertEqual(result[0]["source_document"], "test.pdf")
        self.assertEqual(result[0]["source_page"], 1)
        self.assertEqual(
            result[0]["numeric_parse_status"],
            "invalid_numeric_value"
        )
        self.assertEqual(
            result[0]["verification_status"], "needs_review"
        )
        self.assertEqual(
            result[0]["review_reasons"],
            ["invalid_numeric_value"]
        )

    def test_malformed_safe_depth_grouping_is_retained_for_review(self):
        result = extract_measured_depth_safely(
            "Measured Depth: 1,23 m"
        )

        self.assertEqual(result["occurrence_count"], 1)
        self.assertEqual(result["unique_value_count"], 0)
        self.assertEqual(result["verification_status"], "needs_review")
        self.assertIsNone(result["selected_value_m"])

        occurrence = result["occurrences"][0]
        self.assertIsNone(occurrence["value_m"])
        self.assertEqual(
            occurrence["supporting_text"], "Measured Depth: 1,23 m"
        )
        self.assertEqual(occurrence["character_position"], 0)
        self.assertEqual(
            occurrence["numeric_parse_status"],
            "invalid_numeric_value"
        )
        self.assertEqual(
            occurrence["review_reasons"],
            ["invalid_numeric_value"]
        )

    def test_malformed_md_grouping_is_not_accepted(self):
        result = extract_all_ddr_fields("MD: 1,23 m")
        self.assertIsNone(result["measured_depth_m"])

    def test_malformed_rop_grouping_is_not_accepted(self):
        result = extract_all_ddr_fields("ROP: 1,23 m/hr")
        self.assertIsNone(result["rate_of_penetration_m_hr"])

    def test_signed_negative_depth_is_retained_for_review(self):
        result = extract_measured_depth_safely(
            "Measured Depth: -5 m"
        )

        self.assertEqual(result["occurrence_count"], 1)
        self.assertEqual(result["occurrences"][0]["value_m"], -5.0)
        self.assertEqual(
            result["occurrences"][0]["numeric_parse_status"],
            "valid"
        )
        self.assertEqual(
            result["occurrences"][0]["engineering_plausibility_status"],
            "needs_review"
        )
        self.assertEqual(
            result["occurrences"][0]["review_reasons"],
            ["negative_measured_depth"]
        )
        self.assertEqual(result["verification_status"], "needs_review")
        self.assertIsNone(result["selected_value_m"])

    def test_signed_positive_depth_is_accepted(self):
        result = extract_measured_depth_safely(
            "Measured Depth: +5 m"
        )
        self.assertEqual(result["occurrence_count"], 1)
        self.assertEqual(result["selected_value_m"], 5.0)

    def test_leading_decimal_depth_is_accepted(self):
        result = extract_measured_depth_safely(
            "Measured Depth: .5 m"
        )
        self.assertEqual(result["occurrence_count"], 1)
        self.assertEqual(result["selected_value_m"], 0.5)


class TestNegativeMeasuredDepthPipeline(unittest.TestCase):

    def test_depth_occurrence_is_preserved_but_flagged(self):
        pages = [{
            "source_document": "negative_depth.pdf",
            "source_page": 9,
            "text": "Measured Depth: -125.5 m"
        }]

        result = extract_depths_with_evidence(pages)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["value_m"], -125.5)
        self.assertEqual(result[0]["numeric_parse_status"], "valid")
        self.assertEqual(result[0]["verification_status"], "needs_review")
        self.assertEqual(
            result[0]["engineering_plausibility_status"],
            "needs_review"
        )
        self.assertEqual(result[0]["source_page"], 9)

    def test_negative_depth_is_withheld_in_all_field_evidence(self):
        pages = [{
            "source_document": "negative_depth.pdf",
            "source_page": 9,
            "text": "Measured Depth: -125.5 m"
        }]

        result = build_all_field_evidence(pages)
        depth = result["measured_depth_m"]

        self.assertIsNone(depth["value"])
        self.assertEqual(depth["verification_status"], "needs_review")
        self.assertIn("negative_measured_depth", depth["review_reasons"])
        self.assertEqual(
            depth["supporting_text"],
            "Measured Depth: -125.5 m"
        )
        self.assertEqual(depth["source_page"], 9)
        self.assertEqual(depth["raw_value"], -125.5)
        self.assertEqual(depth["numeric_parse_status"], "valid")
        self.assertEqual(
            depth["engineering_plausibility_status"],
            "needs_review"
        )


class TestCheckpoint4213DRegression(unittest.TestCase):
    """Regression tests for numeric extraction and evidence retention."""

    def _rop_evidence(self, lines):
        return build_all_field_evidence([{
            "source_document": "regression_case.pdf",
            "source_page": 7,
            "text": "\n".join(lines),
        }])["rate_of_penetration_m_hr"]

    def test_negative_rop_is_captured(self):
        result = extract_all_ddr_fields(
            "Rate of Penetration: -2.5 m/hr"
        )
        self.assertEqual(result["rate_of_penetration_m_hr"], -2.5)

    def test_negative_measured_depth_is_captured(self):
        result = extract_all_ddr_fields("Measured Depth: -125.5 m")
        self.assertEqual(result["measured_depth_m"], -125.5)

    def test_malformed_rop_retains_source_evidence_for_review(self):
        evidence = self._rop_evidence([
            "Rate of Penetration: 1,23 m/hr"
        ])
        self.assertIsNone(evidence["value"])
        self.assertEqual(evidence["source_document"], "regression_case.pdf")
        self.assertEqual(evidence["source_page"], 7)
        self.assertEqual(
            evidence["supporting_text"],
            "Rate of Penetration: 1,23 m/hr",
        )
        self.assertEqual(evidence["verification_status"], "needs_review")

    def test_valid_and_malformed_rop_occurrences_require_review(self):
        evidence = self._rop_evidence([
            "Rate of Penetration: 12.5 m/hr",
            "Rate of Penetration: 1,23 m/hr",
        ])
        self.assertIsNone(evidence["value"])
        self.assertEqual(evidence["verification_status"], "needs_review")

        retained_text = [evidence.get("supporting_text")]
        retained_text.extend(
            item.get("supporting_text", "")
            for item in evidence.get("additional_occurrences", [])
        )
        self.assertIn("Rate of Penetration: 12.5 m/hr", retained_text)
        self.assertIn("Rate of Penetration: 1,23 m/hr", retained_text)

class TestLegacyNumericConflictWithholding(unittest.TestCase):
    """Conflicting legacy numeric values must be withheld for review."""

    def test_conflicts_withhold_values_across_all_eight_fields(self):
        cases = [
            ("measured_depth_m",
             "Measured Depth: 100 m", "Measured Depth: 120 m"),
            ("daily_footage_m",
             "Daily Footage: 20 m", "Daily Footage: 25 m"),
            ("rate_of_penetration_m_hr",
             "Rate of Penetration: 10 m/hr",
             "Rate of Penetration: 12 m/hr"),
            ("mud_weight_sg",
             "Mud Weight: 1.20 SG", "Mud Weight: 1.25 SG"),
            ("weight_on_bit_tonnes",
             "Weight on Bit: 10 tonnes", "Weight on Bit: 12 tonnes"),
            ("rotary_speed_rpm",
             "Rotary Speed: 100 RPM", "Rotary Speed: 120 RPM"),
            ("pump_pressure_bar",
             "Pump Pressure: 200 bar", "Pump Pressure: 250 bar"),
            ("npt_hours",
             "NPT Hours: 2.0", "NPT Hours: 3.0"),
        ]

        for field, first_line, second_line in cases:
            with self.subTest(field=field):
                result = build_all_field_evidence([{
                    "source_document": "numeric_conflict_test.pdf",
                    "source_page": 1,
                    "text": first_line + "\n" + second_line,
                }])

                evidence = result[field]

                self.assertIsNone(evidence["value"])
                self.assertEqual(
                    evidence["verification_status"], "needs_review"
                )
                self.assertEqual(len(evidence["additional_occurrences"]), 1)
                self.assertIsNotNone(
                    evidence["additional_occurrences"][0]["value"]
                )
                self.assertEqual(
                    evidence["supporting_text"], first_line
                )
                self.assertEqual(
                    evidence["additional_occurrences"][0]["supporting_text"],
                    second_line,
                )
