"""Generate the Lakeside Health demo data: synthetic US hospital claims and denials (Jul-Sep 2026 services).

Everything here is invented. No real patients, providers or insurers. The seed is fixed, so every run
produces exactly the same rows, and the numbers in the dry run match the live session.

Writes four CSVs next to this file: payers.csv, departments.csv, denial_codes.csv, claims.csv
Run:  python demo_data/rcm/generate_rcm_data.py
"""
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 20261220
AS_OF = date(2026, 12, 18)          # the data was "extracted" on this day
N_CLAIMS = 6000
OUT = Path(__file__).resolve().parent
rng = np.random.default_rng(SEED)

payers = pd.DataFrame([
    # id, name, type, timely filing limit (days from service), appeal window (days from decision), share of claims
    ("P01", "Medicare",                "Medicare",   365, 120, 0.28),
    ("P02", "State Medicaid Plan",     "Medicaid",   180,  90, 0.17),
    ("P03", "Summit Health Plan",      "Commercial",  90, 180, 0.20),
    ("P04", "Crestview Insurance",     "Commercial", 120, 180, 0.15),
    ("P05", "Harborline Health",       "Commercial",  90,  60, 0.12),
    ("P06", "Pinecrest Care Network",  "Commercial", 120,  60, 0.08),
], columns=["PAYER_ID", "PAYER_NAME", "PAYER_TYPE", "TIMELY_FILING_DAYS", "APPEAL_WINDOW_DAYS", "_share"])

departments = pd.DataFrame([
    # id, name, share of claims, median billed amount (USD), spread
    ("D01", "Radiology",    0.20, 1400, 0.55),
    ("D02", "Orthopedics",  0.14, 6500, 0.60),
    ("D03", "Cardiology",   0.14, 4200, 0.60),
    ("D04", "Emergency",    0.20, 1800, 0.55),
    ("D05", "Primary Care", 0.22,  250, 0.45),
    ("D06", "Oncology",     0.10, 5200, 0.55),
], columns=["DEPARTMENT_ID", "DEPARTMENT_NAME", "_share", "_median", "_sigma"])

denial_codes = pd.DataFrame([
    # code, plain-English reason, category, RCM stage where the mistake happened, preventable?
    ("CO-197", "Prior authorization missing",            "Authorization",     "Front end", "Y"),
    ("CO-27",  "Coverage ended before the service date", "Eligibility",       "Front end", "Y"),
    ("CO-22",  "Another insurer should pay first",       "Eligibility",       "Front end", "Y"),
    ("CO-96",  "Service not covered by the plan",        "Non-covered",       "Front end", "N"),
    ("CO-16",  "Missing or incorrect claim information", "Claim data errors", "Middle",    "Y"),
    ("CO-11",  "Diagnosis does not support the procedure", "Coding",          "Middle",    "Y"),
    ("CO-4",   "Wrong or missing procedure modifier",    "Coding",            "Middle",    "Y"),
    ("CO-50",  "Not considered medically necessary",     "Clinical",          "Middle",    "N"),
    ("CO-29",  "Filing deadline missed",                 "Timely filing",     "Back end",  "Y"),
    ("CO-18",  "Duplicate claim",                        "Duplicate",         "Back end",  "Y"),
], columns=["DENIAL_CODE", "DENIAL_REASON", "DENIAL_CATEGORY", "RCM_STAGE", "PREVENTABLE"])

# Chance that a claim is denied for each reason (independent "hazards"), before payer/department effects.
BASE = {"CO-197": 0.010, "CO-27": 0.012, "CO-22": 0.008, "CO-96": 0.006, "CO-16": 0.012,
        "CO-11": 0.008, "CO-4": 0.006, "CO-50": 0.004, "CO-18": 0.006}
# Chance an appeal wins, by reason
OVERTURN = {"CO-197": 0.62, "CO-27": 0.20, "CO-22": 0.50, "CO-96": 0.10, "CO-16": 0.80,
            "CO-11": 0.65, "CO-4": 0.70, "CO-50": 0.40, "CO-29": 0.08, "CO-18": 0.05}
ALLOWED_RATIO = {"Medicare": 0.38, "Medicaid": 0.32, "Commercial": 0.58}

start = date(2026, 7, 1)
days_in_q = (date(2026, 9, 30) - start).days + 1

rows = []
pay_idx = rng.choice(len(payers), N_CLAIMS, p=payers._share.values)
dep_idx = rng.choice(len(departments), N_CLAIMS, p=departments._share.values)
patients = [f"PT{n:05d}" for n in rng.choice(np.arange(10000, 99999), 4200, replace=False)]

