"""
generate_data.py
-----------------
Generates a synthetic retail data warehouse (star schema) and deliberately
injects realistic data quality issues into the raw layer — the same kind of
issues an ETL/DWH validation engineer catches before data reaches reporting.

Tables:
    dim_customers  - customer master data
    dim_products   - product catalog
    dim_date       - calendar dimension
    fact_orders    - order line items (the fact table)

Run:
    python src/generate_data.py
"""

import numpy as np
import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)

N_CUSTOMERS = 500
N_PRODUCTS = 120
N_ORDERS = 8000
DATE_START = datetime(2023, 1, 1)
DATE_END = datetime(2024, 12, 31)

CATEGORIES = ["Home & Kitchen", "Electronics", "Beauty & Personal Care",
              "Grocery", "Apparel", "Sports & Outdoors"]

REGIONS = ["Bavaria", "North Rhine-Westphalia", "Baden-Württemberg",
           "Berlin", "Hesse", "Saxony"]


# ---------------------------------------------------------------------------
# DIM_CUSTOMERS
# ---------------------------------------------------------------------------
def generate_customers(n=N_CUSTOMERS):
    rows = []
    for i in range(1, n + 1):
        rows.append({
            "customer_id": i,
            "customer_name": fake.name(),
            "email": fake.email(),
            "region": random.choice(REGIONS),
            "signup_date": fake.date_between(start_date=DATE_START, end_date=DATE_END),
        })
    df = pd.DataFrame(rows)

    # --- inject issues ---
    # 1. Duplicate customer rows (same customer_id appears twice, e.g. re-extract bug)
    dupes = df.sample(8, random_state=1)
    df = pd.concat([df, dupes], ignore_index=True)

    # 2. Missing emails (nulls)
    null_idx = df.sample(15, random_state=2).index
    df.loc[null_idx, "email"] = None

    # 3. Inconsistent region formatting (case/whitespace issues)
    messy_idx = df.sample(20, random_state=3).index
    df.loc[messy_idx, "region"] = df.loc[messy_idx, "region"].str.lower() + "  "

    return df


# ---------------------------------------------------------------------------
# DIM_PRODUCTS
# ---------------------------------------------------------------------------
def generate_products(n=N_PRODUCTS):
    rows = []
    for i in range(1, n + 1):
        rows.append({
            "product_id": i,
            "product_name": fake.word().capitalize() + " " + fake.word().capitalize(),
            "category": random.choice(CATEGORIES),
            "unit_price": round(random.uniform(3, 250), 2),
        })
    df = pd.DataFrame(rows)

    # --- inject issues ---
    # 1. A handful of negative / zero prices (should never happen — business rule violation)
    bad_price_idx = df.sample(6, random_state=4).index
    df.loc[bad_price_idx, "unit_price"] = df.loc[bad_price_idx, "unit_price"] * -1

    # 2. Missing category
    null_cat_idx = df.sample(5, random_state=5).index
    df.loc[null_cat_idx, "category"] = None

    return df


# ---------------------------------------------------------------------------
# DIM_DATE
# ---------------------------------------------------------------------------
def generate_dates():
    dates = pd.date_range(DATE_START, DATE_END, freq="D")
    df = pd.DataFrame({"date_id": dates})
    df["year"] = df["date_id"].dt.year
    df["month"] = df["date_id"].dt.month
    df["day"] = df["date_id"].dt.day
    df["day_of_week"] = df["date_id"].dt.day_name()
    return df


# ---------------------------------------------------------------------------
# FACT_ORDERS
# ---------------------------------------------------------------------------
def generate_orders(n=N_ORDERS, customer_df=None, product_df=None):
    valid_customer_ids = customer_df["customer_id"].unique().tolist()
    valid_product_ids = product_df["product_id"].unique().tolist()

    rows = []
    for i in range(1, n + 1):
        order_date = fake.date_between(start_date=DATE_START, end_date=DATE_END)
        qty = random.randint(1, 10)
        rows.append({
            "order_id": i,
            "customer_id": random.choice(valid_customer_ids),
            "product_id": random.choice(valid_product_ids),
            "order_date": order_date,
            "quantity": qty,
        })
    df = pd.DataFrame(rows)

    # --- inject issues ---
    # 1. Orphaned foreign keys — referencing customers/products that don't exist
    #    (classic ETL bug: source deleted a record after extract began)
    orphan_idx = df.sample(25, random_state=6).index
    df.loc[orphan_idx, "customer_id"] = df.loc[orphan_idx, "customer_id"] + 99000

    orphan_prod_idx = df.sample(18, random_state=7).index
    df.loc[orphan_prod_idx, "product_id"] = df.loc[orphan_prod_idx, "product_id"] + 99000

    # 2. Duplicate order_id (primary key violation — should be unique)
    dupe_orders = df.sample(12, random_state=8)
    df = pd.concat([df, dupe_orders], ignore_index=True)

    # 3. Negative / zero quantity (business rule violation)
    bad_qty_idx = df.sample(10, random_state=9).index
    df.loc[bad_qty_idx, "quantity"] = df.loc[bad_qty_idx, "quantity"] * -1

    # 4. Null order_date
    null_date_idx = df.sample(14, random_state=10).index
    df.loc[null_date_idx, "order_date"] = None

    # 5. Future-dated orders (impossible / source system clock error)
    future_idx = df.sample(7, random_state=11).index
    df.loc[future_idx, "order_date"] = datetime(2027, 1, 1).date()

    return df


if __name__ == "__main__":
    customers = generate_customers()
    products = generate_products()
    dates = generate_dates()
    orders = generate_orders(customer_df=customers, product_df=products)

    customers.to_csv("data/raw/dim_customers.csv", index=False)
    products.to_csv("data/raw/dim_products.csv", index=False)
    dates.to_csv("data/raw/dim_date.csv", index=False)
    orders.to_csv("data/raw/fact_orders.csv", index=False)

    print("Generated raw (dirty) data:")
    print(f"  dim_customers : {len(customers):>6} rows")
    print(f"  dim_products  : {len(products):>6} rows")
    print(f"  dim_date      : {len(dates):>6} rows")
    print(f"  fact_orders   : {len(orders):>6} rows")
