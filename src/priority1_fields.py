"""Priority 1 DDR engineering-field parsing and unit normalization."""

import re


FIELD_CONFIG = {
    "true_vertical_depth_m": {
        "labels": ["True Vertical Depth", "TVD"],
        "type": "numeric",
        "canonical_unit": "m",
        "units": {
            "m": 1.0,
            "km": 1000.0,
            "ft": 0.3048,
        },
    },
    "hole_size_in": {
        "labels": ["Hole Size", "Hole Diameter"],
        "type": "numeric",
        "canonical_unit": "in",
        "units": {
            "in": 1.0,
            "inch": 1.0,
            "inches": 1.0,
            "mm": 1.0 / 25.4,
        },
    },
    "hole_section": {
        "labels": ["Hole Section", "Section"],
        "type": "text",
        "canonical_unit": None,
    },
    "torque_knm": {
        "labels": ["Torque", "Rotary Torque"],
        "type": "numeric",
        "canonical_unit": "kN.m",
        "units": {
            "kn.m": 1.0,
            "kn-m": 1.0,
            "n.m": 0.001,
            "n-m": 0.001,
            "ft.lbf": 0.001355817948,
            "ft-lbf": 0.001355817948,
        },
    },
    "flow_rate_lpm": {
        "labels": ["Flow Rate", "Pump Flow Rate"],
        "type": "numeric",
        "canonical_unit": "L/min",
        "units": {
            "l/min": 1.0,
            "lpm": 1.0,
            "gpm": 3.785411784,
        },
    },
    "standpipe_pressure_bar": {
        "labels": ["Standpipe Pressure", "SPP"],
        "type": "numeric",
        "canonical_unit": "bar",
        "units": {
            "bar": 1.0,
            "kpa": 0.01,
            "mpa": 10.0,
            "psi": 0.0689475729,
        },
    },
    "bit_size_in": {
        "labels": ["Bit Size", "Drill Bit Size"],
        "type": "numeric",
        "canonical_unit": "in",
        "units": {
            "in": 1.0,
            "inch": 1.0,
            "inches": 1.0,
            "mm": 1.0 / 25.4,
        },
    },
    "bit_type": {
        "labels": ["Bit Type", "Bit Description"],
        "type": "text",
        "canonical_unit": None,
    },
    "bha_description": {
        "labels": ["BHA Description", "Bottom Hole Assembly"],
        "type": "text",
        "canonical_unit": None,
    },
}


def parse_priority1_field(field, supporting_text):
    """Parse one labelled field while preserving source evidence."""

    if field not in FIELD_CONFIG:
        raise KeyError(f"Unsupported Priority 1 field: {field}")

    config = FIELD_CONFIG[field]
    label_pattern = "|".join(
        re.escape(label) for label in config["labels"]
    )

    match = re.fullmatch(
        rf"\s*(?:{label_pattern})\s*:\s*(.*?)\s*",
        supporting_text,
        flags=re.IGNORECASE,
    )

    if not match:
        return None

    raw_text = match.group(1).strip()

    result = {
        "field": field,
        "raw_value": raw_text,
        "raw_unit": None,
        "canonical_value": None,
        "canonical_unit": config["canonical_unit"],
        "unit_conversion_status": "not_required",
        "supporting_text": supporting_text.strip(),
    }

    if not raw_text:
        result["unit_conversion_status"] = "empty_value"
        return result

    if config["type"] == "text":
        result["canonical_value"] = raw_text
        return result

    number_match = re.fullmatch(
        r"([+-]?(?:\d+(?:,\d{3})*|\d*)(?:\.\d+)?)\s*(.*?)",
        raw_text,
    )

    if not number_match or not number_match.group(1):
        result["unit_conversion_status"] = "invalid_numeric_value"
        return result

    numeric_value = float(number_match.group(1).replace(",", ""))
    raw_unit = number_match.group(2).strip()

    result["raw_value"] = numeric_value
    result["raw_unit"] = raw_unit or None

    if not raw_unit:
        result["unit_conversion_status"] = "unit_missing"
        return result

    normalized_unit = raw_unit.casefold()
    normalized_unit = normalized_unit.replace(" ", "")

    conversion_table = config["units"]

    if normalized_unit not in conversion_table:
        result["unit_conversion_status"] = "unsupported_unit"
        return result

    result["canonical_value"] = (
        numeric_value * conversion_table[normalized_unit]
    )
    result["unit_conversion_status"] = (
        "not_required"
        if conversion_table[normalized_unit] == 1.0
        else "converted"
    )

    return result
