-- Simplified, Argus-style adverse event schema (SQLite dialect).
-- Fully synthetic. Not the schema of any commercial safety database.
PRAGMA foreign_keys = ON;

CREATE TABLE meddra_mock (            -- MOCK dictionary, NOT real MedDRA
    llt_code   INTEGER PRIMARY KEY,
    llt_name   TEXT NOT NULL,
    pt_code    INTEGER NOT NULL,
    pt_name    TEXT NOT NULL,
    soc_code   INTEGER NOT NULL,
    soc_name   TEXT NOT NULL
);

CREATE TABLE product (
    product_id   INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    dosage_form  TEXT
);

CREATE TABLE ae_case (
    case_id            TEXT PRIMARY KEY,
    receipt_date       TEXT NOT NULL,     -- ISO date: day 0 for clocks
    report_type        TEXT,              -- spontaneous / literature / study
    reporter_type      TEXT,              -- HCP / consumer / other
    reporter_country   TEXT,
    patient_age        INTEGER,
    patient_sex        TEXT,
    outcome            TEXT,
    seriousness        TEXT,              -- serious / non-serious
    is_fatal_or_life_threatening INTEGER, -- 0/1 (drives 7-day clock)
    narrative          TEXT,
    product_id         INTEGER,
    FOREIGN KEY(product_id) REFERENCES product(product_id)
);

CREATE TABLE ae_event (
    event_id   INTEGER PRIMARY KEY,
    case_id    TEXT NOT NULL,
    llt_code   INTEGER,
    onset_date TEXT,
    causality  TEXT,                       -- related / possibly related / unrelated
    FOREIGN KEY(case_id) REFERENCES ae_case(case_id),
    FOREIGN KEY(llt_code) REFERENCES meddra_mock(llt_code)
);

CREATE TABLE submission (
    case_id          TEXT PRIMARY KEY,
    due_date         TEXT,
    submitted_date   TEXT,
    authority        TEXT,
    FOREIGN KEY(case_id) REFERENCES ae_case(case_id)
);
