# Claude → Snowflake → Tableau: your take-home guide

**IntelliBridge live demo · Sun 20 Dec 2026 · 10:00–11:30 AM IST**
*Everything in this guide uses synthetic practice data: no real patients, hospitals or insurers.*

This guide has two halves. **Part A** recaps the ideas from the session in plain English. **Part B** is the step-by-step setup to rebuild the whole thing on your own laptop, for free.

---

# Part A: The ideas

## 1. The journey map

Every step of the session sat on this map:

**🏥 Hospital → 🏬 Snowflake → 🧩 View → 🤖 Claude → ✅ Check → 📊 Tableau → 💬 Ask → 💰 Act**

| Stop | What happens | In one line |
|---|---|---|
| 🏥 Hospital | Patients are treated; bills (claims) go to insurers | Where the data is born |
| 🏬 Snowflake | Claims are stored as rows in tables | Where the data lives |
| 🧩 View | Tables are joined into one tidy table | Where the data is shaped |
| 🤖 Claude | Profiles the data, suggests KPIs, learns your words | Where the work is done |
| ✅ Check | Every number is recalculated from raw data | Where trust is earned |
| 📊 Tableau | The dashboard leaders look at | Where it is shown |
| 💬 Ask | Questions in plain English | Where anyone can explore |
| 💰 Act | A list of money you can still recover | Where it pays off |

## 2. The kitchen: one analogy for everything

| In data | In a kitchen |
|---|---|
| **Snowflake** (data warehouse) | The cold store: all raw ingredients, safely stored |
| **Table / row / column** | A shelf / one item / its label |
| **View** | The prep tray: ingredients cut and combined, ready to cook |
| **KPI** | The recipe card: exactly how a number is made |
| **Semantic model** | The kitchen glossary: what the boss's words mean |
| **Dashboard** | The plate the customer (your CFO) sees |
| **Claude** | A very fast sous-chef |
| **You** | **The head chef who tastes before it leaves the kitchen** |
| **Read-only login** | A keycard that opens the cold store, only to look |
| **Connector (MCP)** | A universal plug, like USB-C, that lets Claude use Snowflake and Tableau |
| **Extract vs live** | A photocopy of today's menu vs looking at the original |

## 3. RCM in one page

**Revenue Cycle Management (RCM)** is how a hospital turns a patient visit into money.

| Stage | When | What happens | Typical mistakes |
|---|---|---|---|
| **Front end** | Before the visit | Registration, insurance check (eligibility), prior approval (authorization) | Wrong insurance, no prior approval |
| **Middle** | After the visit | Medical coding, building the bill | Wrong or missing codes |
| **Back end** | Getting paid | Claim sent → insurer pays or **denies** → appeal → payment | Filed too late, duplicates, missed appeals |

**Three players:** the **patient** gets treated · the **provider** (hospital) sends the bill, called a **claim** · the **payer** (insurer) decides to pay or deny.

**The insurer's first decision** on a claim is one of four: **Paid** · **Partially paid** · **Denied** · **Pending** (no decision yet; *not* a denial).

### How the money flows

The flow below is the same wherever health insurance exists; only the names and rules change from country to country.

```
        ① Monthly premium
 🧑 Patient / employer ───────────────► 🏢 Insurer (payer)
        │                                   ▲        │
 ② Treatment +                  ③ Claim (the bill)   │ ④ Payment, part payment or denial
   patient's share                          │        ▼
        └──────────────► 🏥 Hospital (provider) ◄────┘
```

1. **Premium:** the patient (or their employer) pays the insurer every month, whether or not they get sick.
2. **Treatment:** the hospital treats the patient, who may pay a small share at the desk.
3. **Claim:** the hospital sends the bill to the insurer.
4. **Decision:** the insurer pays, pays part, or **denies**.

> The patient has already paid the insurer, and the hospital has already given the treatment. A denial means the hospital isn't paid for work it has already done, until it fixes, appeals or re-bills the claim.

The hospital is paid only **after** treating the patient. By the time a denial arrives, staff time, equipment and medicines are already spent, and the treatment can't be undone.

