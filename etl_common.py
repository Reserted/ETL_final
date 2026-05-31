"""
Shared configuration and helpers for the Japan + Myanmar ETL pipeline.

All three layers live in the same Render PostgreSQL database, separated by
schema:

    staging         -> raw CSVs loaded as-is (extract.py)
    transformation  -> cleaned / standardized tables (transform.py)
    presentation    -> the single consolidated BIG TABLE (load.py)

The connection string is read from the DATABASE_URL environment variable when
present, falling back to the Render instance used for this activity.  Avoid
committing real credentials to a shared repo in production work.
"""

import os
from pathlib import Path

from sqlalchemy import create_engine, text

# --- Connection -------------------------------------------------------------
_DEFAULT_URL = (
    "postgresql+psycopg2://new_yto8_user:o2QnmkWJ78aYaOOAdiRbuEz0xvKCzlwT"
    "@dpg-d8e1htvavr4c7388ieug-a.virginia-postgres.render.com/new_yto8"
)


def _normalize(url: str) -> str:
    # Accept the bare postgresql:// form Render hands out and make sure we use
    # the psycopg2 driver + SSL (required for Render external connections).
    if url.startswith("postgres://"):
        url = "postgresql+psycopg2://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    if "sslmode=" not in url:
        url += ("&" if "?" in url else "?") + "sslmode=require"
    return url


DATABASE_URL = _normalize(os.environ.get("DATABASE_URL", _DEFAULT_URL))


def get_engine():
    """Return a SQLAlchemy engine for the Render PostgreSQL database."""
    return create_engine(DATABASE_URL, connect_args={"connect_timeout": 30})


def ensure_schemas(engine, *schemas):
    """Create the given schemas if they do not already exist."""
    with engine.begin() as conn:
        for schema in schemas:
            conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))


# --- Layer / path constants -------------------------------------------------
SCHEMA_STAGING = "staging"
SCHEMA_TRANSFORM = "transformation"
SCHEMA_PRESENTATION = "presentation"

DATA_DIR = Path(__file__).resolve().parent / "data" / "source"
JAPAN_DIR = DATA_DIR / "japan_store"
MYANMAR_DIR = DATA_DIR / "myanmar_store"

# --- Currency standardization ----------------------------------------------
# Japan item prices are in JPY, Myanmar item prices are in USD.  We add a
# standardized USD price while keeping the original price + currency code.
# Rate is the 2019 average (the year of the transaction data): ~109 JPY / USD.
JPY_PER_USD = 109.0
JPY_TO_USD = 1.0 / JPY_PER_USD
