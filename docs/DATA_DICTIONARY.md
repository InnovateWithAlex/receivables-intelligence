# CSV import and export

Download `/api/sample` or use `data/invoices.csv` as the template (all synthetic). UTF-8 or UTF-8 BOM; exact headers and order; comma delimiter; properly quoted fields; max 2 MB, 1–2,000 records. Report date fixed 2026-11-30. Only one currency EUR. Amounts are decimal numbers without separators, 0 to 100,000,000 and at most two decimals. Dates ISO YYYY-MM-DD. Open records include cumulative applied amounts as of the report date, not individual cash events.

| Field | Definition |
|---|---|
| invoice_id | Required unique identifier, case-insensitive duplicate check |
| customer | Required exact customer grouping label; use a consistent name |
| invoice_date | Issue date, not after reporting date |
| due_date | Contractual due date, not earlier than issue date |
| gross | Original gross receivable |
| cash_paid | Cumulative cash applied to invoice at reporting date |
| credit_applied | Cumulative applied credit notes/non-cash deductions at reporting date |
| disputed | Portion of remaining open balance disputed |
| final_cash_date | Optional final settlement date for positive invoices fully settled by cash without credits; empty otherwise |

Gross >= cash + credit; disputed <= gross - cash - credit. Zero gross permitted with zero deductions/dispute and no final settlement date. Current due today is not overdue. Invalid records are rejected with row details when available; previous UI state retained. Input text must be nonempty, trimmed, <=100 characters, no control characters and no leading formula markers (`=`, `+`, `-`, `@` and fullwidth forms). Use invoice IDs like INV-001 rather than leading hyphens. CSV exports quote fields using Python CSV and additionally prefix dangerous formula-like text with an apostrophe. The export is a worklist, not an import template: it includes customer exposure, score factors, history counts and action/assumption fields. No actual cash receipts are posted. Imported files and exports should be stored outside the Git working tree. This application does not persist them on disk or send them externally. Do not share raw business records or use them in public demonstrations.