**Three numbers on every claim** (our example, claim CLM-26-002443):

| Number | What it is | Example | Analogy |
|---|---|---|---|
| **Billed** | The hospital's list price | $4,750.97 | A hotel's rate on the door |
| **Expected** (allowed) | The price agreed in the hospital–insurer contract | $1,786.68 | Your company's corporate rate |
| **Paid** | What the insurer actually paid | $0.00 | What actually reached the account |

- **Billed − expected** ($2,964.29) is an agreed discount, written off by everyone. **Not a loss.**
- **Expected − paid** ($1,786.68) **is the loss.** That is what a denial costs, and it is why every money KPI uses expected − paid, never the billed amount.

**Who the payers are, in the US:** **Medicare** (government, mainly people aged 65+) · **Medicaid** (government and states, people on low incomes) · **Commercial** (private insurers, usually through an employer).

*Simplification in our practice data: it leaves out the patient's own share (co-pays and deductibles). "Expected" is the insurer's part only.*

### Is a denial a loss? Not yet. How hospitals get the money back

A denial is **money at risk**, not money lost. It becomes a real loss only when nobody acts in time.

| Route | When it works | Example reasons |
|---|---|---|
| **Fix and re-send** (corrected claim) | The bill itself was wrong | Missing information (CO-16), wrong modifier (CO-4), diagnosis/code mismatch (CO-11) |
| **Appeal** (ask the insurer to reconsider, with proof) | The care was right but paperwork or proof was missing | Prior authorization missing (CO-197), not medically necessary (CO-50) |
| **Bill the right payer** | The wrong insurer was billed | Another insurer pays first (CO-22), coverage ended (CO-27): find the patient's current insurance |
| **Bill the patient** (only where allowed) | The service isn't covered and the patient agreed in advance | Service not covered (CO-96). Usually **not** allowed when the hospital made the mistake |
| **Write it off** (the real loss) | Deadlines missed, or the appeal is lost | Filed too late (CO-29), appeal window closed |

Even money that is recovered costs something: staff time to rework the claim, and **months of waiting** for cash.

**Where Lakeside Health's $1,201,578 of denied money stands (as of 18 Dec 2026):**

| Status | Claims | Amount |
|---|---|---|
| ✅ Won back on appeal | 60 | $125,176 |
| ⏳ Appeal still waiting | 56 | $89,721 |
| ❌ Appealed and lost | 63 | $105,292 |
| 🔶 Not appealed yet, window still open (**recoverable now**) | 325 | $691,814 |
| ⛔ Never appealed, window closed (**lost for good**) | 98 | $189,575 |

So most of the denied money is **still recoverable**, if the team acts before the deadlines. That's exactly what the "Recover these" list on the dashboard is for.

**Common denial reasons** (each has a standard US code, e.g. **CO-197**):

| Reason | Plain English | Stage |
|---|---|---|
| Prior authorization missing (CO-197) | The insurer needed to approve it first | Front end |
| Coverage ended (CO-27) / another insurer pays first (CO-22) | The insurance check was wrong or skipped | Front end |
| Diagnosis doesn't support the procedure (CO-11), wrong modifier (CO-4) | Coding errors | Middle |
| Filing deadline missed (CO-29) | The claim reached the insurer too late | Back end |
| Duplicate claim (CO-18) | The same bill was sent twice | Back end |

**Denial management = prevent → appeal → recover.** Every insurer allows an **appeal window** (for example 60–180 days after its decision). Miss it and the money is gone for good.

> **The big idea:** a denial shows up at the back end, but it is usually caused at the front end.

## 4. What our dashboard found (Lakeside Health, synthetic, as of 18 Dec 2026)

| Finding | Number |
|---|---|
| Money lost to denials (first decision) | **$1,201,578** of $8.7M expected |
| Share caused by **front-end** mistakes | **73%** |
| Biggest hotspot | **Summit Health Plan × Orthopedics: $304K** |
| Prior-authorization denials | **$613K**, jumping from August at one insurer |
| Denials appealed / appeals won | **30% / 49%**: we give up on money we would often win |
| Still recoverable (appeal window open) | **$691,814** across 325 claims |
| Gone for good (window closed, never appealed) | **$189,575** |

