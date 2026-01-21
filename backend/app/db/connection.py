"""DuckDB connection management."""

import os
from pathlib import Path

import duckdb

from app.config import settings


def get_connection() -> duckdb.DuckDBPyConnection:
    """Get a DuckDB connection, creating the database file if needed."""
    db_path = Path(settings.DATABASE_PATH)
    
    # Ensure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    return duckdb.connect(str(db_path))


def verify_connection() -> bool:
    """Verify that DuckDB connection works."""
    try:
        conn = get_connection()
        result = conn.execute("SELECT 1").fetchone()
        conn.close()
        return result == (1,)
    except Exception:
        return False

