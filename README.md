# PesoGuard: fraud detection pipeline for an e-wallet and lending app

PesoGuard is an end-to-end data engineering project. It generates realistic activity for a fictional
Philippine e-wallet with a small lending product, loads it into DuckDB, transforms it with dbt into
tested models and explainable fraud rules, and serves the results in a Streamlit console built for
fraud analysts.

All data is synthetic. No real customer, employer or telco data is used anywhere in this repository.

![Overview, dark mode](docs/screenshots/overview.png)

## What it shows

| Skill | Where |
| --- | --- |
| Data modelling | Raw, staging, intermediate and mart layers in dbt, with a seeded rule catalogue |
| Data quality | Column contracts at ingestion, 48 dbt data tests, a load audit log |
| Orchestration | A Prefect flow with retries and an optional daily schedule |
| Analytics engineering | Event-sequence detection in SQL (time windows, self-joins, window functions) |
| Graph analysis | Fraud-ring detection as a dbt Python model using networkx |
| Evaluation | Precision and recall of every rule against planted ground truth |
| Testing and CI | pytest unit and end-to-end tests, ruff, GitHub Actions |
| Visualisation | A six-page Streamlit console with light and dark themes, case files and a ring graph |

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>Python] --> P[(Parquet<br/>9 extracts)]
    P --> I[Ingestion<br/>contracts + load log]
    I --> R[(DuckDB<br/>raw schema)]
    R --> S[dbt staging<br/>typed views + tests]
    S --> M[dbt intermediate<br/>sequences, flows, rings]
    M --> A[dbt marts<br/>alerts, risk score, KPIs]
    A --> UI[Streamlit console]
    O{{Prefect flow}} -.-> G
    O -.-> I
    O -.-> S
