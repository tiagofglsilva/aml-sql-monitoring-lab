import random
import sqlite3
from datetime import datetime, timedelta

DB_NAME = "aml_realistic.db"
random.seed(42)  # Deterministic output for repeatable SQL exercises

COUNTRIES_LOW = ["PT", "ES", "FR", "DE", "LU", "NL", "IT", "IE"]
COUNTRIES_MED = ["HK", "SG", "CN", "US", "GB", "AE", "BR"]
COUNTRIES_HIGH = ["KY", "VG", "PA", "CY", "BS"]  # Sample high-risk jurisdictions for rule testing

SECTORS = [
    "Retail",
    "IT Consulting",
    "Import/Export",
    "Real Estate",
    "Hospitality",
    "Logistics",
    "Individual - Salaried",
    "Individual - Freelancer",
]

TX_TYPES = ["SEPA", "SWIFT", "CASH", "CARD"]

FIRST_NAMES = ["Joao", "Maria", "Carlos", "Ana", "Wei", "Li", "Elena", "Lucas", "Sofia", "Miguel"]
LAST_NAMES = ["Silva", "Santos", "Ferreira", "Garcia", "Chen", "Wang", "Lopez", "Costa", "Martins", "Zhang"]
COMPANY_SUFFIX = ["Lda", "S.A.", "SL", "Trading Ltd", "Holdings", "Consulting"]


def random_date(start_dt: datetime, end_dt: datetime) -> datetime:
    """Return a uniform random date between start_dt and end_dt."""
    delta = end_dt - start_dt
    return start_dt + timedelta(days=random.randint(0, delta.days))


def main() -> None:
    """Generate a synthetic SQLite AML database with baseline and red-flag patterns."""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS transactions")
    cur.execute("DROP TABLE IF EXISTS customers")

    cur.execute(
        """
        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            customer_type TEXT NOT NULL,      -- 'INDIVIDUAL' or 'CORPORATE'
            country TEXT NOT NULL,
            sector TEXT NOT NULL,
            risk_level TEXT NOT NULL,         -- 'LOW', 'MEDIUM', or 'HIGH'
            onboarding_date TEXT NOT NULL,
            expected_monthly_volume REAL NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE transactions (
            tx_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            tx_date TEXT NOT NULL,
            amount_eur REAL NOT NULL,
            direction TEXT NOT NULL,          -- 'IN' or 'OUT'
            tx_type TEXT NOT NULL,            -- 'SEPA', 'SWIFT', 'CASH', or 'CARD'
            counterparty_country TEXT NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        )
        """
    )

    start_global = datetime(2025, 1, 1)
    end_global = datetime(2026, 12, 31)

    customers = []
    for cid in range(1, 151):
        ctype = "CORPORATE" if random.random() < 0.45 else "INDIVIDUAL"
        if ctype == "CORPORATE":
            name = f"{random.choice(LAST_NAMES)} {random.choice(COMPANY_SUFFIX)}"
            sector = random.choice(SECTORS[:6])
            expected_vol = round(random.uniform(15000, 120000), 2)
        else:
            name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            sector = random.choice(SECTORS[6:])
            expected_vol = round(random.uniform(1500, 8000), 2)

        country = random.choices(
            COUNTRIES_LOW + COUNTRIES_MED,
            weights=[10] * len(COUNTRIES_LOW) + [3] * len(COUNTRIES_MED),
        )[0]

        risk_level = random.choices(["LOW", "MEDIUM", "HIGH"], weights=[60, 28, 12])[0]
        onb_date = random_date(datetime(2021, 1, 1), datetime(2025, 6, 1)).strftime("%Y-%m-%d")

        customers.append((cid, name, ctype, country, sector, risk_level, onb_date, expected_vol))

    cur.executemany(
        """
        INSERT INTO customers (
            customer_id, full_name, customer_type, country, sector,
            risk_level, onboarding_date, expected_monthly_volume
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        customers,
    )

    tx_rows = []

    # 1. Baseline normal transactions (~4,800 rows)
    for cid, _, ctype, _, _, risk, _, expected_vol in customers:
        n_tx = random.randint(20, 45)
        for _ in range(n_tx):
            tx_dt = random_date(start_global, end_global).strftime("%Y-%m-%d")
            direction = random.choice(["IN", "OUT"])
            base_amt = (expected_vol / 10.0) if ctype == "CORPORATE" else (expected_vol / 6.0)
            amount = round(max(20.0, random.gauss(base_amt, base_amt * 0.45)), 2)

            if risk == "HIGH" and random.random() < 0.25:
                cp_country = random.choice(COUNTRIES_HIGH)
                tx_type = "SWIFT"
            else:
                cp_country = random.choices(
                    COUNTRIES_LOW + COUNTRIES_MED,
                    weights=[10] * len(COUNTRIES_LOW) + [2] * len(COUNTRIES_MED),
                )[0]
                tx_type = random.choices(TX_TYPES, weights=[50, 20, 10, 20])[0]

            tx_rows.append((cid, tx_dt, amount, direction, tx_type, cp_country))

    # 2. Injected AML red-flag scenarios for SQL practice

    # A) Cash structuring (repeated deposits just under EUR 10,000) -> customers 10 and 25
    for cid in [10, 25]:
        base_day = datetime(2026, 11, 10)
        for i in range(6):
            tx_dt = (base_day + timedelta(days=i)).strftime("%Y-%m-%d")
            amount = round(random.uniform(9100, 9900), 2)
            tx_rows.append((cid, tx_dt, amount, "IN", "CASH", "PT"))

    # B) Rapid pass-through (large inbound SWIFT followed by ~96-99% outbound within 24h) -> customers 42 and 77
    for cid in [42, 77]:
        base_day = datetime(2026, 10, 5)
        for i in range(4):
            in_dt = base_day + timedelta(days=i * 7)
            out_dt = in_dt + timedelta(days=1)
            amt_in = round(random.uniform(45000, 85000), 2)
            amt_out = round(amt_in * random.uniform(0.96, 0.99), 2)
            tx_rows.append((cid, in_dt.strftime("%Y-%m-%d"), amt_in, "IN", "SWIFT", "HK"))
            tx_rows.append(
                (cid, out_dt.strftime("%Y-%m-%d"), amt_out, "OUT", "SWIFT", random.choice(COUNTRIES_HIGH))
            )

    # C) KYC profile deviation (> 5x expected monthly volume in December 2026) -> customer 88
    for i in range(5):
        tx_dt = f"2026-12-{5 + i * 3:02d}"
        tx_rows.append((88, tx_dt, round(random.uniform(35000, 55000), 2), "IN", "SWIFT", "CN"))

    # D) Dormant HIGH-risk customer (no transactions) -> customer 150
    tx_rows = [row for row in tx_rows if row[0] != 150]
    cur.execute("UPDATE customers SET risk_level = 'HIGH' WHERE customer_id = 150")

    cur.executemany(
        """
        INSERT INTO transactions (
            customer_id, tx_date, amount_eur, direction, tx_type, counterparty_country
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        tx_rows,
    )

    conn.commit()
    conn.close()
    print(f"Created {DB_NAME} | Customers: {len(customers)} | Transactions: {len(tx_rows)}")


if __name__ == "__main__":
    main()