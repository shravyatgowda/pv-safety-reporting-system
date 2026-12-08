# Pharmacovigilance & Adverse Event Safety Reporting System

A portfolio project that models drug-safety case handling: a relational schema inspired by
Argus-style safety databases, automated data-quality validation, reporting-clock (7-day /
15-day) compliance tracking, simplified E2B-style XML validation, and Power BI-ready exports.

> **Disclaimers**
> - All cases are **synthetic** (1,614 cases incl. 14 injected duplicates). Nothing here is real patient data.
> - `meddra_mock` is a **mock dictionary**, not MedDRA (licensed). It mimics the SOC/PT/LLT hierarchy only.
> - The XML check is a **simplified approximation** of ICH E2B(R3), not the official schema. Do not use for real submissions.
> - `plsql/` is Oracle-syntax reference code that was **not executed** here; the runnable demo uses SQLite + Python.

## Run it
```bash
pip install -r requirements.txt
./run_all.sh
```

## What gets validated
| Check | Findings (synthetic data) |
|---|---|
| Missing mandatory fields | 105 |
| Invalid dictionary codes | 22 |
| Missing event onset dates | 15 |
| Possible duplicate cases | 12 |
| Late submissions | 53 |
| Overdue, not submitted | 16 |

Reporting-clock compliance: 15-day cases 91.1% on time (471 cases); 7-day cases 91.7% on time (132 cases).
Simplified XML validation: 1,497 of 1,614 cases pass; 117 fail (mostly the injected missing-field defects).

## Structure
```
sql/schema.sql              schema (SQLite)
plsql/validation_procedures.sql   Oracle PL/SQL equivalents (reference)
src/generate_data.py        synthetic data + injected defects
src/validate.py             data-quality + SLA checks
src/e2b_xml.py              simplified E2B-style XML build + validation
src/dashboard_export.py     Power BI flat table + charts
data/raw  data/processed    CSVs, SQLite DB, 25 sample XML files
output/reports  output/figures
tests/  docs/DATA_DICTIONARY.md
```

## Power BI
Load `output/reports/powerbi_flat_table.csv` and build: cases per month by seriousness,
late submissions by authority, top reactions by SOC, and a compliance gauge from `sla_compliance.csv`.

## License
MIT
