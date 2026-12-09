# DrillDoc AI — Project 06

## Daily Drilling Report (DDR) Extraction and Evidence Prototype

**Version:** 1.0.0  
**Institution:** Bayero University Kano  
**Department:** Petroleum Engineering  
**Programming Language:** Python  
**Development Status:** Synthetic-data prototype

## 1. Project Overview

DrillDoc AI Project 06 establishes an early PDF extraction and evidence-preservation foundation for Daily Drilling Reports (DDRs). It extracts selected drilling information into structured fields while retaining supporting text, document references, page numbers, measurement units, and verification status.

## 2. Objectives

- Extract text from PDF drilling reports.
- Extract 24 selected DDR fields.
- Normalize explicitly supported measurement units.
- Preserve original values, supporting text, and source-page information.
- Track repeated field occurrences.
- Identify missing evidence.
- Flag conflicting or ambiguous values for human review.
- Maintain permanent automated regression tests.

## 3. Extracted Fields

The current prototype supports 24 fields.

### Original fields — 15

| Field | Output |
|---|---|
| Well Name | `well_name` |
| Report Date | `report_date` |
| Report Number | `report_number` |
| Operator | `operator` |
| Rig Name | `rig_name` |
| Measured Depth | `measured_depth_m` |
| Daily Footage | `daily_footage_m` |
| Rate of Penetration | `rate_of_penetration_m_hr` |
| Mud Weight | `mud_weight_sg` |
| Weight on Bit | `weight_on_bit_tonnes` |
| Rotary Speed | `rotary_speed_rpm` |
| Pump Pressure | `pump_pressure_bar` |
| NPT Hours | `npt_hours` |
| NPT Cause | `npt_cause` |
| Daily Operations | `daily_operations` |

### Priority 1 fields — 9

| Field | Output |
|---|---|
| True Vertical Depth | `true_vertical_depth_m` |
| Hole Size | `hole_size_in` |
| Hole Section | `hole_section` |
| Torque | `torque_knm` |
| Flow Rate | `flow_rate_lpm` |
| Standpipe Pressure | `standpipe_pressure_bar` |
| Bit Size | `bit_size_in` |
| Bit Type | `bit_type` |
| BHA Description | `bha_description` |

## 4. Evidence Preservation and Verification

Extracted evidence can retain the extracted value, source document, source page, supporting text, original value and unit for Priority 1 measurements, canonical unit, conversion status, additional occurrences, verification status, and review reasons.

| Status | Meaning |
|---|---|
| `unverified` | Extracted without independent verification |
| `needs_review` | Ambiguity, parsing concerns, or conflicting evidence requires human review |
| `missing_evidence` | Supporting evidence was not found |

Conflicting occurrences are retained for inspection. An ambiguous or unsupported numeric measurement is not treated as a confirmed engineering value.

### Synthetic sample evidence audit

- Total fields assessed: 24
- Fields with extracted values: 15
- Fields with missing evidence: 9
- Evidence coverage across all fields: 62.5%
- Integrity audit: Passed
- Validation scope: One synthetic DDR document

**Important:** The 62.5% figure represents field coverage, not extraction accuracy.

## 5. Measurement Normalization

Priority 1 numeric fields support explicitly configured unit conversions.

- TVD: metres, kilometres, and feet to metres.
- Hole size and bit size: inches and millimetres to inches.
- Torque: supported N.m, kN.m, and ft.lbf representations to kN.m.
- Flow rate: supported L/min and GPM representations to L/min.
- Standpipe pressure: supported bar, kPa, MPa, and psi representations to bar.

The parser does not intentionally guess a missing or unsupported unit. Such cases are flagged for review. Only units explicitly implemented in the parser are supported.

## 6. Technology

- Python
- PyMuPDF
- Regular expressions
- Python unit-conversion utilities
- pytest

## 7. Project Structure

