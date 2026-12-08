# Data dictionary

| Table | Purpose |
|---|---|
| `ae_case` | One row per case: receipt date, reporter, patient, seriousness, outcome |
| `ae_event` | Reactions per case, coded to a dictionary LLT; causality |
| `submission` | Regulatory due/submitted dates and authority |
| `product` | Suspect product |
| `meddra_mock` | **Mock** SOC/PT/LLT dictionary (not real MedDRA) |

Clocks: fatal / life-threatening serious cases = 7 days; other serious = 15 days
(from receipt date), as a simplified model of expedited reporting.
