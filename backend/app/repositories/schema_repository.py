"""Repository for database schema operations.

This module provides a clean interface for schema verification and management
following the repository pattern.
"""

import logging
from typing import TYPE_CHECKING

from app.db.connection import get_connection

if TYPE_CHECKING:
    import duckdb

logger = logging.getLogger(__name__)


class SchemaRepository:
    """Repository for database schema operations."""

    def __init__(self, conn: "duckdb.DuckDBPyConnection | None" = None) -> None:
        """Initialize the schema repository.

        Args:
            conn: Optional DuckDB connection. If not provided, uses get_connection().
        """
        self._conn = conn
        self._owns_connection = conn is None

    def _get_conn(self) -> "duckdb.DuckDBPyConnection":
        """Get the database connection."""
        if self._conn is None:
            self._conn = get_connection()
        return self._conn

    def check_schema_exists(self) -> bool:
        """Check if the database schema has been initialized.

        Returns:
            True if all required tables exist, False otherwise.
        """
        required_tables = {"source_files", "accounts", "operations", "operation_history"}
        existing_tables = set(self.get_table_list())
        return required_tables.issubset(existing_tables)

    def get_table_list(self) -> list[str]:
        """Get list of all tables in the database.

        Returns:
            List of table names.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'BASE TABLE'"
        ).fetchall()
        return [row[0] for row in result]

    def get_account_count(self) -> int:
        """Get the total number of accounts in the database.

        Returns:
            Number of accounts, or 0 if table doesn't exist.
        """
        conn = self._get_conn()
        try:
            result = conn.execute("SELECT COUNT(*) FROM accounts").fetchone()
            return result[0] if result else 0
        except Exception:
            logger.debug("accounts table does not exist or is empty")
            return 0

    def get_accounts_by_class(self, account_class: int) -> list[dict[str, str | int]]:
        """Get all accounts for a specific class.

        Args:
            account_class: The account class (1-7).

        Returns:
            List of account dictionaries with keys: account_number, account_label, account_type.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT account_number, account_label, account_type FROM accounts "
            "WHERE account_class = ? ORDER BY account_number",
            [account_class],
        ).fetchall()
        return [
            {"account_number": row[0], "account_label": row[1], "account_type": row[2]}
            for row in result
        ]

    def table_exists(self, table_name: str) -> bool:
        """Check if a specific table exists.

        Args:
            table_name: Name of the table to check.

        Returns:
            True if table exists, False otherwise.
        """
        return table_name in self.get_table_list()

    def get_table_columns(self, table_name: str) -> list[str]:
        """Get column names for a specific table.

        Args:
            table_name: Name of the table.

        Returns:
            List of column names.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = ? AND table_schema = 'main' ORDER BY ordinal_position",
            [table_name],
        ).fetchall()
        return [row[0] for row in result]

    def index_exists(self, index_name: str) -> bool:
        """Check if a specific index exists.

        Args:
            index_name: Name of the index.

        Returns:
            True if index exists, False otherwise.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT index_name FROM duckdb_indexes() WHERE index_name = ?",
            [index_name],
        ).fetchall()
        return len(result) > 0

    def view_exists(self, view_name: str) -> bool:
        """Check if a specific view exists.

        Args:
            view_name: Name of the view.

        Returns:
            True if view exists, False otherwise.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'VIEW' AND table_name = ?",
            [view_name],
        ).fetchall()
        return len(result) > 0

    def close(self) -> None:
        """Close the connection if owned by this repository."""
        if self._owns_connection and self._conn is not None:
            self._conn.close()
            self._conn = None