## 5. KPIs: recipe cards for numbers

A **KPI** (key performance indicator) is a number the business tracks. Write every KPI as a card **before** anyone builds a chart.

### KPI card template
| Field | Fill in |
|---|---|
| Name | |
| Business question | |
| What you count (top of the fraction) | |
| Out of what (bottom of the fraction) | |
| What is excluded, and why | |
| One row is (the "grain") | |
| Format | |
| Owner | |
| Target (if any) | |

### Worked example 1: Denial rate (by count)
| Field | Value |
|---|---|
| Business question | What share of our claims do insurers refuse? |
| What we count | Denied + partially paid claims |
| Out of what | Decided claims (pending excluded) |
| Excluded | Pending claims: no decision yet |
| One row is | One claim, first decision only |
| Format | Percent, 1 decimal |
| Result | **10.4%** |

**The same KPI in four languages:**

| Language | Formula |
|---|---|
| English | Denied or partly paid claims ÷ decided claims (pending excluded) |
| Excel | `=(COUNTIFS(Status,"Denied")+COUNTIFS(Status,"Partially paid")) / COUNTIFS(Status,"<>Pending")` |
| SQL (Snowflake) | `COUNT_IF(CLAIM_STATUS IN ('Denied','Partially paid')) / COUNT_IF(CLAIM_STATUS <> 'Pending')` |
| Tableau | `SUM(IF [CLAIM_STATUS]='Denied' OR [CLAIM_STATUS]='Partially paid' THEN 1 ELSE 0 END) / SUM(IF [CLAIM_STATUS]<>'Pending' THEN 1 ELSE 0 END)` |

**Why the definition matters:** the same data gives four "correct" denial rates.

| Definition | Rate |
|---|---|
| Fully denied only, ÷ decided claims | 9.0% |
| Denied + partial, ÷ all claims (including pending) | 10.0% |
| Denied + partial, ÷ decided claims | **10.4%** |
| By money instead of by count | **13.8%** |

None of them is wrong. **Not writing down which one you chose is what's wrong.**

### Worked example 2: Appeal win rate
| Field | Value |
|---|---|
| Business question | When we appeal a denial, how often do we win? |
| What we count | Appeals overturned (we won) |
| Out of what | Appeals already decided (won + lost) |
| Excluded | Pending appeals: no decision yet |
| Result | 60 ÷ 123 = **48.8%** (counting pending appeals too would wrongly give 60 ÷ 179 = 33.5%) |

## 6. The semantic model: teaching AI your words

The **semantic model** is a dictionary that tells AI what your business words mean. Without it, "denial dollars" might be added up from the hospital's list price (wrong). With it, AI knows: *denied value = expected amount − paid amount, for denied and partially paid claims.*

It has four sheets:

| Sheet | Answers | Example |
|---|---|---|
| Tables | What is one row? | "One row per claim" |
| Columns | What each column means, and what people call it | `EXPECTED_AMOUNT` = what the contract says we should be paid; also called "allowed amount" |
| Metrics | The KPIs and their nicknames | Recoverable now = "money we can still get back" |
| Glossary | Business words and rules | "Pending is not a denial and is not in denial-rate denominators" |

## 7. The trust checklist (before anything reaches your CFO)

- [ ] Every KPI has a written card: numerator, denominator, what is excluded.
- [ ] You know what one row is (the grain).
- [ ] Joins did not multiply rows (row count before = after).
- [ ] Every dashboard number was recalculated from raw data and matches.
- [ ] Synthetic or partial data is labelled on the dashboard.
- [ ] You can explain every number in one sentence.

---

# Part B: Build it yourself

You will need about **2 hours** the first time. Everything here is free (trials included).

> **New to the terminal?** The *terminal* is a window where you type commands instead of clicking.
> On a Mac: press **Cmd + Space**, type **Terminal**, press Enter. On Windows: use **PowerShell** or **WSL**.
> In this guide, every grey box with commands can be copied and pasted into the terminal, one line at a time.
> If a command fails, copy the error into Claude and ask what to fix.

