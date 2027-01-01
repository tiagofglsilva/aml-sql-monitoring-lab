# AML Transaction Monitoring SQL Lab

Local SQLite lab (`aml_realistic.db`) designed to prototype and validate SQL detection rules for cross-border financial crime typologies: cash structuring, rapid SWIFT pass-through, KYC monthly-volume deviation, and high-risk dormancy.

## Data Model
- `customers`: onboarding attributes (`customer_type`, `country`, `sector`, `risk_level`, `onboarding_date`, `expected_monthly_volume`).
- `transactions`: ledger records (`tx_date`, `amount_eur`, `direction`, `tx_type`, `counterparty_country`).
- Synthetic dataset generated deterministically (`seed=42`) via `generate_aml_db.py` - no real client or institution data.

## Quick Start
Run `py -3.12 .\generate_aml_db.py` and open `queries.sql` in VS Code against `aml_realistic.db` to execute the individual checks and the consolidated `alert_queue` triage query.

## Implemented Detection Rules (`queries.sql`)
1. **Cash Structuring (Smurfing):** Aggregates `CASH` operations just below EUR 10,000 (`9000-9999.99`) with `GROUP BY` and `HAVING`.
2. **Rapid Pass-Through:** Self-joins `transactions` on `customer_id` using `julianday()` (`0-2` days) and `amount_eur` ratio (`0.9-1.1`) for `SWIFT` flows.
3. **KYC Profile Deviation:** Compares monthly `SUM(amount_eur)` via `strftime('%Y-%m', tx_date)` against `expected_monthly_volume` (`>= 3x`).
4. **High-Risk Dormancy:** Uses `LEFT JOIN ... WHERE t.tx_id IS NULL` to surface `HIGH`-risk profiles with zero recorded activity.

## Compliance Takeaways
- **Rating lag vs. behavior:** Structuring and pass-through alerts frequently hit `LOW`-risk profiles first, reinforcing dynamic behavioral rules over static KYC ratings.
- **SQLite date hygiene:** String subtraction on ISO dates breaks across boundaries; `julianday()` avoids false day-delta calculations.
- **Threshold tuning:** Rounding inside `HAVING` can distort boundary alerts; keep `ROUND()` in `SELECT` and evaluate raw ratios in filters.