```

## The fraud it looks for

The generator simulates about 4,000 customers over 91 days (1 Sep to 30 Nov 2026): logins, cash-ins,
transfers, bills, QR payments, loans and SIM changes. It plants six fraud scenarios:

| Scenario | What happens in the data |
| --- | --- |
| Account takeover | Login from an attacker's phone, a password, phone or email change minutes later, then a fast drain to mule accounts |
| SIM swap takeover | SIM swap at a store or online, an OTP reset from a new phone, then a drain |
| Money mules | New, thin accounts that receive stolen money from many senders and cash it out within hours |
| Synthetic identities | Rings of fake accounts opened on shared phones and emulators, each taking a first loan and never repaying |
| Bust-out | A borrower repays several growing loans on time, then takes a much larger one and disappears |
| Structuring | Repeated cash-ins just below an illustrative ₱50,000 reporting threshold |

It also plants honest customers who look suspicious, so the evaluation is not a perfect score:
paluwagan organisers (collect from many members, pay out the pot), store owners depositing a week of
sales, people who get a new phone and pay rent the same evening, and borrowers who default after an
emergency.

## Detection rules

Every alert carries plain-language evidence, such as *"SIM swap via online, OTP reset 43 min later,
then ₱58,990 sent out within 24h"*. Rules combine into a 0 to 100 risk score:
`100 × (1 − Π(1 − weight/100))`.

| Rule | Fires when | Flagged | Precision |
| --- | --- | ---: | ---: |
| R01 New-device takeover drain | New-device login, credential change within 60 min, ₱5,000+ out within 3h | 96 | 83% |
| R02 SIM swap drain | SIM swap, reset within 24h, ₱5,000+ out within 24h | 30 | 100% |
| R03 Mule pass-through | P2P from 3+ senders totalling ₱10,000+, 80%+ moved on within 24h | 38 | 63% |
| R04 Shared-device ring | Member of a group of 4+ accounts linked by phones or signup IPs, or used an emulator | 177 | 92% |
| R05 First-payment default with fast cash-out | First loan never repaid, 80%+ cashed out within 6h | 37 | 78% |
| R06 Bust-out | 2+ loans repaid, then a loan 2.5x larger defaulted with no payment | 19 | 100% |
| R07 Structuring | 3+ cash-ins at 90 to 100% of the threshold within 7 days | 28 | 71% |

**Results on the default seed:** 261 accounts flagged, 201 of them planted fraud (77% account-level
precision), and 201 of 209 planted fraud accounts caught (96% recall). The misses come from planted evasion:
six patient bust-outs that stay under the 2.5x jump, and two mules that had too few senders or cashed
out too slowly to cross R03's thresholds. Ring detection
also catches takeover victims whose attackers waited too long for R01, because attackers reuse the
same phones across victims.

A test guarantees that no detection model reads the ground-truth labels; only the `eval_*` models do.

## The console

| Case file | Fraud rings |
| --- | --- |
| ![Case file](docs/screenshots/case_file.png) | ![Fraud rings](docs/screenshots/rings.png) |
| **Rule performance** | **Light mode** |
| ![Rule performance](docs/screenshots/rules.png) | ![Overview in light mode](docs/screenshots/overview_light.png) |

The console has light and dark themes, works on phones, and follows the viewer's system setting; switch any time from
the ⋮ menu > Settings. Charts, badges and the risk-score ring adapt to both.

- **Overview:** flagged accounts, weekly alerts by fraud type, and the top case of each kind.
- **Alert queue:** filter by band, rule or name, pick a row, open its case file, export CSV.
- **Case file:** why the account was flagged, its facts, and a timeline that zooms to the key moment
  with the minute-by-minute sequence (SIM swap, reset, new-device login, drain).
- **Fraud rings:** the graph of accounts, shared phones and signup IPs, with members to open.
- **Rule performance:** precision by rule, recall by fraud type, and what the rules miss.

## Run it

Requires Python 3.11 or newer.

```bash
git clone https://github.com/carlojimalegado27/pesoguard-fraud-pipeline.git
cd pesoguard-fraud-pipeline
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
make install          # or: pip install -r requirements-dev.txt
make pipeline         # generate -> ingest -> dbt build (about 30 seconds)
make app              # opens the console at http://localhost:8501
```

The app also builds the warehouse by itself on first launch, so `streamlit run app/streamlit_app.py`
works on a fresh clone.

Other commands: `make test`, `make generate`, `make transform`, and
`python -m pesoguard.pipeline.flow --serve` to run the Prefect flow every day at 06:00.

With Docker:

```bash
docker build -t pesoguard .
docker run -p 8501:8501 pesoguard
```

### Deploy a live demo

On [Streamlit Community Cloud](https://share.streamlit.io), create an app from this repository with
the main file `app/streamlit_app.py`. The first visit builds the warehouse (about a minute).

## Project layout

```
pesoguard/
  synth/        generator: world, honest population, fraud scenarios, look-alikes
  pipeline/     ingestion with contracts, plain-Python steps, Prefect flow
dbt/
  models/
    staging/        typed views over raw tables, with tests
    intermediate/   takeover and SIM-swap sequences, money flows, loan outcomes, rings (Python)
    marts/          fct_alerts, fct_account_risk, dim_accounts, fct_daily_kpis, eval_*
  seeds/rule_catalog.csv
app/            Streamlit console (pages, theme, self-hosted fonts)
tests/          generator, ingestion and end-to-end detection tests
```

## Design notes

- **DuckDB + dbt** keep the project runnable on a laptop with no services, while using the same
  layering and testing a team would use on a cloud warehouse.
- **Labels live in a separate schema** and are only read by evaluation models, the way a real team
  scores rules against closed investigations without leaking outcomes into detection.
- **Carrier IPs are excluded from linking.** Mobile networks put many strangers behind one public IP;
  linking on those would merge thousands of honest customers into one "ring".
- **Rules over a black-box model.** Each alert says exactly what was observed, which is what an
  analyst needs to act and what an auditor needs to review. A scored model is a natural next step.

## Possible next steps

- Train a gradient-boosted model on the intermediate features and compare it with the rules
- Incremental dbt models and a daily partitioned load
- Alert feedback loop: let analysts mark alerts as fraud or cleared and track precision over time

## About

Built by Carlo Jim Alegado, a fraud data analyst working in telco fraud management in the Philippines.
This project is an independent portfolio piece built entirely on synthetic data.

The Plus Jakarta Sans font is included under the SIL Open Font License (see `app/static/fonts`).