## 8. What you need

| Tool | What for | Cost |
|---|---|---|
| **Claude Code** (desktop app or terminal) | Runs the flow and talks to your tools | Claude subscription |
| **Snowflake** | Stores the data | Free 30-day trial |
| **Python 3.9+** | Runs the project's scripts | Free |
| **Docker Desktop** | Runs Metabase on your laptop | Free |
| **Metabase** | Free dashboard tool | Free (open source) |
| **Tableau Cloud** *(optional)* | The Tableau version of the dashboard | Free 14-day trial |
| **An AI API key** | AI summary card and the chatbot | Anthropic, or a free option (section 14) |

## 9. Folder structure: what goes where

```
Automated Dashboard/
├── .env                      ← your settings and keys (NEVER share or upload)
├── .env.example              ← blank template: copy it to .env
├── keys/                     ← your Snowflake private key files (NEVER share)
├── CLAUDE.md                 ← instructions Claude reads before working
├── STARTER_PROMPT.md         ← the prompt you paste into Claude to start
├── flow.py                   ← the 9-step flow (connect → … → chatbot)
├── aiconn.py                 ← Snowflake login and AI-model settings
├── build_dashboard.py        ← builds the Metabase dashboard and checks every number
├── metabase_setup.py         ← one-time Metabase setup
├── docker-compose.yml        ← runs Metabase on your laptop
├── tableau_publish_extract.py← copies a Snowflake view to Tableau Cloud
├── tableau_template.py       ← creates the starting Tableau workbook
├── tableau_build.py          ← builds the Tableau dashboard
├── tableau_rest.py           ← talks to Tableau Cloud
├── tableau_mcp.sh            ← starts the Tableau connector for Claude
├── demo_data/rcm/            ← the practice data generator and loader
└── workspaces/
    └── rcm/                  ← ONE FOLDER PER PROJECT: everything Claude produces
        ├── profile.md            what the data looks like
        ├── kpis.xlsx             ← YOU edit: one KPI per row
        ├── kpis.yaml             the KPIs after each formula is tested in Snowflake
        ├── semantic_model.xlsx   ← YOU edit: what your words mean
        ├── semantic_model.yaml   the dictionary Claude and the chatbot read
        ├── design.yaml           the dashboard layout
        ├── tableau_calcs.yaml    the KPIs translated for Tableau
        └── qa_report.md          proof that every number matches Snowflake
```

**Rule of thumb:** you only ever edit `.env`, `kpis.xlsx` and `semantic_model.xlsx`. Everything else is generated and checked for you.

## 10. Get the project

Download the project (green **Code** button on GitHub → **Download ZIP**, or clone it) and open a terminal in its folder:

```bash
git clone https://github.com/akv803101/AI_Business_Intelligence.git
cd AI_Business_Intelligence
python3 -m pip install --user -r requirements.txt
cp .env.example .env
```

**What is `.env`?** A small text file in the project folder that holds your settings and secret keys. The project reads it; you never share it.

> ⚠️ **Never paste passwords or keys into a chat with an AI.** They go in `.env` on your own laptop only. Close the file after saving, so no editor saves an old copy over it.

## 11. Snowflake: account, keys and a read-only login

**11.1 Create a trial:** sign up at **signup.snowflake.com** (30 days free). Pick AWS and a region near you (e.g. Asia Pacific, Mumbai).

**11.2 Make key files (no passwords):** Snowflake blocks password logins for tools, so we use a **key pair**: a private key that stays on your laptop and a public key you give to Snowflake.

```bash
mkdir -p keys && chmod 700 keys
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out keys/rcm_loader.p8 -nocrypt
openssl rsa -in keys/rcm_loader.p8 -pubout -out keys/rcm_loader.pub
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out keys/rcm_reader.p8 -nocrypt
openssl rsa -in keys/rcm_reader.p8 -pubout -out keys/rcm_reader.pub
chmod 600 keys/*.p8
```

**11.3 Run the setup script:** in Snowsight, open **Projects → Worksheets → + → SQL Worksheet**. Paste the script below, replace each `<PUBLIC KEY…>` with the text inside the matching `.pub` file (without the `-----BEGIN/END-----` lines), then **Run All**.

