import logging
from typing import TYPE_CHECKING, Optional
from uuid import UUID

from app.db.connection import get_connection

if TYPE_CHECKING:
    import duckdb

logger = logging.getLogger(__name__)


class FileRepository:
    """Repository for source_files table operations."""

    def __init__(self, conn: "duckdb.DuckDBPyConnection | None" = None) -> None:
        """Initialize the file repository.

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

    def create_file_record(
        self, filename: str, source_type: str, period: str, version: int = 1
    ) -> UUID:
        """Create a new source_file record.

        Args:
            filename: Name of the imported file.
            source_type: Type of source (FEC, SAP, EXCEL).
            period: Financial period (e.g., '2024-01').
            version: Version number.

        Returns:
            The created file_id (UUID).
        """
        conn = self._get_conn()
        result = conn.execute(
            "INSERT INTO source_files (filename, source_type, period, version) "
            "VALUES (?, ?, ?, ?) RETURNING file_id",
            [filename, source_type, period, version],
        ).fetchone()

        if not result:
            raise RuntimeError("Failed to create source_file record")

        return result[0]

    def update_file_status(self, file_id: UUID, status: str, operations_count: int) -> None:
        """Update the status and operations count of a source file.

        Args:
            file_id: The UUID of the file.
            status: New status (e.g., 'success', 'failed').
            operations_count: Number of operations imported.
        """
        conn = self._get_conn()
        conn.execute(
            "UPDATE source_files SET status = ?, operations_count = ? WHERE file_id = ?",
            [status, operations_count, file_id],
        )

    def get_file_by_name_and_period(self, filename: str, period: str) -> Optional[dict]:
        """Check if a file with the same name and period already exists.

        Args:
            filename: Name of the file.
            period: Financial period.

        Returns:
            Dictionary with file details if found, None otherwise.
        """
        conn = self._get_conn()
        result = conn.execute(
            "SELECT file_id, filename, period, status FROM source_files "
            "WHERE filename = ? AND period = ?",
            [filename, period],
        ).fetchone()

        if result:
            return {
                "file_id": result[0],
                "filename": result[1],
                "period": result[2],
                "status": result[3],
            }
        return None

    def get_files_by_names(self, filenames: list[str]) -> list[dict]:
        """Get file metadata for a list of filenames.

        Args:
            filenames: List of filenames to look up.

        Returns:
            List of dictionaries with file metadata.
        """
        if not filenames:
            return []

        conn = self._get_conn()
        # DuckDB handles IN (?) with a list of values
        placeholders = ", ".join(["?"] * len(filenames))
        query = f"SELECT file_id, filename, source_type, period, version, imported_at, status, operations_count " \
                f"FROM source_files WHERE filename IN ({placeholders})"
        
        result = conn.execute(query, filenames).fetchall()

        return [
            {
                "file_id": row[0],
                "filename": row[1],
                "source_type": row[2],
                "period": row[3],
                "version": row[4],
                "imported_at": row[5],
                "status": row[6],
                "operations_count": row[7],
            }
            for row in result
        ]

    def delete_file(self, file_id: UUID) -> None:
        """Delete a source file and its associated operations (via cascade if set).
        Note: DuckDB doesn't always support cascade deletes depending on setup,
        so we might need to delete operations manually if not handled by schema.

        Args:
            file_id: The UUID of the file to delete.
        """
        conn = self._get_conn()
        # Delete operations first as DuckDB might not have enabled foreign key cascades by default
        conn.execute("DELETE FROM operations WHERE source_file_id = ?", [file_id])
        conn.execute("DELETE FROM source_files WHERE file_id = ?", [file_id])

    def close(self) -> None:
        """Close the connection if owned by this repository."""
        if self._owns_connection and self._conn is not None:
            self._conn.close()
            self._conn = None

