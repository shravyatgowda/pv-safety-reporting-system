import sqlite3, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import validate

def test_missing_mandatory_detects_null_age():
    df = pd.DataFrame({"case_id": ["A", "B"], "receipt_date": ["2025-01-01"] * 2,
                       "reporter_country": ["IN"] * 2, "patient_age": [30, None],
                       "patient_sex": ["F"] * 2, "seriousness": ["serious"] * 2,
                       "is_fatal_or_life_threatening": [0, 0], "product_id": [1, 1]})
    out = validate.check_missing_mandatory(df)
    assert out == [{"case_id": "B", "check": "MISSING_MANDATORY", "detail": "patient_age"}]

def test_invalid_code_flagged():
    ev = pd.DataFrame({"case_id": ["A"], "llt_code": [99999]})
    dic = pd.DataFrame({"llt_code": [30001]})
    assert validate.check_codes(ev, dic)[0]["check"] == "INVALID_DICTIONARY_CODE"

def test_late_submission_flagged():
    case = pd.DataFrame({"case_id": ["A"], "receipt_date": ["2025-01-01"],
                         "is_fatal_or_life_threatening": [1]})
    sub = pd.DataFrame({"case_id": ["A"], "due_date": ["2025-01-08"],
                        "submitted_date": ["2025-01-12"]})
    assert validate.check_clock(case, sub)[0]["check"] == "LATE_SUBMISSION"