```sql
USE ROLE ACCOUNTADMIN;
CREATE WAREHOUSE IF NOT EXISTS RCM_WH WAREHOUSE_SIZE = XSMALL AUTO_SUSPEND = 60 AUTO_RESUME = TRUE INITIALLY_SUSPENDED = TRUE;
CREATE DATABASE IF NOT EXISTS HEALTHCARE_RCM;
CREATE SCHEMA   IF NOT EXISTS HEALTHCARE_RCM.DENIALS;

-- Loader: can create and fill tables in this one schema (used once, to load the practice data)
CREATE ROLE IF NOT EXISTS RCM_LOADER;
GRANT USAGE ON WAREHOUSE RCM_WH TO ROLE RCM_LOADER;
GRANT USAGE ON DATABASE HEALTHCARE_RCM TO ROLE RCM_LOADER;
GRANT ALL PRIVILEGES ON SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_LOADER;

-- Reader: can only look (used by Claude, Metabase and Tableau)
CREATE ROLE IF NOT EXISTS RCM_READER;
GRANT USAGE ON WAREHOUSE RCM_WH TO ROLE RCM_READER;
GRANT USAGE ON DATABASE HEALTHCARE_RCM TO ROLE RCM_READER;
GRANT USAGE ON SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_READER;
GRANT SELECT ON ALL TABLES    IN SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_READER;
GRANT SELECT ON ALL VIEWS     IN SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_READER;
GRANT SELECT ON FUTURE TABLES IN SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_READER;
GRANT SELECT ON FUTURE VIEWS  IN SCHEMA HEALTHCARE_RCM.DENIALS TO ROLE RCM_READER;

CREATE USER IF NOT EXISTS RCM_LOADER TYPE = SERVICE DEFAULT_ROLE = RCM_LOADER DEFAULT_WAREHOUSE = RCM_WH
  RSA_PUBLIC_KEY = '<PUBLIC KEY FROM keys/rcm_loader.pub>';
GRANT ROLE RCM_LOADER TO USER RCM_LOADER;
CREATE USER IF NOT EXISTS RCM_AGENT TYPE = SERVICE DEFAULT_ROLE = RCM_READER DEFAULT_WAREHOUSE = RCM_WH
  RSA_PUBLIC_KEY = '<PUBLIC KEY FROM keys/rcm_reader.pub>';
GRANT ROLE RCM_READER TO USER RCM_AGENT;

SHOW USERS LIKE 'RCM_%';
```

**11.4 Fill in `.env`:** your account identifier is in Snowsight (click your name, bottom-left → **Account**). Use only the `ORGNAME-ACCOUNTNAME` part, **without** `.snowflakecomputing.com`.

```
SNOWFLAKE_ACCOUNT=ORGNAME-ACCOUNTNAME
SNOWFLAKE_USER=RCM_AGENT
SNOWFLAKE_PRIVATE_KEY_FILE=/full/path/to/Automated Dashboard/keys/rcm_reader.p8
SNOWFLAKE_WAREHOUSE=RCM_WH
SNOWFLAKE_DATABASE=HEALTHCARE_RCM
SNOWFLAKE_SCHEMA=DENIALS
SNOWFLAKE_ROLE=RCM_READER
SNOWFLAKE_LOADER_USER=RCM_LOADER
SNOWFLAKE_LOADER_ROLE=RCM_LOADER
SNOWFLAKE_LOADER_KEY_FILE=/full/path/to/Automated Dashboard/keys/rcm_loader.p8
```

## 12. Load the practice data

```bash
python3 demo_data/rcm/generate_rcm_data.py   # 6,000 synthetic claims (same numbers every time)
python3 demo_data/rcm/load_rcm.py            # 4 tables + the view VW_CLAIMS_BAS
```

## 13. Metabase: the free dashboard

```bash
docker compose up -d            # Metabase at http://localhost:3000
python3 metabase_setup.py       # admin account, API key, connects Snowflake (uses your key file)
python3 flow.py doctor          # checks everything; fix anything marked FAIL
```