```text
DrillDoc_AI_Project_06/
├── src/
│   ├── __init__.py
│   ├── extraction.py
│   └── priority1_fields.py
├── tests/
│   ├── __init__.py
│   ├── test_extraction.py
│   ├── test_priority1_fields.py
│   ├── test_priority1_evidence.py
│   └── test_evidence_traceability_report.py
├── data/
│   └── raw/
│       └── sample_ddr.pdf
├── reports/
│   └── benchmarks/
│       ├── extraction_module_test_report.json
│       ├── evidence_traceability_report.json
│       ├── priority_1_extraction_specification.json
│       └── ddr_field_gap_register.json
├── requirements.txt
└── README.md
```

Additional recovery manifests and backup files may be present.

## 8. Installation

From the project root:

```bash
pip install -r requirements.txt
```

## 9. Running Tests

Run the complete current regression suite:

```bash
python -m pytest -v tests
```

### Current synthetic regression baseline

| Metric | Result |
|---|---:|
| Total tests | 61 |
| Passed | 61 |
| Failed | 0 |
| Errors | 0 |
| Additional subtests | 72 |

All 61 tests passed in the latest recorded regression run. The earlier 55-test baseline is preserved in the benchmark history.


### Benchmark Records

**Priority 1 implementation record:** `reports/benchmarks/priority_1_extraction_specification.json`

The project maintains the following benchmark and validation records:

- `extraction_module_test_report.json`
- `evidence_traceability_report.json`
- `priority_1_extraction_specification.json`
- `ddr_field_gap_register.json`

These records document regression testing, extraction specifications, field coverage, evidence traceability, and known extraction gaps.

## 10. Current Capabilities

1. PDF page-text extraction.
2. Extraction of 15 original DDR fields.
3. Integration of 9 additional Priority 1 fields.
4. Supported measurement-unit normalization.
5. Source-page and supporting-text preservation.
6. Repeated-occurrence tracking.
7. Conflict detection and review flags.
8. Identification of missing evidence.
9. Detection of ambiguous, unsupported, or invalid numeric measurements.
10. Automated regression testing with 61 passing tests and 72 subtests in the latest recorded run.

## 11. Limitations

- The current prototype primarily relies on labelled PDF text and regular expressions.
- The available sample report is synthetic.
- Multiple real-world DDR layouts have not been comprehensively evaluated.
- OCR for scanned PDFs has not been implemented.
- Complex tables, handwriting, and embedded-image extraction are not established capabilities.
- Supported unit conversions are limited to those explicitly implemented.
- Extracted values are not independently approved engineering measurements.
- Synthetic regression tests do not establish real-world extraction accuracy.
- Production readiness, enterprise security, and operational reliability have not been established.

This prototype is not an autonomous drilling decision or operational control system. It is an early document-processing and decision-support foundation.

## 12. Real-World Validation Requirements

1. Obtain a legally usable collection of representative DDR documents.
2. Manually label ground-truth fields.
3. Independently review labels with suitably qualified reviewers.
4. Maintain an untouched evaluation dataset.
5. Measure field-level extraction performance.
6. Perform numerical error analysis.
7. Verify source-page and supporting-text traceability.
8. Evaluate different report layouts and operators.
9. Document failure cases and human-review requirements.

Development documents must be used only where their owners' permissions and applicable licences allow it.

## 13. Planned Development

1. Expand testing across different DDR formats.
2. Obtain and manually label appropriately licensed real-world documents.
3. Establish a reproducible benchmark.
4. Measure field-level extraction performance.
5. Improve parsing and evidence handling.
6. Add OCR where justified.
7. Develop NLP and LLM-assisted extraction.
8. Introduce evidence-grounded retrieval and evaluation.
9. Build a reproducible prototype demonstration.

## 14. Long-Term Vision

Project 06 is an early technical foundation for DrillDoc AI. The long-term objective is to help drilling professionals convert operational documents into structured, traceable, decision-ready information.

Future commercial deployment will depend on demonstrated technical performance, customer validation, data rights, security, and operational requirements.

---

**DrillDoc AI — Project 06**  
*Daily Drilling Report Extraction and Evidence Prototype*
