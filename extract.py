"""
EXTRACT: source CSV files  ->  staging schema (raw, as-is).

Loads every Japan and Myanmar source CSV into the `staging` schema of the
PostgreSQL database.  Sales tables are namespaced per store (japan_sales_data /
myanmar_sales_data) because both layers share one physical database.
"""

import pandas as pd

from etl_common import (
    JAPAN_DIR,
    MYANMAR_DIR,
    SCHEMA_STAGING,
    ensure_schemas,
    get_engine,
)

# (csv path, staging table name)
SOURCE_FILES = [
    (JAPAN_DIR / "japan_branch.csv", "japan_branch"),
    (JAPAN_DIR / "japan_Customers.csv", "japan_customers"),
    (JAPAN_DIR / "japan_items.csv", "japan_items"),
    (JAPAN_DIR / "japan_payment.csv", "japan_payment"),
    (JAPAN_DIR / "sales_data.csv", "japan_sales_data"),
    (MYANMAR_DIR / "myanmar_branch.csv", "myanmar_branch"),
    (MYANMAR_DIR / "myanmar_customers.csv", "myanmar_customers"),
    (MYANMAR_DIR / "myanmar_items.csv", "myanmar_items"),
    (MYANMAR_DIR / "myanmar_payment.csv", "myanmar_payment"),
    (MYANMAR_DIR / "sales_data.csv", "myanmar_sales_data"),
]


def load_csv(engine=None):
    """Load all source CSVs into the staging schema (raw, no transformation)."""
    engine = engine or get_engine()
    ensure_schemas(engine, SCHEMA_STAGING)

    for csv_path, table_name in SOURCE_FILES:
        df = pd.read_csv(csv_path)
        df.to_sql(
            table_name,
            engine,
            schema=SCHEMA_STAGING,
            if_exists="replace",
            index=False,
        )
        print(f"  staged {SCHEMA_STAGING}.{table_name:<20} <- "
              f"{csv_path.name:<22} ({len(df):>4} rows)")
    return engine


if __name__ == "__main__":
    print("EXTRACT: loading source CSVs into staging schema ...")
    load_csv()
    print("EXTRACT: done.")