Add your Metabase admin email and a password you choose to `.env` (`METABASE_ADMIN_EMAIL`, `METABASE_ADMIN_PASSWORD`) before running `metabase_setup.py`.

## 14. Choose your AI model (any provider works)

The AI model writes the dashboard summary and answers chatbot questions. It needs an **API key**: a long secret code, like a password, that lets a program use a service on your behalf (and charges usage to your account). Set these in `.env`:

| Provider | `LLM_PROVIDER` | `LLM_BASE_URL` | Example `LLM_MODEL` | Key from |
|---|---|---|---|---|
| Anthropic (Claude) | `anthropic` | *(leave empty)* | *(empty = Claude Sonnet)* | console.anthropic.com → API Keys |
| Google Gemini | `openai_compatible` | `https://generativelanguage.googleapis.com/v1beta/openai` | `gemini-2.5-flash` | aistudio.google.com |
| Groq | `openai_compatible` | `https://api.groq.com/openai/v1` | `llama-3.3-70b-versatile` | console.groq.com |
| OpenRouter | `openai_compatible` | `https://openrouter.ai/api/v1` | any listed model | openrouter.ai |
| OpenAI | `openai_compatible` | `https://api.openai.com/v1` | `gpt-4o-mini` | platform.openai.com |
| Ollama (free, on your laptop) | `openai_compatible` | `http://localhost:11434/v1` | e.g. `qwen2.5:7b` | no key needed |

Put the key in `LLM_API_KEY=`. Model names change often: check the provider's site for the current name. Smaller models make more mistakes. The flow's checks catch wrong numbers, but always read the result.

## 15. Run the flow

Open the folder in **Claude Code** and paste the contents of `STARTER_PROMPT.md`. Claude runs one step, shows you the result and waits for your "approve". Or run each step yourself:

```bash
export FLOW_WORKSPACE=rcm
python3 flow.py connect           && python3 flow.py approve connect
python3 flow.py profile VW_CLAIMS_BAS && python3 flow.py approve profile
python3 flow.py model suggest     && python3 flow.py approve model
python3 flow.py kpis suggest      # or: kpis template → fill kpis.xlsx → kpis import kpis.xlsx
python3 flow.py approve kpis
python3 flow.py semantic draft    # edit semantic_model.xlsx, then:
python3 flow.py semantic convert  && python3 flow.py approve semantic
python3 flow.py design            && python3 flow.py approve design
python3 flow.py tool metabase     && python3 flow.py approve tool
python3 flow.py build             && python3 flow.py approve build
python3 flow.py chatbot           && python3 flow.py approve chatbot
```

Every KPI formula is tested in Snowflake on import; a broken one is rejected. `build` ends with a check report (QA, quality assurance) comparing every dashboard number with Snowflake.

## 16. Tableau (optional)

