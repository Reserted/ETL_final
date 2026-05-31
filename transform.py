"""
TRANSFORM: staging schema  ->  transformation schema (cleaned + standardized).

Cleaning performed:
  * strip stray quote characters / whitespace from column names
  * strip whitespace inside text columns, empty strings -> NULL
  * drop exact duplicate rows (sales_data has 49 dupes per store)
  * coerce data types (ids -> int, date -> date, time -> time, rating -> float)

Standardization across the two stores:
  * Myanmar items.name  -> product_name,  items.type -> category
  * Myanmar customers.type -> membership   (matches Japan's column)
  * a `country` column is stamped onto every cleaned table
  * a standardized USD price is added to items while the original price and a
    `currency` code are kept for traceability
"""

import numpy as np
import pandas as pd

from etl_common import (
    JPY_TO_USD,
    SCHEMA_STAGING,
    SCHEMA_TRANSFORM,
    ensure_schemas,
    get_engine,
)


def _clean_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Generic cleaning applied to every table."""
    # 1. tidy column names (sales_data headers arrive as "'invoice_id'" etc.)
    df.columns = [str(c).strip().strip("'").strip('"').strip() for c in df.columns]
    # 2. strip whitespace inside text columns
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
        # 3. empty strings -> NaN
        df[col] = df[col].replace({"": np.nan, "nan": np.nan, "None": np.nan})
    # 4. drop exact duplicate rows and fully-empty rows
    df = df.dropna(how="all").drop_duplicates().reset_index(drop=True)
    return df


def _clean_sales(df: pd.DataFrame, country: str) -> pd.DataFrame:
    df = _clean_frame(df)
    df = df.dropna(subset=["invoice_id"])
    for col in ["branch_id", "customer_id", "product_id", "quantity", "payment"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
    df["time"] = pd.to_datetime(df["time"], format="%H:%M:%S",
                                errors="coerce").dt.time
    df = df.dropna(subset=["branch_id", "customer_id", "product_id"])
    df["country"] = country
    return df.reset_index(drop=True)


def _clean_items(df: pd.DataFrame, country: str, currency: str) -> pd.DataFrame:
    df = _clean_frame(df)
    # standardize column names across stores
    df = df.rename(columns={"name": "product_name", "type": "category"})
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df = df.dropna(subset=["product_name", "price"])
    # keep original price + currency, add standardized USD price
    df["currency"] = currency
    rate = JPY_TO_USD if currency == "JPY" else 1.0
    df["price_usd"] = (df["price"] * rate).round(2)
    df = df.rename(columns={"price": "price_original"})
    df["country"] = country
    return df[["id", "product_name", "category", "price_original",
               "currency", "price_usd", "country"]].reset_index(drop=True)


def _clean_customers(df: pd.DataFrame, country: str) -> pd.DataFrame:
    df = _clean_frame(df)
    # Myanmar uses `type`; Japan uses `membership` -> unify to `membership`
    df = df.rename(columns={"type": "membership"})
    df = df.dropna(subset=["name"])
    df["country"] = country
    return df[["id", "name", "membership", "gender", "country"]]


def _clean_simple(df: pd.DataFrame, country: str) -> pd.DataFrame:
    """branch / payment lookup tables."""
    df = _clean_frame(df)
    df["country"] = country
    return df


def clean_sqlite_table(engine=None):
    """Read staging tables, clean + standardize, write to transformation schema."""
    engine = engine or get_engine()
    ensure_schemas(engine, SCHEMA_TRANSFORM)

    def read(table):
        return pd.read_sql_table(table, engine, schema=SCHEMA_STAGING)

    cleaned = {
        "japan_branch_cleaned":      _clean_simple(read("japan_branch"), "Japan"),
        "japan_customers_cleaned":   _clean_customers(read("japan_customers"), "Japan"),
        "japan_items_cleaned":       _clean_items(read("japan_items"), "Japan", "JPY"),
        "japan_payment_cleaned":     _clean_simple(read("japan_payment"), "Japan"),
        "japan_sales_data_cleaned":  _clean_sales(read("japan_sales_data"), "Japan"),
        "myanmar_branch_cleaned":    _clean_simple(read("myanmar_branch"), "Myanmar"),
        "myanmar_customers_cleaned": _clean_customers(read("myanmar_customers"), "Myanmar"),
        "myanmar_items_cleaned":     _clean_items(read("myanmar_items"), "Myanmar", "USD"),
        "myanmar_payment_cleaned":   _clean_simple(read("myanmar_payment"), "Myanmar"),
        "myanmar_sales_data_cleaned":_clean_sales(read("myanmar_sales_data"), "Myanmar"),
    }

    for table, df in cleaned.items():
        df.to_sql(table, engine, schema=SCHEMA_TRANSFORM,
                  if_exists="replace", index=False)
        print(f"  cleaned {SCHEMA_TRANSFORM}.{table:<28} ({len(df):>4} rows)")
    return engine


if __name__ == "__main__":
    print("TRANSFORM: cleaning + standardizing staging tables ...")
    clean_sqlite_table()
    print("TRANSFORM: done.")
