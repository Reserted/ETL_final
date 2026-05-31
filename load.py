"""
LOAD: transformation schema  ->  presentation schema (consolidated BIG TABLE).

Joins each store's cleaned sales facts to its branch / customer / item / payment
dimensions, then stacks Japan + Myanmar into a single presentation."big_table".

Final columns:
  invoice_id, country, city, customer_name, membership, gender,
  product_name, category, quantity, price_original, currency, price_usd,
  line_total_usd, payment_type, date, time, rating
"""

import pandas as pd

from etl_common import (
    SCHEMA_PRESENTATION,
    SCHEMA_TRANSFORM,
    ensure_schemas,
    get_engine,
)

FINAL_COLUMNS = [
    "invoice_id", "country", "city", "customer_name", "membership", "gender",
    "product_name", "category", "quantity", "price_original", "currency",
    "price_usd", "line_total_usd", "payment_type", "date", "time", "rating",
]


def _build_store(engine, store: str) -> pd.DataFrame:
    def read(name):
        return pd.read_sql_table(f"{store}_{name}_cleaned", engine,
                                 schema=SCHEMA_TRANSFORM)

    sales = read("sales_data")
    branch = read("branch")[["id", "city"]]
    customers = read("customers")[["id", "name", "membership", "gender"]]
    items = read("items")[["id", "product_name", "category",
                           "price_original", "currency", "price_usd"]]
    payment = read("payment")[["id", "name"]].rename(
        columns={"name": "payment_type"})

    df = (
        sales
        .merge(branch, left_on="branch_id", right_on="id",
               how="left", suffixes=("", "_b"))
        .merge(customers.rename(columns={"name": "customer_name"}),
               left_on="customer_id", right_on="id",
               how="left", suffixes=("", "_c"))
        .merge(items, left_on="product_id", right_on="id",
               how="left", suffixes=("", "_i"))
        .merge(payment, left_on="payment", right_on="id",
               how="left", suffixes=("", "_p"))
    )
    df["line_total_usd"] = (df["quantity"] * df["price_usd"]).round(2)
    return df[FINAL_COLUMNS]


def load_presentation(engine=None):
    """Create the final consolidated BIG TABLE in the presentation schema."""
    engine = engine or get_engine()
    ensure_schemas(engine, SCHEMA_PRESENTATION)

    japan = _build_store(engine, "japan")
    myanmar = _build_store(engine, "myanmar")
    big_table = pd.concat([japan, myanmar], ignore_index=True)

    big_table.to_sql("big_table", engine, schema=SCHEMA_PRESENTATION,
                     if_exists="replace", index=False)
    print(f"  loaded {SCHEMA_PRESENTATION}.big_table "
          f"({len(big_table)} rows: "
          f"{len(japan)} Japan + {len(myanmar)} Myanmar)")
    return big_table


if __name__ == "__main__":
    print("LOAD: building consolidated presentation.big_table ...")
    load_presentation()
    print("LOAD: done.")
