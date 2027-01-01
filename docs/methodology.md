# Methodology & Alert Tuning Notes

- **Deterministic generation:** `generate_aml_db.py` (`seed=42`) injects scenario cohorts (`10`, `25`, `42`, `77`, `88`, `150`) into a synthetic SQLite database.
- **Consolidated triage queue:** `alert_queue` unifies all four rules via CTEs and `UNION ALL`, applying severity ordering outside the union subquery for SQLite compatibility.
- **Overlap handling:** Structuring and pass-through cohorts also surface in monthly KYC deviation checks, reflecting realistic multi-rule alert overlap during L1/L2 triage.
