"""PDF and drilling-report extraction functions."""

import os
import re
import math

import pymupdf


def extract_pdf_pages(pdf_path):
    """Extract text from every page of a PDF with source metadata."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    document = pymupdf.open(pdf_path)
    extracted_pages = []
    try:
        for page_index, page in enumerate(document):
            extracted_pages.append({
                "source_document": os.path.basename(pdf_path),
                "source_page": page_index + 1,
                "text": page.get_text("text").strip()
            })
    finally:
        document.close()
    return extracted_pages


def extract_depths_with_evidence(pages):
    """Extract current and previous measured depths with evidence."""
    pattern = re.compile(
        r"(?<!Previous )Measured Depth:\s*([\d,.]+)\s*m"
        r"|Previous Measured Depth:\s*([\d,.]+)\s*m",
        re.IGNORECASE
    )
    results = []
    for page in pages:
        for match in pattern.finditer(page["text"]):
            if match.group(2):
                value = match.group(2)
                label = "previous_measured_depth"
            else:
                value = match.group(1)
                label = "measured_depth"
            results.append({
                "value_m": float(value.replace(",", "")),
                "field_label": label,
                "supporting_text": match.group(0),
                "source_document": page["source_document"],
                "source_page": page["source_page"],
                "verification_status": "unverified"
            })
    return results


def extract_all_ddr_fields(page_text):
    """Extract 15 labelled DDR fields, including common abbreviations."""

    patterns = {
        "well_name": r"Well Name:\s*(.+)",
        "report_date": r"Report Date:\s*(.+)",
        "report_number": r"Report Number:\s*(.+)",
        "operator": r"Operator:\s*(.+)",
        "rig_name": r"Rig Name:\s*(.+)",
        "measured_depth_m":
            r"(?:Measured\s+Depth|MD):\s*([\d,.]+)\s*(km|m|ft)\b",
        "daily_footage_m": r"Daily Footage:\s*([\d,.]+)\s*m",
        "rate_of_penetration_m_hr":
            r"(?:Rate of Penetration|ROP):\s*([\d,.]+)\s*m/hr",
        "mud_weight_sg":
            r"(?:Mud Weight|MW):\s*([\d,.]+)\s*SG",
        "weight_on_bit_tonnes":
            r"(?:Weight on Bit|WOB):\s*([\d,.]+)\s*tonnes",
        "rotary_speed_rpm":
            r"(?:Rotary Speed|RPM):\s*([\d,.]+)\s*(?:RPM)?",
        "pump_pressure_bar": r"Pump Pressure:\s*([\d,.]+)\s*bar",
        "npt_hours": r"NPT Hours:\s*([\d,.]+)",
        "npt_cause": r"NPT Cause:\s*(.+)",
        "daily_operations": r"DAILY OPERATIONS\s*\n([\s\S]+)"
    }

    numeric_fields = {
        "measured_depth_m", "daily_footage_m",
        "rate_of_penetration_m_hr", "mud_weight_sg",
        "weight_on_bit_tonnes", "rotary_speed_rpm",
        "pump_pressure_bar", "npt_hours"
    }

    results = {}

    for field, pattern in patterns.items():
        match = re.search(pattern, page_text, re.IGNORECASE)

        if not match:
            results[field] = None
            continue

        if field == "measured_depth_m":
            value = float(match.group(1).replace(",", ""))
            unit = match.group(2).lower()
            conversions = {"m": 1.0, "km": 1000.0, "ft": 0.3048}
            value *= conversions[unit]
        else:
            value = match.group(1).strip()

            if field in numeric_fields:
                value = float(value.replace(",", ""))

        results[field] = value

    return results

def extract_measured_depth_safely(page_text):
    """Preserve measured-depth occurrences and flag conflicting values."""
    pattern = re.compile(
        r"(?<!Previous )Measured Depth:\s*([\d,.]+)\s*m",
        re.IGNORECASE
    )
    occurrences = []
    for match in pattern.finditer(page_text):
        value = float(match.group(1).replace(",", ""))
        occurrences.append({
            "value_m": value,
            "supporting_text": match.group(0),
            "character_position": match.start()
        })
    unique_values = {item["value_m"] for item in occurrences}
    if not occurrences:
        status = "missing"
    elif len(unique_values) > 1:
        status = "needs_review"
    else:
        status = "verified_candidate"
    return {
        "occurrences": occurrences,
        "occurrence_count": len(occurrences),
        "unique_value_count": len(unique_values),
        "verification_status": status,
        "selected_value_m": (
            occurrences[0]["value_m"]
            if status == "verified_candidate" else None
        )
    }




def build_all_field_evidence(pages):
    """Build evidence for legacy and Priority 1 DDR fields."""

    try:
        from .priority1_fields import FIELD_CONFIG, parse_priority1_field
    except ImportError:
        from priority1_fields import FIELD_CONFIG, parse_priority1_field

    label_patterns = {
        "well_name": r"Well Name",
        "report_date": r"Report Date",
        "report_number": r"Report Number",
        "operator": r"Operator",
        "rig_name": r"Rig Name",
        "measured_depth_m": r"Measured\s+Depth|MD",
        "daily_footage_m": r"Daily Footage",
        "rate_of_penetration_m_hr": r"Rate of Penetration|ROP",
        "mud_weight_sg": r"Mud Weight|MW",
        "weight_on_bit_tonnes": r"Weight on Bit|WOB",
        "rotary_speed_rpm": r"Rotary Speed|RPM",
        "pump_pressure_bar": r"Pump Pressure",
        "npt_hours": r"NPT Hours",
        "npt_cause": r"NPT Cause",
    }

    all_fields = (
        list(label_patterns)
        + ["daily_operations"]
        + list(FIELD_CONFIG)
    )
    results = {}

    def equivalent(field, first, second):
        if isinstance(first, (int, float)) and isinstance(second, (int, float)):
            tolerance = 0.01 if field in {
                "measured_depth_m", "daily_footage_m",
                "true_vertical_depth_m", "hole_size_in"
            } else 0.000001

            return math.isclose(
                float(first),
                float(second),
                rel_tol=1e-9,
                abs_tol=tolerance
            )

        return (
            " ".join(str(first).split()).casefold()
            ==
            " ".join(str(second).split()).casefold()
        )

    def add_occurrence(field, occurrence):
        if field not in results:
            results[field] = {
                **occurrence,
                "verification_status": "unverified",
                "additional_occurrences": []
            }
        else:
            results[field]["additional_occurrences"].append(occurrence)

            first_value = results[field].get("value")
            new_value = occurrence.get("value")

            if first_value is not None and new_value is not None:
                if not equivalent(field, new_value, first_value):
                    results[field]["verification_status"] = "needs_review"

        if results[field].get("review_reasons") is None:
            results[field]["review_reasons"] = []

        for reason in occurrence.get("review_reasons", []):
            if reason not in results[field]["review_reasons"]:
                results[field]["review_reasons"].append(reason)

        # Numeric evidence with any unresolved unit or parsing issue
        # must not expose a consolidated engineering value.
        if results[field].get("review_reasons"):
            results[field]["verification_status"] = "needs_review"

            if field in FIELD_CONFIG and FIELD_CONFIG[field]["type"] == "numeric":
                results[field]["value"] = None

        elif results[field]["verification_status"] == "needs_review":
            # Preserve conflicts for human review.
            pass

    # Existing 15 fields: preserve the original extraction behaviour.
    for field_page in pages:
        page_text = field_page["text"]

        for field, label_pattern in label_patterns.items():
            line_pattern = rf"(?im)^\s*(?:{label_pattern})\s*:\s*.*$"

            for match in re.finditer(line_pattern, page_text):
                supporting_text = match.group(0).strip()
                parsed = extract_all_ddr_fields(supporting_text)
                value = parsed.get(field)

                if value is None:
                    continue

                add_occurrence(field, {
                    "value": value,
                    "source_document": field_page["source_document"],
                    "source_page": field_page["source_page"],
                    "supporting_text": supporting_text
                })

        # New nine Priority 1 engineering fields.
        for field, config in FIELD_CONFIG.items():
            aliases = "|".join(
                re.escape(label) for label in config["labels"]
            )
            line_pattern = rf"(?im)^\s*(?:{aliases})\s*:\s*.*$"

            for match in re.finditer(line_pattern, page_text):
                supporting_text = match.group(0).strip()
                parsed = parse_priority1_field(field, supporting_text)

                status = parsed["unit_conversion_status"]
                canonical_value = parsed["canonical_value"]

                review_reasons = []
                if config["type"] == "numeric" and canonical_value is None:
                    review_reasons.append(status)

                occurrence = {
                    "value": canonical_value,
                    "raw_value": parsed["raw_value"],
                    "raw_unit": parsed["raw_unit"],
                    "canonical_unit": parsed["canonical_unit"],
                    "unit_conversion_status": status,
                    "source_document": field_page["source_document"],
                    "source_page": field_page["source_page"],
                    "supporting_text": supporting_text,
                    "review_reasons": review_reasons
                }

                add_occurrence(field, occurrence)

        operations_match = re.search(
            r"DAILY OPERATIONS\s*\n(.*?)(?=\n[A-Z][A-Z ]{3,}\s*$|\Z)",
            page_text,
            re.IGNORECASE | re.DOTALL | re.MULTILINE
        )

        if operations_match:
            description = operations_match.group(1).strip()

            if description:
                add_occurrence("daily_operations", {
                    "value": description,
                    "source_document": field_page["source_document"],
                    "source_page": field_page["source_page"],
                    "supporting_text": description
                })

    for field in all_fields:
        if field not in results:
            results[field] = {
                "value": None,
                "source_document": None,
                "source_page": None,
                "supporting_text": None,
                "verification_status": "missing_evidence",
                "additional_occurrences": []
            }

            if field in FIELD_CONFIG:
                results[field].update({
                    "raw_value": None,
                    "raw_unit": None,
                    "canonical_unit": FIELD_CONFIG[field].get("canonical_unit"),
                    "unit_conversion_status": "missing_evidence",
                    "review_reasons": []
                })

    return results
