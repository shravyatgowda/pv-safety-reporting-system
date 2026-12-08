-- Oracle PL/SQL equivalents of the Python validation checks.
-- NOTE: written for Oracle 19c syntax as a reference implementation.
-- The runnable demo in this repo uses SQLite + Python (src/validate.py);
-- these procedures were not executed against an Oracle instance here.

CREATE TABLE dq_findings (
    finding_id   NUMBER GENERATED ALWAYS AS IDENTITY,
    case_id      VARCHAR2(30),
    check_name   VARCHAR2(40),
    detail       VARCHAR2(200),
    run_ts       TIMESTAMP DEFAULT SYSTIMESTAMP
);

CREATE OR REPLACE PROCEDURE pr_check_mandatory_fields AS
BEGIN
    INSERT INTO dq_findings (case_id, check_name, detail)
    SELECT case_id, 'MISSING_MANDATORY', 'patient_age' FROM ae_case WHERE patient_age IS NULL
    UNION ALL
    SELECT case_id, 'MISSING_MANDATORY', 'patient_sex' FROM ae_case WHERE patient_sex IS NULL
    UNION ALL
    SELECT case_id, 'MISSING_MANDATORY', 'reporter_country' FROM ae_case WHERE reporter_country IS NULL
    UNION ALL
    SELECT case_id, 'MISSING_MANDATORY', 'is_fatal_or_life_threatening'
      FROM ae_case WHERE is_fatal_or_life_threatening IS NULL;
    COMMIT;
END pr_check_mandatory_fields;
/

CREATE OR REPLACE PROCEDURE pr_check_invalid_codes AS
BEGIN
    INSERT INTO dq_findings (case_id, check_name, detail)
    SELECT e.case_id, 'INVALID_DICTIONARY_CODE', 'llt_code=' || e.llt_code
      FROM ae_event e
      LEFT JOIN meddra_mock m ON m.llt_code = e.llt_code
     WHERE m.llt_code IS NULL;
    COMMIT;
END pr_check_invalid_codes;
/

CREATE OR REPLACE PROCEDURE pr_check_duplicates AS
BEGIN
    INSERT INTO dq_findings (case_id, check_name, detail)
    SELECT case_id, 'POSSIBLE_DUPLICATE', 'rank ' || rn FROM (
        SELECT case_id,
               ROW_NUMBER() OVER (PARTITION BY receipt_date, reporter_country, patient_age,
                                  patient_sex, product_id, outcome, seriousness
                                  ORDER BY case_id) AS rn
          FROM ae_case
         WHERE patient_age IS NOT NULL AND patient_sex IS NOT NULL)
     WHERE rn > 1;
    COMMIT;
END pr_check_duplicates;
/

CREATE OR REPLACE PROCEDURE pr_check_reporting_clock(p_today IN DATE DEFAULT TRUNC(SYSDATE)) AS
BEGIN
    INSERT INTO dq_findings (case_id, check_name, detail)
    SELECT case_id,
           CASE WHEN submitted_date IS NULL THEN 'OVERDUE_NOT_SUBMITTED' ELSE 'LATE_SUBMISSION' END,
           'due ' || TO_CHAR(due_date, 'YYYY-MM-DD')
      FROM submission
     WHERE (submitted_date IS NULL AND due_date < p_today)
        OR (submitted_date > due_date);
    COMMIT;
END pr_check_reporting_clock;
/

CREATE OR REPLACE PROCEDURE pr_run_all_checks AS
BEGIN
    DELETE FROM dq_findings;
    pr_check_mandatory_fields; pr_check_invalid_codes;
    pr_check_duplicates;       pr_check_reporting_clock;
END pr_run_all_checks;
/
