"""
Orchestrator: run the full ETL pipeline end to end against PostgreSQL.

    Extract  -> staging
    Transform-> transformation
    Load     -> presentation
    Analytics-> 5 insights
"""

from analytics import insights
from etl_common import get_engine
from extract import load_csv
from load import load_presentation
from transform import clean_sqlite_table


def main():
    engine = get_engine()

    print("\n[1/4] EXTRACT")
    load_csv(engine)

    print("\n[2/4] TRANSFORM")
    clean_sqlite_table(engine)

    print("\n[3/4] LOAD")
    load_presentation(engine)

    print("\n[4/4] ANALYTICS")
    insights(engine)

    print("Pipeline complete.")


if __name__ == "__main__":
    main()