1. Start a **Tableau Cloud** free trial (14 days). It also activates **Tableau Desktop**: on the activation screen choose "sign in to a server".
2. Turn on tokens: **Settings → General → Personal Access Tokens** (allow users to create them).
3. Create a **personal access token** (Tableau's version of an API key: a secret code that lets scripts sign in as you): **your avatar → My Account Settings → Personal Access Tokens → Create**. Copy the secret (shown only once) into `.env`:

```
TABLEAU_SITE_URL=https://<your-pod>.online.tableau.com/#/site/<your-site>/home
TABLEAU_PAT_NAME=claude-demo
TABLEAU_PAT_SECRET=<the secret>
```

4. Publish and build:

```bash
export FLOW_WORKSPACE=rcm
python3 tableau_publish_extract.py VW_CLAIMS_BAS "Lakeside Health claims"   # copies the view to Tableau Cloud
python3 tableau_template.py "Lakeside Health claims"                         # starting workbook
cp demo_data/rcm/rcm_tableau_design.yaml workspaces/rcm/tableau_design.yaml  # the Tableau layout
TABLEAU_SPEC=tableau_design.yaml python3 tableau_build.py translate          # KPIs → Tableau formulas (AI step)
TABLEAU_SPEC=tableau_design.yaml python3 tableau_build.py build workspaces/rcm/tableau_template.twb
python3 -c "import tableau_rest as T; t=T.Tableau(); print(T.publish_workbook(t, 'workspaces/rcm/tableau.twb', 'Lakeside Health denials')['webpageUrl'])"
```

The last line publishes the dashboard and prints its link. To refresh after the data changes, run `tableau_publish_extract.py` again. Check the Tableau formulas against Snowflake before you share (ask Claude to compare every KPI).

5. **The Tableau connector for Claude:** run `cp .mcp.json.example .mcp.json` once. Any Claude Code session opened in the folder can then ask Tableau questions in plain English (approve the connector the first time; it needs Node.js installed).

**No Tableau?** **Tableau Public** is free for practising charts, but it works only with uploaded files, not Snowflake. Metabase (section 13) gives you the full Snowflake flow for free.

## 17. Troubleshooting

| Problem | Fix |
|---|---|
| Snowflake login fails, "could not connect" | `SNOWFLAKE_ACCOUNT` must be `ORGNAME-ACCOUNTNAME` only, without `.snowflakecomputing.com` |
| Password login refused | Use the key-pair setup in section 11; Snowflake blocks passwords for service users |
| Your `.env` changes keep disappearing | Close the editor window after saving; some editors re-save an old copy |
| "invalid x-api-key" | You pasted the wrong kind of key; Anthropic API keys start with `sk-ant-api` |
| Metabase sign-in fails | Changing `.env` does not change a Metabase login; use the email you set up first |
| Tableau Desktop shows XML errors | Your Desktop version is older than the workbook format; regenerate with the project's `tableau_build.py` |
| A Python package breaks the Snowflake connector | Reinstall the project's requirements: `python3 -m pip install --user -r requirements.txt` |

## 18. Glossary

| Term | Meaning |
|---|---|
| AI agent | An AI that doesn't just chat: it uses tools (like Snowflake or Tableau) and does work step by step |
| API key / token | A secret code, like a password, that lets a program use a service on your behalf |
| CFO | Chief Financial Officer: the head of finance |
| Co-pay / deductible | The patient's own share of a bill (not included in our practice data) |
| Dashboard | A page of charts and numbers that leaders look at |
| Docker | A free tool that runs programs like Metabase in a sealed box on your laptop |
| `.env` | A private text file in the project folder holding your settings and secret keys |
| In-network | A hospital that has a contract with an insurer, with agreed prices and rules |
| KPI | Key performance indicator: a number the business tracks, defined by a recipe card |
| Numerator / denominator | The top / bottom of a fraction: "what we count" / "out of what" |
| Query | A question asked to a database, usually written in SQL |
| QA | Quality assurance: checking that the numbers are right |
| SQL | The language used to ask a database questions |
| Terminal | A window where you type commands instead of clicking |
| YAML | A simple text format for settings files (the `.yaml` files in the project) |
| Claim | A bill the hospital sends an insurer for one visit |
| Payer | The insurer |
| Denial | The insurer refuses all or part of a claim |
| Appeal window | Days allowed to challenge a denial |
| Data warehouse | A central store for a company's data (Snowflake) |
| View | A saved query that joins and shapes tables |
| KPI | A tracked business number, defined by a recipe card |
| Semantic model | The dictionary of what data words mean |
| Grain | What one row represents |
| Extract | A copy of the data kept by Tableau |
| Connector (MCP) | A standard plug that lets AI use a tool |
| Key pair | A private key (yours) and a public key (given to Snowflake) used instead of a password |

---

## What's next

- **Sat 26 Dec, 10 AM IST:** Claude for Excel, live
- **Sun 27 Dec, 10 AM IST:** Catch the AI being wrong (Evals), live
- **AI Fluent, Cohort 2:** starts **Sat 9 Jan 2027**, 7 weekends, Sat & Sun 10 AM, built for non-coders. Early bird **₹7,999 + GST until Thu 31 Dec** (₹9,999 + GST after). Your ₹49 commitment fee is credited if you join by Sat 9 Jan.

Questions? WhatsApp **+91 91622 52625** · **intellibridge.in**

**Don't learn AI. Apply AI.**
