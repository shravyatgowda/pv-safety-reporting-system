"""Generate a fully synthetic safety-case dataset (1,500+ cases) with
deliberately injected data-quality defects so the validators have work to do.

All names, codes and cases are fictional. The dictionary is a MOCK stand-in for
MedDRA (which is licensed and cannot be redistributed).
"""
import random, sqlite3, csv
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "processed" / "pv.db"
random.seed(42)

SOCS = {1001: "Gastrointestinal disorders (mock)", 1002: "Nervous system disorders (mock)",
        1003: "Skin disorders (mock)", 1004: "Cardiac disorders (mock)",
        1005: "Respiratory disorders (mock)", 1006: "General disorders (mock)"}
PTS = [  # pt_code, pt_name, soc_code, [llt names]
    (2001, "Nausea", 1001, ["Feeling sick", "Nausea"]),
    (2002, "Vomiting", 1001, ["Vomiting", "Emesis"]),
    (2003, "Headache", 1002, ["Headache", "Head pain"]),
    (2004, "Dizziness", 1002, ["Dizziness", "Light-headedness"]),
    (2005, "Rash", 1003, ["Rash", "Skin eruption"]),
    (2006, "Pruritus", 1003, ["Itching", "Pruritus"]),
    (2007, "Palpitations", 1004, ["Palpitations", "Heart racing"]),
    (2008, "Arrhythmia", 1004, ["Arrhythmia", "Irregular heartbeat"]),
    (2009, "Dyspnoea", 1005, ["Dyspnoea", "Shortness of breath"]),
    (2010, "Fatigue", 1006, ["Fatigue", "Tiredness"]),
    (2011, "Pyrexia", 1006, ["Pyrexia", "Fever"]),
    (2012, "Anaphylaxis", 1006, ["Anaphylaxis", "Anaphylactic reaction"]),
]
PRODUCTS = [(1, "Zentrovir 50mg", "tablet"), (2, "Cardiolex 10mg", "tablet"),
            (3, "Respira-Neb", "solution"), (4, "Dermacalm", "cream"),
            (5, "Infuzol IV", "injection"), (6, "Gastrofix 20mg", "capsule")]
COUNTRIES = ["IN", "US", "DE", "FR", "BR", "JP", "GB"]
SEVERE_PTS = {2008, 2009, 2012}

def d(x): return x.isoformat() if x else None

def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists(): DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    con.execute("PRAGMA foreign_keys = OFF")  # injected defects must be insertable
    llt_rows, llt = [], 30000
    llt_by_pt = {}
    for pt, ptn, soc, llts in PTS:
        for name in llts:
            llt += 1
            llt_rows.append((llt, name, pt, ptn, soc, SOCS[soc]))
            llt_by_pt.setdefault(pt, []).append(llt)
    con.executemany("INSERT INTO meddra_mock VALUES (?,?,?,?,?,?)", llt_rows)
    con.executemany("INSERT INTO product VALUES (?,?,?)", PRODUCTS)

    n_cases, start = 1600, date(2025, 1, 1)
    cases, events, subs = [], [], []
    eid = 0
    for i in range(1, n_cases + 1):
        cid = f"SYN-2025-{i:05d}"
        receipt = start + timedelta(days=random.randint(0, 330))
        n_ev = random.choices([1, 2, 3], [0.65, 0.27, 0.08])[0]
        pts = random.sample(PTS, n_ev)
        severe = any(p[0] in SEVERE_PTS for p in pts) and random.random() < 0.7
        serious = "serious" if (severe or random.random() < 0.18) else "non-serious"
        fatal_lt = 1 if (severe and random.random() < 0.35) else 0
        outcome = random.choices(["recovered", "recovering", "not recovered", "fatal", "unknown"],
                                 [.45, .25, .15, .03, .12])[0]
        if fatal_lt and outcome != "fatal" and random.random() < .5: outcome = "fatal"
        cases.append([cid, d(receipt), random.choice(["spontaneous", "literature", "study"]),
                      random.choice(["HCP", "consumer", "other"]), random.choice(COUNTRIES),
                      random.randint(2, 92), random.choice(["M", "F"]), outcome, serious,
                      fatal_lt, f"Synthetic narrative for {cid}.", random.choice(PRODUCTS)[0]])
        for p in pts:
            eid += 1
            onset = receipt - timedelta(days=random.randint(1, 40))
            events.append([eid, cid, random.choice(llt_by_pt[p[0]]), d(onset),
                           random.choice(["related", "possibly related", "unrelated"])])
        if serious == "serious":
            due = receipt + timedelta(days=7 if fatal_lt else 15)
            late = random.random() < 0.09
            subd = due + timedelta(days=random.randint(1, 6)) if late else \
                   receipt + timedelta(days=random.randint(1, (7 if fatal_lt else 15)))
            if random.random() < 0.04: subd = None  # not yet submitted
            subs.append([cid, d(due), d(subd), random.choice(["FDA", "EMA", "CDSCO", "PMDA"])])

    # ---- inject defects (so validators have something to find) ----
    for _ in range(40): random.choice(cases)[5] = None            # missing age
    for _ in range(25): random.choice(cases)[6] = None            # missing sex
    for _ in range(20): random.choice(cases)[9] = None            # missing fatal/LT flag
    for _ in range(18): random.choice(cases)[4] = None            # missing country
    for _ in range(22): random.choice(events)[2] = 99999          # invalid LLT code
    for _ in range(15): random.choice(events)[3] = None           # missing onset
    dupe_src = random.sample(cases, 14)

    con.executemany("INSERT INTO ae_case VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", cases)
    # duplicates represented as separate rows under a "dup" case id referencing same facts
    dup_rows = []
    for k, c in enumerate(dupe_src, 1):
        r = list(c); r[0] = f"SYN-2025-D{k:04d}"; dup_rows.append(r)
    con.executemany("INSERT INTO ae_case VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", dup_rows)
    con.executemany("INSERT INTO ae_event VALUES (?,?,?,?,?)", events)
    con.executemany("INSERT INTO submission VALUES (?,?,?,?)", subs)
    con.commit(); con.close()

    # also export raw CSVs
    def dump(name, header, rows):
        with open(RAW / f"{name}.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(header); w.writerows(rows)
    con = sqlite3.connect(DB)
    for t in ["ae_case", "ae_event", "submission", "product", "meddra_mock"]:
        cur = con.execute(f"SELECT * FROM {t}")
        dump(t, [c[0] for c in cur.description], cur.fetchall())
    print(f"cases={len(cases)+len(dup_rows)} events={len(events)} submissions={len(subs)}")

if __name__ == "__main__":
    main()
