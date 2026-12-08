"""Export tidy, Power BI-ready tables and static summary charts."""
import sqlite3
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "pv.db"
OUT = ROOT / "output"

def main():
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    flat = pd.read_sql("""
        SELECT c.case_id, c.receipt_date, c.seriousness, c.outcome, c.reporter_country,
               c.patient_age, c.patient_sex, p.product_name,
               m.pt_name, m.soc_name, e.causality, s.due_date, s.submitted_date
        FROM ae_case c
        LEFT JOIN product p ON p.product_id = c.product_id
        LEFT JOIN ae_event e ON e.case_id = c.case_id
        LEFT JOIN meddra_mock m ON m.llt_code = e.llt_code
        LEFT JOIN submission s ON s.case_id = c.case_id
    """, con)
    flat.to_csv(OUT / "reports" / "powerbi_flat_table.csv", index=False)

    s = pd.read_csv(OUT / "reports" / "validation_summary.csv")
    ax = s.sort_values("count").plot.barh(x="check", y="count", legend=False, figsize=(8, 4.5),
                                          color="#2f6f9f")
    ax.set_title("Data-quality findings by check type (synthetic data)")
    ax.set_xlabel("Findings"); plt.tight_layout()
    plt.savefig(OUT / "figures" / "findings_by_check.png", dpi=150); plt.close()

    flat["month"] = pd.to_datetime(flat["receipt_date"]).dt.to_period("M").astype(str)
    m = flat.drop_duplicates("case_id").groupby(["month", "seriousness"]).size().unstack(fill_value=0)
    m.plot(kind="bar", stacked=True, figsize=(9, 4.5), color=["#9ab8d3", "#c0392b"])
    plt.title("Cases received per month by seriousness (synthetic)")
    plt.ylabel("Cases"); plt.tight_layout()
    plt.savefig(OUT / "figures" / "cases_per_month.png", dpi=150); plt.close()

    sla = pd.read_csv(OUT / "reports" / "sla_compliance.csv")
    ax = sla.plot.bar(x="clock", y="on_time_pct", legend=False, figsize=(5, 4), color="#27ae60")
    ax.set_ylim(0, 100); ax.set_ylabel("% on time"); ax.set_title("Reporting-clock compliance")
    plt.tight_layout(); plt.savefig(OUT / "figures" / "sla_compliance.png", dpi=150); plt.close()
    print("exports done")

if __name__ == "__main__":
    main()
