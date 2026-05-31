"""
ANALYTICS: 5 insights from the consolidated presentation.big_table.

Reads the final table back from PostgreSQL and prints five business insights.
All monetary figures use the standardized USD line totals.
"""

import pandas as pd

from etl_common import SCHEMA_PRESENTATION, get_engine


def insights(engine=None):
    engine = engine or get_engine()
    df = pd.read_sql_table("big_table", engine, schema=SCHEMA_PRESENTATION)

    print("\n" + "=" * 70)
    print("5 INSIGHTS FROM THE CONSOLIDATED SALES DATA (USD)")
    print("=" * 70)

    # 1. Revenue by country
    rev = df.groupby("country")["line_total_usd"].sum().sort_values(ascending=False)
    print("\n1. Total revenue by country (USD):")
    for country, val in rev.items():
        print(f"     {country:<10} ${val:,.2f}")
    print(f"   -> {rev.idxmax()} generates the most revenue "
          f"(${rev.max():,.0f} vs ${rev.min():,.0f}).")

    # 2. Top 5 product categories by revenue
    cat = df.groupby("category")["line_total_usd"].sum().sort_values(ascending=False)
    print("\n2. Top product categories by revenue (USD):")
    for c, v in cat.head(5).items():
        print(f"     {c:<28} ${v:,.2f}")
    print(f"   -> '{cat.idxmax()}' is the best-selling category overall.")

    # 3. Best-selling individual products by units sold
    units = df.groupby(["country", "product_name"])["quantity"].sum() \
              .sort_values(ascending=False)
    print("\n3. Top 5 products by units sold:")
    for (country, prod), q in units.head(5).items():
        print(f"     {q:>5} units  {prod} ({country})")

    # 4. Payment method popularity
    pay = df["payment_type"].value_counts()
    pay_pct = (pay / pay.sum() * 100).round(1)
    print("\n4. Payment method usage (share of transactions):")
    for m, p in pay_pct.items():
        print(f"     {m:<14} {p:>5}%")
    print(f"   -> '{pay.idxmax()}' is the most used payment method.")

    # 5. Customer rating: average + by membership tier
    avg_rating = df["rating"].mean()
    by_member = df.groupby("membership")["rating"].mean().sort_values(ascending=False)
    print(f"\n5. Average customer rating: {avg_rating:.2f} / 10")
    print("   By membership tier:")
    for m, r in by_member.items():
        print(f"     {m:<10} {r:.2f}")
    best = by_member.idxmax()
    print(f"   -> '{best}' customers rate the experience highest "
          f"({by_member.max():.2f}).")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    insights()
