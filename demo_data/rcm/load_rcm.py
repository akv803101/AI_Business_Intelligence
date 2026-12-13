"""Load the Lakeside Health CSVs into Snowflake (HEALTHCARE_RCM.DENIALS) and create the dashboard view.

Uses the LOADER login from .env (SNOWFLAKE_LOADER_USER / _ROLE / _KEY_FILE, key-pair, no password).
Safe to run again: it replaces the four tables and the view.
Run:  python demo_data/rcm/load_rcm.py
"""
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")
import snowflake.connector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
env = dict(l.split("=", 1) for l in (ROOT / ".env").read_text().splitlines() if "=" in l and not l.startswith("#"))

DDL = {
"PAYERS": """CREATE OR REPLACE TABLE PAYERS (
  PAYER_ID STRING COMMENT 'Insurer id',
  PAYER_NAME STRING COMMENT 'Insurer name (fictional, except the public programmes Medicare and Medicaid)',
  PAYER_TYPE STRING COMMENT 'Medicare, Medicaid or Commercial',
  TIMELY_FILING_DAYS NUMBER COMMENT 'Days after the service date by which the claim must be filed',
  APPEAL_WINDOW_DAYS NUMBER COMMENT 'Days after the decision date by which a denial can be appealed'
) COMMENT = 'Insurers (payers) that Lakeside Health bills. Synthetic.'""",
"DEPARTMENTS": """CREATE OR REPLACE TABLE DEPARTMENTS (
  DEPARTMENT_ID STRING COMMENT 'Department id',
  DEPARTMENT_NAME STRING COMMENT 'Clinical department that provided the service'
) COMMENT = 'Hospital departments. Synthetic.'""",
"DENIAL_CODES": """CREATE OR REPLACE TABLE DENIAL_CODES (
  DENIAL_CODE STRING COMMENT 'Standard claim adjustment reason code (CARC) used by US payers',
  DENIAL_REASON STRING COMMENT 'The reason in plain English',
  DENIAL_CATEGORY STRING COMMENT 'Group of similar reasons',
  RCM_STAGE STRING COMMENT 'Revenue cycle stage where the mistake usually happens: Front end, Middle or Back end',
  PREVENTABLE STRING COMMENT 'Y if the hospital could normally have avoided this denial, N if not'
) COMMENT = 'Lookup of denial reasons.'""",
"CLAIMS": """CREATE OR REPLACE TABLE CLAIMS (
  CLAIM_ID STRING COMMENT 'One claim sent to an insurer for one visit',
  PATIENT_ID STRING COMMENT 'Synthetic patient id',
  DEPARTMENT_ID STRING,
  PAYER_ID STRING,
  SERVICE_DATE DATE COMMENT 'Date the patient received the service',
  SUBMITTED_DATE DATE COMMENT 'Date the claim was sent to the insurer',
  DECISION_DATE DATE COMMENT 'Date the insurer decided (paid, partly paid or denied). Empty while pending',
  BILLED_AMOUNT NUMBER(12,2) COMMENT 'Hospital list price billed (USD)',
  EXPECTED_AMOUNT NUMBER(12,2) COMMENT 'What the contract with the insurer says the hospital should be paid (USD)',
  PAID_AMOUNT NUMBER(12,2) COMMENT 'What the insurer paid on its first decision (USD)',
  CLAIM_STATUS STRING COMMENT 'First decision: Paid, Partially paid, Denied, or Pending (no decision yet)',
  DENIAL_CODE STRING COMMENT 'Reason code when all or part of the claim was denied',
  APPEAL_FILED STRING COMMENT 'Y if the hospital appealed the denial',
  APPEAL_DATE DATE COMMENT 'Date the appeal was filed',
  APPEAL_OUTCOME STRING COMMENT 'Overturned (hospital won), Upheld (hospital lost) or Pending',
  RECOVERED_AMOUNT NUMBER(12,2) COMMENT 'Money recovered through a won appeal (USD)'
) COMMENT = 'Claims for services Jul-Sep 2026, as of 18 Dec 2026. Synthetic data, no real patients.'""",
}
VIEW = """CREATE OR REPLACE VIEW VW_CLAIMS_BAS
COMMENT = 'One row per claim with payer, department and denial reason joined. As of 18 Dec 2026. Synthetic.'
AS
SELECT
  c.CLAIM_ID, c.PATIENT_ID,
  c.SERVICE_DATE, DATE_TRUNC('month', c.SERVICE_DATE) AS SERVICE_MONTH,
  c.SUBMITTED_DATE, c.DECISION_DATE,
  d.DEPARTMENT_NAME,
  p.PAYER_NAME, p.PAYER_TYPE, p.TIMELY_FILING_DAYS, p.APPEAL_WINDOW_DAYS,
  c.BILLED_AMOUNT, c.EXPECTED_AMOUNT, c.PAID_AMOUNT,
  c.CLAIM_STATUS,
  c.DENIAL_CODE, r.DENIAL_REASON, r.DENIAL_CATEGORY, r.RCM_STAGE, r.PREVENTABLE,
  c.APPEAL_FILED, c.APPEAL_DATE, c.APPEAL_OUTCOME, c.RECOVERED_AMOUNT,
  DATEADD('day', p.APPEAL_WINDOW_DAYS, c.DECISION_DATE) AS APPEAL_DEADLINE,
  DATE '2026-12-18' AS DATA_AS_OF
FROM CLAIMS c
JOIN PAYERS p       ON p.PAYER_ID = c.PAYER_ID
JOIN DEPARTMENTS d  ON d.DEPARTMENT_ID = c.DEPARTMENT_ID
LEFT JOIN DENIAL_CODES r ON r.DENIAL_CODE = c.DENIAL_CODE"""

conn = snowflake.connector.connect(
    account=env["SNOWFLAKE_ACCOUNT"].strip(), user=env["SNOWFLAKE_LOADER_USER"], role=env["SNOWFLAKE_LOADER_ROLE"],
    private_key_file=env["SNOWFLAKE_LOADER_KEY_FILE"], warehouse=env["SNOWFLAKE_WAREHOUSE"],
    database=env["SNOWFLAKE_DATABASE"], schema=env["SNOWFLAKE_SCHEMA"])
cur = conn.cursor()
cur.execute("""CREATE OR REPLACE FILE FORMAT RCM_CSV TYPE = CSV SKIP_HEADER = 1
               FIELD_OPTIONALLY_ENCLOSED_BY = '"' EMPTY_FIELD_AS_NULL = TRUE NULL_IF = ('')""")
for table, ddl in DDL.items():
    cur.execute(ddl)
    csv = HERE / f"{table.lower()}.csv"
    cur.execute(f"PUT 'file://{csv}' @%{table} OVERWRITE = TRUE AUTO_COMPRESS = TRUE")
    cur.execute(f"COPY INTO {table} FROM @%{table} FILE_FORMAT = (FORMAT_NAME = RCM_CSV) PURGE = TRUE ON_ERROR = ABORT_STATEMENT")
    n = cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {n:,} rows")
cur.execute(VIEW)
print("VW_CLAIMS_BAS:", f"{cur.execute('SELECT COUNT(*) FROM VW_CLAIMS_BAS').fetchone()[0]:,} rows")
conn.close()
