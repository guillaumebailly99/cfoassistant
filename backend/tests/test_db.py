"""Tests for database connection."""

import os
import tempfile

import pytest


def test_duckdb_connection_creates_file():
    """Test that DuckDB connection creates database file if not exists."""
    import duckdb
    
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.duckdb")
        
        # File should not exist yet
        assert not os.path.exists(db_path)
        
        # Create connection
        conn = duckdb.connect(db_path)
        conn.execute("SELECT 1")
        conn.close()
        
        # File should now exist
        assert os.path.exists(db_path)


def test_duckdb_connection_executes_query():
    """Test that DuckDB can execute a simple query."""
    import duckdb
    
    conn = duckdb.connect(":memory:")
    result = conn.execute("SELECT 1 + 1 AS result").fetchone()
    conn.close()
    
    assert result == (2,)

