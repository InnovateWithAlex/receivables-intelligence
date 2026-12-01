# Receivables Intelligence

*App Studio · Build. Show. Share. · Episode V03 · Software release 1.0.0*

An ageing report can explain how much money customers owe. It cannot, on its own, tell a finance team where to intervene or how much cash its collection plan might release.

Receivables Intelligence is a local decision tool for credit control, finance business partners, controllers and SME leaders. It connects exposure, an explainable customer worklist, management actions and an illustrative 30-day collection scenario. It does not execute collection activity or predict customer payments.

## Demonstration: €800,000 overdue. Where do you start?

| Measure | Synthetic scenario |
|---|---:|
| Opening receivables | €1,250,000 |
| Overdue receivables | €800,000 |
| Over 60 days overdue | €250,000 |
| Disputed overdue exposure | €40,000 |
| Eligible overdue exposure | €760,000 |
| Assumed 30-day cash recovery | €330,250 |
| Remaining opening receivables | €919,750 |
| Annual credit sales assumption | €12,000,000 |
| Equivalent snapshot DSO reduction | 10.05 days |

The original illustrative aggregate recovery of €343,000 assumed all overdue balances were eligible. At invoice level, €25,000 in the 31–60 cohort and €15,000 in the 91+ cohort are disputed. Excluding them lowers assumed cash by €12,750. The result is a scenario, not a forecast or claim of business savings. DSO endpoints and difference are independently rounded to two decimals; subtracting the displayed endpoints may differ by 0.01 day.

## Decision workflow

1. Reconcile open invoices to ageing and customer totals.
2. Review eligible exposure and the transparent priority factors.
3. Select a customer and inspect invoices, payments, credits and disputes.
4. Set an action, responsible owner, target date, status and optional priority/recovery overrides.
5. Apply cohort collection assumptions; review cash receipts, remaining opening cohorts and snapshot DSO proxy.
6. Export a collection worklist for local use. Status changes are not accounting entries.

![Synthetic dashboard](assets/dashboard.png)

## Run on Windows

Python 3.11.9 was used for operator acceptance; the development tests used Python 3.13. The compiled frontend is included, so Node and the TypeScript compiler are not needed to run it. In the repository directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8767 --no-access-log
```

Open http://127.0.0.1:8767. Stop with Ctrl+C. The operator can use the already tested shared Socials Python environment instead if its dependency imports and tests pass. No cloud or runtime AI service is required. Do not bind to 0.0.0.0 or deploy to the internet. This is a local demonstrator without enterprise authentication, persistence or access controls.

## Financial methodology and data

See [methodology](docs/METHODOLOGY.md) and [CSV dictionary](docs/DATA_DICTIONARY.md). The reporting date is fixed at 30 November 2026; the scenario window ends 30 December. Historical observations are final full cash settlement dates for cash-only closed invoices, not averages of payment transactions. Credit notes are already-applied non-cash reductions, not recovery. Current and disputed balances are excluded from ordinary recovery. No new invoices, credit notes, write-offs or future-age rebucketing are simulated. The model uses Decimal and cent rounding; payment-rate calculations round per invoice, half-up.

## Technical design and verification

Python Decimal → FastAPI local endpoints → compiled TypeScript → CSS/SVG charts and HTML worklist. API paths: `GET /api/baseline`, `GET /api/sample`, `POST /api/import` (UTF-8 CSV bytes), `POST /api/scenario` (JSON), `POST /api/export` (JSON to worklist CSV), `GET /openapi.json`. No external interactive API documentation CDN is loaded. The server serves static application files and does not save submitted records. The browser keeps scenarios in memory; reset/reload replaces the scenario with synthetic data. Do not place private import/export files in this repository. See [privacy and licensing review](docs/PRIVACY_LICENSING.md).

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Expected 139 passing tests, including 81 independent integer-cohort calculations. Browser evidence: 18 recorded checks in an explicit in-process ASGI bridge using real compiled UI and financial engine, including a full-screen-control-presence check (not actual full-screen) and export initiation (not actual browser download). The operator confirmed 139 tests and all ten Windows acceptance items, including actual full-screen and download, on 1 December 2026. See `docs/regression-results.txt`, `docs/browser-results.json` and `docs/RELEASE_VERIFICATION.md`.

Build TypeScript with `tsc -p tsconfig.json` when changing UI source. Browser tests use `python scripts/browser_check.py` with Chromium installed via Playwright; in restricted environments set `ASGI_BRIDGE=1`. Media: `python scripts/record_demo.py --output <separate-review-folder>` after synthetic browser captures, with Pillow, FFmpeg and installed system fonts. It creates six settled scenes rather than continuously interpolated financial values. No third-party sound samples; original procedural music. Finished audio/video files are held outside Git.

## Limitations and release status

Single reporting date, EUR only, simplified history, 2,000 records maximum, no ERP integration, no credit scoring, no prediction, no payment posting, no automated correspondence and no multi-user workflow. Score is an explainable prioritisation heuristic, not payment probability. Manual ranking is an override only. Recovery overrides are allocated to oldest eligible invoices first and replace, not supplement, the cohort scenario for that customer. Data imports require the provided schema, including already-applied cash/credits as of reporting date. Do not supply live or confidential data for review or publication.

AI-assisted development supported implementation and documentation. Deterministic code performs the financial calculations. Operator acceptance was confirmed and the application formally accepted and frozen on 1 December 2026. Original source and associated software documentation are owner-authorised under the [MIT licence](LICENSE), copyright (c) 2026 Alexander Naudé. Third-party components retain their own licences. Finished promotional videos and soundtrack are not part of this source distribution and have separate distribution conditions. Public source release was authorised on 1 December 2026, subject to final publication checks. Software version 1.0.0 is independent of the historical API version 0.1.0.
