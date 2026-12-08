"""Data-quality and compliance validation over the safety database.

Checks: mandatory fields, duplicate cases, invalid dictionary codes,
reporting-clock (7-day / 15-day) breaches, and orphan records.
"""
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "pv.db"
OUT = ROOT / "output" / "reports"

MANDATORY_CASE = ["receipt_date", "reporter_country", "patient_age", "patient_sex",
                  "seriousness", "is_fatal_or_life_threatening", "product_id"]

def load(con):
    return {t: pd.read_sql(f"SELECT * FROM {t}", con)
            for t in ["ae_case", "ae_event", "submission", "meddra_mock"]}

def check_missing_mandatory(case):
    rows = []
    for col in MANDATORY_CASE:
        bad = case[case[col].isna()]
        for cid in bad["case_id"]:
            rows.append({"case_id": cid, "check": "MISSING_MANDATORY", "detail": col})
    return rows

def check_duplicates(case):
    key = ["receipt_date", "reporter_country", "patient_age", "patient_sex",
           "product_id", "outcome", "seriousness"]
    sub = case.dropna(subset=key)
    dup = sub[sub.duplicated(key, keep=False)].sort_values(key)
    rows = []
    for _, g in dup.groupby(key):
        ids = list(g["case_id"])
        for cid in ids[1:]:
            rows.append({"case_id": cid, "check": "POSSIBLE_DUPLICATE",
                         "detail": f"matches {ids[0]}"})
    return rows

def check_codes(event, dic):
    bad = event[~event["llt_code"].isin(dic["llt_code"])]
    return [{"case_id": r.case_id, "check": "INVALID_DICTIONARY_CODE",
             "detail": f"llt_code={r.llt_code}"} for r in bad.itertuples()]

def check_missing_onset(event):
    return [{"case_id": r.case_id, "check": "MISSING_ONSET_DATE", "detail": f"event_id={r.event_id}"}
            for r in event[event["onset_date"].isna()].itertuples()]

def check_orphans(case, event, sub):
    rows = []
    ids = set(case["case_id"])
    for r in event[~event["case_id"].isin(ids)].itertuples():
        rows.append({"case_id": r.case_id, "check": "ORPHAN_EVENT", "detail": f"event_id={r.event_id}"})
    for r in sub[~sub["case_id"].isin(ids)].itertuples():
        rows.append({"case_id": r.case_id, "check": "ORPHAN_SUBMISSION", "detail": ""})
    return rows

def check_clock(case, sub):
    s = sub.merge(case[["case_id", "receipt_date", "is_fatal_or_life_threatening"]], on="case_id")
    s["due"] = pd.to_datetime(s["due_date"]); s["sent"] = pd.to_datetime(s["submitted_date"])
    today = pd.Timestamp("2026-01-31")  # fixed reference date => reproducible
    rows = []
    for r in s.itertuples():
        if pd.isna(r.sent):
            if r.due < today:
                rows.append({"case_id": r.case_id, "check": "OVERDUE_NOT_SUBMITTED",
                             "detail": f"due {r.due_date}"})
        elif r.sent > r.due:
            rows.append({"case_id": r.case_id, "check": "LATE_SUBMISSION",
                         "detail": f"{(r.sent - r.due).days}d late (due {r.due_date})"})
    return rows

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB); t = load(con)
    findings = []
    findings += check_missing_mandatory(t["ae_case"])
    findings += check_duplicates(t["ae_case"])
    findings += check_codes(t["ae_event"], t["meddra_mock"])
    findings += check_missing_onset(t["ae_event"])
    findings += check_orphans(t["ae_case"], t["ae_event"], t["submission"])
    findings += check_clock(t["ae_case"], t["submission"])
    df = pd.DataFrame(findings).sort_values(["check", "case_id"])
    df.to_csv(OUT / "validation_findings.csv", index=False)
    summary = df.groupby("check").size().rename("count").reset_index()
    summary.to_csv(OUT / "validation_summary.csv", index=False)

    sub = t["submission"].merge(t["ae_case"][["case_id", "is_fatal_or_life_threatening"]], on="case_id")
    sub["clock"] = sub["is_fatal_or_life_threatening"].map({1: "7-day", 0: "15-day"}).fillna("unknown")
    sub["late"] = (pd.to_datetime(sub["submitted_date"]) > pd.to_datetime(sub["due_date"]))
    sla = sub.groupby("clock").agg(cases=("case_id", "count"), late=("late", "sum")).reset_index()
    sla["on_time_pct"] = (100 * (1 - sla["late"] / sla["cases"])).round(1)
    sla.to_csv(OUT / "sla_compliance.csv", index=False)
    print(summary.to_string(index=False)); print(); print(sla.to_string(index=False))
    return df

if __name__ == "__main__":
    main()
