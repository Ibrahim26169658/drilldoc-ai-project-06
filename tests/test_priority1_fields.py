"""Regression tests for Priority 1 DDR engineering fields."""

import unittest

from src.priority1_fields import parse_priority1_field


class TestPriority1FieldParsing(unittest.TestCase):

    def test_tvd_kilometres_to_metres(self):
        result = parse_priority1_field(
            "true_vertical_depth_m", "TVD: 2.5 km"
        )
        self.assertAlmostEqual(result["canonical_value"], 2500.0)
        self.assertEqual(result["canonical_unit"], "m")

    def test_tvd_feet_to_metres(self):
        result = parse_priority1_field(
            "true_vertical_depth_m", "True Vertical Depth: 8202.1 ft"
        )
        self.assertAlmostEqual(
            result["canonical_value"], 2500.00008, places=4
        )

    def test_hole_size_mm_to_inches(self):
        result = parse_priority1_field(
            "hole_size_in", "Hole Size: 311.15 mm"
        )
        self.assertAlmostEqual(result["canonical_value"], 12.25)

    def test_hole_diameter_alias(self):
        result = parse_priority1_field(
            "hole_size_in", "Hole Diameter: 311.15 mm"
        )
        self.assertAlmostEqual(result["canonical_value"], 12.25)

    def test_hole_section_text(self):
        result = parse_priority1_field(
            "hole_section", "Section: 12-1/4 inch section"
        )
        self.assertEqual(
            result["canonical_value"], "12-1/4 inch section"
        )

    def test_torque_newton_metres_to_kilonewton_metres(self):
        result = parse_priority1_field(
            "torque_knm", "Torque: 25000 N.m"
        )
        self.assertAlmostEqual(result["canonical_value"], 25.0)

    def test_torque_foot_pounds_to_kilonewton_metres(self):
        result = parse_priority1_field(
            "torque_knm", "Rotary Torque: 10000 ft.lbf"
        )
        self.assertAlmostEqual(
            result["canonical_value"], 13.55817948
        )

    def test_flow_gpm_to_litres_per_minute(self):
        result = parse_priority1_field(
            "flow_rate_lpm", "Flow Rate: 500 gpm"
        )
        self.assertAlmostEqual(
            result["canonical_value"], 1892.705892
        )

    def test_pump_flow_rate_alias(self):
        result = parse_priority1_field(
            "flow_rate_lpm", "Pump Flow Rate: 500 gpm"
        )
        self.assertAlmostEqual(
            result["canonical_value"], 1892.705892
        )

    def test_spp_psi_to_bar(self):
        result = parse_priority1_field(
            "standpipe_pressure_bar", "SPP: 3000 psi"
        )
        self.assertAlmostEqual(
            result["canonical_value"], 206.8427187
        )

    def test_standpipe_pressure_kpa_to_bar(self):
        result = parse_priority1_field(
            "standpipe_pressure_bar",
            "Standpipe Pressure: 20000 kPa"
        )
        self.assertAlmostEqual(result["canonical_value"], 200.0)

    def test_bit_size_mm_to_inches(self):
        result = parse_priority1_field(
            "bit_size_in", "Bit Size: 311.15 mm"
        )
        self.assertAlmostEqual(result["canonical_value"], 12.25)

    def test_bit_description_text(self):
        result = parse_priority1_field(
            "bit_type", "Bit Description: PDC"
        )
        self.assertEqual(result["canonical_value"], "PDC")

    def test_bottom_hole_assembly_alias(self):
        result = parse_priority1_field(
            "bha_description",
            "Bottom Hole Assembly: Motor, MWD and stabilizer"
        )
        self.assertEqual(
            result["canonical_value"], "Motor, MWD and stabilizer"
        )

    def test_missing_unit_is_not_normalized(self):
        result = parse_priority1_field(
            "torque_knm", "Torque: 25000"
        )
        self.assertIsNone(result["canonical_value"])
        self.assertEqual(
            result["unit_conversion_status"], "unit_missing"
        )

    def test_unsupported_unit_is_not_normalized(self):
        result = parse_priority1_field(
            "torque_knm", "Torque: 25000 kg.m"
        )
        self.assertIsNone(result["canonical_value"])
        self.assertEqual(
            result["unit_conversion_status"], "unsupported_unit"
        )

    def test_invalid_numeric_value_is_rejected(self):
        result = parse_priority1_field(
            "bit_size_in", "Bit Size: unknown mm"
        )
        self.assertIsNone(result["canonical_value"])
        self.assertEqual(
            result["unit_conversion_status"],
            "invalid_numeric_value"
        )

    def test_source_text_is_preserved(self):
        source = "TVD: 2.5 km"
        result = parse_priority1_field(
            "true_vertical_depth_m", source
        )
        self.assertEqual(result["supporting_text"], source)
        self.assertEqual(result["raw_value"], 2.5)
        self.assertEqual(result["raw_unit"], "km")

    def test_unknown_field_raises_error(self):
        with self.assertRaises(KeyError):
            parse_priority1_field("unknown_field", "Unknown: 10")


if __name__ == "__main__":
    unittest.main()
