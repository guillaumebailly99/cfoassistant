"""Database schema definitions for CFO Assistant.

This module contains SQL DDL statements for creating and managing
the DuckDB schema including tables, indexes, and views.
"""

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import duckdb

logger = logging.getLogger(__name__)

# =============================================================================
# SQL DDL Statements
# =============================================================================

CREATE_SOURCE_FILES_TABLE = """
CREATE TABLE IF NOT EXISTS source_files (
    file_id         UUID PRIMARY KEY DEFAULT uuid(),
    filename        VARCHAR NOT NULL,
    source_type     VARCHAR NOT NULL CHECK (source_type IN ('FEC', 'SAP', 'EXCEL')),
    period          VARCHAR NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1,
    imported_at     TIMESTAMP NOT NULL DEFAULT current_timestamp,
    status          VARCHAR NOT NULL DEFAULT 'pending',
    operations_count INTEGER DEFAULT 0
);
"""

CREATE_ACCOUNTS_TABLE = """
CREATE TABLE IF NOT EXISTS accounts (
    account_number  VARCHAR PRIMARY KEY,
    account_label   VARCHAR NOT NULL,
    account_class   INTEGER NOT NULL CHECK (account_class BETWEEN 1 AND 9),
    account_type    VARCHAR NOT NULL
);
"""

CREATE_OPERATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS operations (
    operation_id        UUID PRIMARY KEY DEFAULT uuid(),
    source_file_id      UUID NOT NULL REFERENCES source_files(file_id),
    journal_code        VARCHAR NOT NULL,
    journal_label       VARCHAR,
    operation_date      DATE NOT NULL,
    account_number      VARCHAR NOT NULL,
    account_label       VARCHAR,
    document_ref        VARCHAR,
    operation_label     VARCHAR,
    debit               DECIMAL(15,2) NOT NULL DEFAULT 0,
    credit              DECIMAL(15,2) NOT NULL DEFAULT 0,
    currency            VARCHAR(3) DEFAULT 'EUR'
);
"""

CREATE_OPERATION_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS operation_history (
    history_id          UUID PRIMARY KEY DEFAULT uuid(),
    operation_id        UUID NOT NULL,
    previous_debit      DECIMAL(15,2),
    previous_credit     DECIMAL(15,2),
    changed_at          TIMESTAMP NOT NULL DEFAULT current_timestamp,
    change_type         VARCHAR NOT NULL,
    source_file_id      UUID REFERENCES source_files(file_id)
);
"""

CREATE_INDEXES = [
    "CREATE INDEX IF NOT EXISTS idx_operations_account_date ON operations(account_number, operation_date);",
    "CREATE INDEX IF NOT EXISTS idx_operations_source ON operations(source_file_id);",
]

CREATE_ACTIVE_OPERATIONS_VIEW = """
CREATE OR REPLACE VIEW v_active_operations AS
SELECT o.* FROM operations o
JOIN source_files sf ON o.source_file_id = sf.file_id
WHERE sf.status = 'success';
"""

# Drop statements for reset functionality
DROP_STATEMENTS = [
    "DROP VIEW IF EXISTS v_active_operations;",
    "DROP TABLE IF EXISTS operation_history;",
    "DROP TABLE IF EXISTS operations;",
    "DROP TABLE IF EXISTS accounts;",
    "DROP TABLE IF EXISTS source_files;",
]

# =============================================================================
# Schema Management Functions
# =============================================================================


def init_schema(conn: "duckdb.DuckDBPyConnection") -> None:
    """Initialize the database schema with all required tables, indexes, and views.

    This function is idempotent - running it multiple times will not cause errors
    or duplicate data structures.

    Args:
        conn: An active DuckDB connection.
    """
    logger.info("Initializing database schema...")

    # Create tables in dependency order
    logger.debug("Creating source_files table")
    conn.execute(CREATE_SOURCE_FILES_TABLE)

    logger.debug("Creating accounts table")
    conn.execute(CREATE_ACCOUNTS_TABLE)

    logger.debug("Creating operations table")
    conn.execute(CREATE_OPERATIONS_TABLE)

    logger.debug("Creating operation_history table")
    conn.execute(CREATE_OPERATION_HISTORY_TABLE)

    # Create indexes
    logger.debug("Creating indexes")
    for index_sql in CREATE_INDEXES:
        conn.execute(index_sql)

    # Create views
    logger.debug("Creating v_active_operations view")
    conn.execute(CREATE_ACTIVE_OPERATIONS_VIEW)

    logger.info("Database schema initialization complete")


def reset_schema(conn: "duckdb.DuckDBPyConnection") -> None:
    """Drop and recreate all database schema objects.

    WARNING: This will delete all data in the database.

    Args:
        conn: An active DuckDB connection.
    """
    logger.warning("Resetting database schema - all data will be deleted!")

    # Drop in reverse dependency order
    for drop_sql in DROP_STATEMENTS:
        logger.debug(f"Executing: {drop_sql}")
        conn.execute(drop_sql)

    # Recreate schema
    init_schema(conn)

    logger.info("Database schema reset complete")


def get_table_names(conn: "duckdb.DuckDBPyConnection") -> list[str]:
    """Get list of all tables in the database.

    Args:
        conn: An active DuckDB connection.

    Returns:
        List of table names.
    """
    result = conn.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' AND table_type = 'BASE TABLE'"
    ).fetchall()
    return [row[0] for row in result]


def table_exists(conn: "duckdb.DuckDBPyConnection", table_name: str) -> bool:
    """Check if a specific table exists in the database.

    Args:
        conn: An active DuckDB connection.
        table_name: Name of the table to check.

    Returns:
        True if table exists, False otherwise.
    """
    tables = get_table_names(conn)
    return table_name in tables