for i in range(N_CLAIMS):
    p = payers.iloc[pay_idx[i]]
    d = departments.iloc[dep_idx[i]]
    service = start + timedelta(days=int(rng.integers(0, days_in_q)))
    dept, payer = d.DEPARTMENT_NAME, p.PAYER_NAME

    # submission lag: usually a few days; Emergency has a slow tail (documentation backlog)
    lag = int(rng.integers(1, 9))
    max_late = (AS_OF - service).days - 30          # a late claim still had to be filed before the extract
    if dept == "Emergency" and rng.random() < 0.20 and max_late > 95:
        lag = int(rng.integers(92, min(150, max_late)))
    elif rng.random() < 0.02:
        lag = int(rng.integers(30, 85))
    submitted = service + timedelta(days=lag)

    billed = round(float(rng.lognormal(np.log(d._median), d._sigma)), 2)
    expected = round(billed * ALLOWED_RATIO[p.PAYER_TYPE] * float(rng.uniform(0.92, 1.08)), 2)

    # payer/department effects on each reason
    h = dict(BASE)
    if dept == "Primary Care":
        h = {k: v * 0.5 for k, v in h.items()}
    size = min(max(billed / d._median, 0.4), 3.0) ** 1.3    # bigger procedures are likelier to need prior auth
    if payer == "Summit Health Plan" and dept in ("Radiology", "Orthopedics"):
        # Summit tightened prior-auth rules for imaging and joint procedures from 1 Aug; nobody adapted
        h["CO-197"] = (0.04 if service < date(2026, 8, 1) else 0.30) * size
    elif dept in ("Radiology", "Orthopedics", "Oncology", "Cardiology"):
        h["CO-197"] = 0.025 * size
    if p.PAYER_TYPE == "Medicaid":
        h["CO-27"] = 0.035; h["CO-22"] = 0.015
    if dept in ("Cardiology", "Oncology"):
        h["CO-11"] = 0.018; h["CO-4"] = 0.012
    if dept in ("Orthopedics", "Oncology"):
        h["CO-50"] = 0.012 * size
    if dept == "Emergency":
        h["CO-16"] = 0.015

    code = None
    if lag > p.TIMELY_FILING_DAYS:
        code = "CO-29"                       # filed too late: always denied
    else:
        hits = [c for c, prob in h.items() if rng.random() < prob]
        if hits:
            code = hits[int(rng.integers(0, len(hits)))]

    # decision date; claims submitted late in the window may still be waiting
    decided = submitted + timedelta(days=int(rng.integers(14, 46)))
    if code == "CO-29":
        decided = submitted + timedelta(days=int(rng.integers(7, 21)))       # late filings are rejected fast
    elif rng.random() < 0.05:
        decided = submitted + timedelta(days=int(rng.integers(95, 170)))   # stuck in payer review
    pending = decided > AS_OF

    status, paid, partial = "Paid", expected, False
    if pending:
        status, paid, code, decided = "Pending", 0.0, None, None
    elif code is not None:
        # coding/data problems sometimes deny only part of the claim (one line), not all of it
        if code in ("CO-4", "CO-11", "CO-16", "CO-50") and rng.random() < 0.45:
            status, partial = "Partially paid", True
            paid = round(expected * float(rng.uniform(0.35, 0.75)), 2)
        else:
            status, paid = "Denied", 0.0
    elif rng.random() < 0.04:
        # small underpayment without a denial (contract variance) - paid, not denied
        paid = round(expected * float(rng.uniform(0.90, 0.98)), 2)

    appeal_filed, appeal_date, outcome, recovered = "N", None, None, 0.0
    if status in ("Denied", "Partially paid"):
        window = int(p.APPEAL_WINDOW_DAYS)
        likely = 0.40 if payer not in ("Harborline Health", "Pinecrest Care Network") else 0.22
        if code in ("CO-29", "CO-18"):
            likely = 0.10
        if rng.random() < likely:
            a = decided + timedelta(days=int(rng.integers(7, min(window, 75))))
            if a <= AS_OF:
                appeal_filed, appeal_date = "Y", a
                if a + timedelta(days=30) <= AS_OF:
                    won = rng.random() < OVERTURN[code]
                    outcome = "Overturned" if won else "Upheld"
                    recovered = round(expected - paid, 2) if won else 0.0
                else:
                    outcome = "Pending"

    rows.append({
        "CLAIM_ID": f"CLM-26-{i + 1:06d}",
        "PATIENT_ID": patients[int(rng.integers(0, len(patients)))],
        "DEPARTMENT_ID": d.DEPARTMENT_ID,
        "PAYER_ID": p.PAYER_ID,
        "SERVICE_DATE": service,
        "SUBMITTED_DATE": submitted,
        "DECISION_DATE": decided,
        "BILLED_AMOUNT": billed,
        "EXPECTED_AMOUNT": expected,
        "PAID_AMOUNT": round(paid, 2),
        "CLAIM_STATUS": status,
        "DENIAL_CODE": code if status in ("Denied", "Partially paid") else None,
        "APPEAL_FILED": appeal_filed,
        "APPEAL_DATE": appeal_date,
        "APPEAL_OUTCOME": outcome,
        "RECOVERED_AMOUNT": recovered,
    })

claims = pd.DataFrame(rows).sort_values(["SERVICE_DATE", "CLAIM_ID"]).reset_index(drop=True)
payers.drop(columns="_share").to_csv(OUT / "payers.csv", index=False)
departments[["DEPARTMENT_ID", "DEPARTMENT_NAME"]].to_csv(OUT / "departments.csv", index=False)
denial_codes.to_csv(OUT / "denial_codes.csv", index=False)
claims.to_csv(OUT / "claims.csv", index=False)
print(f"Wrote {len(claims):,} claims, {len(payers)} payers, {len(departments)} departments, "
      f"{len(denial_codes)} denial codes to {OUT}")
