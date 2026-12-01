# Financial methodology and reconciliation

As-of date 2026-11-30; 30-day scenario through 2026-12-30. All monetary inputs EUR, nonnegative, max two decimals; invoice records contain cumulative cash and applied credits as at the reporting date. The model does not independently verify transactions or their posting dates. Gross less cash paid less applied credit equals opening balance. Dispute is a subset of opening, not another deduction. Overdue means due date strictly before reporting date. Buckets: current <=0, 1–30, 31–60, 61–90, >=91 days. Zero balance rows contribute no open exposure. Historical cash settlement observations use final cash date minus due date in calendar days (signed), for closed positive cash-only invoices with no credit, final date between invoice date and reporting date. Minimum three observations for median; otherwise neutral behaviour factor. No imputation of actual payment days.

| Cohort | Opening | Disputed | Eligible | Rate | Cash | Remaining |
|---|---:|---:|---:|---:|---:|---:|
| Current | 450000 | 0 | 0 | 0% | 0 | 450000 |
| 1–30 | 320000 | 0 | 320000 | 60% | 192000 | 128000 |
| 31–60 | 230000 | 25000 | 205000 | 45% | 92250 | 137750 |
| 61–90 | 150000 | 0 | 150000 | 25% | 37500 | 112500 |
| 91+ | 100000 | 15000 | 85000 | 10% | 8500 | 91500 |
| Total | 1250000 | 40000 | 760000 | — | 330250 | 919750 |

Open rows also contain €20,000 already-applied cash and €10,000 already-applied credits. They are not counted as scenario receipts. Total gross of open rows is €1,280,000. Original €343,000 recovery less (€25,000 × 45% + €15,000 × 10%) = €330,250. Scenario receipts are rounded half-up per invoice to cents. No future ageing rebucketing: the remaining balances stay in opening cohorts. Current balances do not collect in this scenario. Disputed balances remain open and outside ordinary recovery. No separate dispute-resolution cash model is implemented. All recovery rates must be 0–100%; override amount cannot exceed eligible customer balance. The override replaces the cohort-based customer total and allocates FIFO by due date then invoice ID. Status/date are management planning fields, not actual receipts. Recalculation always uses original records and replaces previous scenario state; never accumulates cash.

## Deterministic ranking

For each customer with eligible overdue balance E > 0:

- Materiality M = E / maximum eligible balance across open customers. If maximum is zero, M = 0.
- Urgency U = eligible-balance-weighted mean of min(days overdue, 120)/120 for eligible invoices.
- Behaviour B = clip(median historical final cash lateness, 0, 60)/60 when at least 3 qualifying observations; otherwise B = 0.5 (neutral, not evidence of actual lateness).
- Score = round half-up to 2 decimals of 100 × (0.50 M + 0.35 U + 0.15 B). Customers with no eligible balances score 0, though may have a dispute resolution action. Displayed factor percentages are individually rounded and may not reconstruct the exact score to the last cent.
- Manual rank values 1–500 are sorted before auto-ranked customers, lower rank first. Ties: descending rounded score, descending eligible balance, case-insensitive customer name, then exact name. Multiple manual ranks can tie; ordering remains deterministic. Score is independent of recovery rates and assumed cash, and is not a credit rating, prediction or probability.

Suggested default actions request payment commitments for eligible balances, route disputes where applicable, resolve disputes if no eligible balance, or monitor due dates for current-only customers. User can edit owner/action/date/status and override priority/recovery. Explicit target dates are within the 30-day scenario window. Nothing posts cash or modifies invoices.

## DSO proxy

Snapshot opening AR / assumed annual credit sales × 365; remaining opening AR / assumed annual credit sales × 365; recovery / assumed annual credit sales × 365. At €12m: 38.02, 27.98 and 10.05 days respectively, each rounded independently. Not annual average DSO, not a future balance forecast. Zero sales returns N/A. No new invoicing, credits, write-offs or FX changes in the scenario. Liquidity impact is potential gross cash receipts, not net cash flow or borrowing reduction.
