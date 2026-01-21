import logging
from typing import TYPE_CHECKING, List, Tuple, Optional
from uuid import UUID
from decimal import Decimal
from datetime import date

from app.db.connection import get_connection
from app.models.operation import OperationCreate, OperationResponse, OperationsSummary

if TYPE_CHECKING:
    import duckdb

logger = logging.getLogger(__name__)


class OperationRepository:
    """Repository for operations table operations."""

    def __init__(self, conn: "duckdb.DuckDBPyConnection | None" = None) -> None:
        """Initialize the operation repository.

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

    def bulk_insert_operations(self, file_id: UUID, operations: List[OperationCreate]) -> None:
        """Insert multiple operations in a single batch for performance.

        Args:
            file_id: The UUID of the source file.
            operations: List of OperationCreate objects.
        """
        conn = self._get_conn()

        # Prepare data for bulk insert
        data = []
        for op in operations:
            data.append((
                op.journal_code,
                op.journal_label,
                op.operation_date,
                op.account_number,
                op.account_label,
                op.document_ref,
                op.operation_label,
                float(op.debit),
                float(op.credit),
                op.currency,
                file_id
            ))

        if not data:
            return

        # Using executemany for batch insert
        conn.executemany(
            "INSERT INTO operations ("
            "journal_code, journal_label, operation_date, account_number, "
            "account_label, document_ref, operation_label, debit, credit, "
            "currency, source_file_id"
            ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            data
        )

    def get_operations(
        self,
        period: Optional[str] = None,
        account_number: Optional[str] = None,
        journal_code: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Tuple[List[OperationResponse], int]:
        """Retrieve paginated operations with filters.

        Args:
            period: Filter by source file period.
            account_number: Filter by account number.
            journal_code: Filter by journal code.
            limit: Number of records to return.
            offset: Number of records to skip.

        Returns:
            Tuple of (list of operations, total count).
        """
        conn = self._get_conn()

        query = """
            SELECT 
                o.operation_id,
                o.source_file_id,
                o.journal_code,
                o.journal_label,
                o.operation_date,
                o.account_number,
                o.account_label,
                o.document_ref,
                o.operation_label,
                o.debit,
                o.credit,
                o.currency,
                sf.filename,
                sf.imported_at,
                sf.version
            FROM operations o
            JOIN source_files sf ON o.source_file_id = sf.file_id
            WHERE 1=1
        """
        params = []

        if period:
            query += " AND sf.period = ?"
            params.append(period)
        if account_number:
            query += " AND o.account_number = ?"
            params.append(account_number)
        if journal_code:
            query += " AND o.journal_code = ?"
            params.append(journal_code)

        # Get total count
        count_query = f"SELECT COUNT(*) FROM ({query}) AS t"
        total_count = conn.execute(count_query, params).fetchone()[0]

        # Get paginated results
        query += " ORDER BY o.operation_date DESC, o.operation_id LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        results = conn.execute(query, params).fetchall()
        
        # Convert results to OperationResponse objects
        # Map columns manually because DuckDB fetchall() returns tuples
        # Column order: operation_id, source_file_id, journal_code, journal_label, 
        # operation_date, account_number, account_label, document_ref, 
        # operation_label, debit, credit, currency, filename
        operations = []
        for row in results:
            operations.append(OperationResponse(
                operation_id=row[0],
                source_file_id=row[1],
                journal_code=row[2],
                journal_label=row[3],
                operation_date=row[4],
                account_number=row[5],
                account_label=row[6],
                document_ref=row[7],
                operation_label=row[8],
                debit=Decimal(str(row[9])),
                credit=Decimal(str(row[10])),
                currency=row[11],
                filename=row[12],
                imported_at=row[13],
                version=row[14]
            ))

        return operations, total_count

    def get_summary(
        self,
        period: Optional[str] = None,
        account_number: Optional[str] = None,
        journal_code: Optional[str] = None
    ) -> OperationsSummary:
        """Get summary statistics for filtered operations.

        Args:
            period: Filter by source file period.
            account_number: Filter by account number.
            journal_code: Filter by journal code.

        Returns:
            OperationsSummary object.
        """
        conn = self._get_conn()

        query = """
            SELECT 
                COUNT(*) as total_count,
                SUM(o.debit) as total_debit,
                SUM(o.credit) as total_credit
            FROM operations o
            JOIN source_files sf ON o.source_file_id = sf.file_id
            WHERE 1=1
        """
        params = []

        if period:
            query += " AND sf.period = ?"
            params.append(period)
        if account_number:
            query += " AND o.account_number = ?"
            params.append(account_number)
        if journal_code:
            query += " AND o.journal_code = ?"
            params.append(journal_code)

        row = conn.execute(query, params).fetchone()
        
        total_count = row[0] or 0
        total_debit = Decimal(str(row[1] or 0))
        total_credit = Decimal(str(row[2] or 0))
        balance = total_debit - total_credit

        return OperationsSummary(
            total_count=total_count,
            total_debit=total_debit,
            total_credit=total_credit,
            balance=balance
        )

    def get_latest_operation_year(self) -> Optional[int]:
        """Get the year of the most recent operation.

        Returns:
            The year as an integer, or None if no operations exist.
        """
        conn = self._get_conn()
        query = "SELECT MAX(YEAR(operation_date)) FROM operations"
        result = conn.execute(query).fetchone()
        return result[0] if result and result[0] is not None else None

    def get_all_periods(self) -> List[str]:
        """Get all unique periods available in the database.

        Returns:
            List of period strings (e.g., ['2024-01', '2024-02']).
        """
        conn = self._get_conn()
        query = "SELECT DISTINCT period FROM source_files WHERE status = 'success' ORDER BY period"
        results = conn.execute(query).fetchall()
        return [row[0] for row in results]

    def get_aggregate_sum(
        self,
        account_patterns: List[str],
        start_date: date,
        end_date: date
    ) -> Tuple[float, int, List[str]]:
        """Calculate the sum (credit - debit) for accounts matching patterns in a date range.

        Args:
            account_patterns: List of account patterns (e.g., ['701%', '702%']).
            start_date: Start of the period.
            end_date: End of the period.

        Returns:
            Tuple of (sum_value, matching_operations_count, unique_filenames).
        """
        conn = self._get_conn()

        if not account_patterns:
            return 0.0, 0, []

        account_clauses = " OR ".join(["o.account_number LIKE ?" for _ in account_patterns])

        query = f"""
            SELECT 
                COALESCE(SUM(o.credit - o.debit), 0.0) as aggregate_value,
                COUNT(*) as match_count,
                LIST(DISTINCT sf.filename) as filenames
            FROM operations o
            JOIN source_files sf ON o.source_file_id = sf.file_id
            WHERE ({account_clauses})
            AND o.operation_date >= ?
            AND o.operation_date <= ?
        """

        params = list(account_patterns) + [start_date, end_date]

        result = conn.execute(query, params).fetchone()

        if not result:
            return 0.0, 0, []

        # DuckDB LIST function returns a list, but we need to ensure it's handled correctly
        # In some versions of DuckDB python client, it returns a numpy array or list
        filenames = result[2] if result[2] is not None else []
        if not isinstance(filenames, list):
            filenames = list(filenames)

        return float(result[0]), int(result[1]), filenames

    def get_aggregate_breakdown(
        self,
        account_patterns: List[str],
        start_date: date,
        end_date: date
    ) -> List[Tuple[str, Optional[str], float, int]]:
        """Get breakdown by account for accounts matching patterns in a date range.

        Args:
            account_patterns: List of account patterns (e.g., ['701%', '702%']).
            start_date: Start of the period.
            end_date: End of the period.

        Returns:
            List of (account_number, account_label, value, match_count) tuples.
        """
        conn = self._get_conn()

        if not account_patterns:
            return []

        account_clauses = " OR ".join(["o.account_number LIKE ?" for _ in account_patterns])

        # Using ANY_VALUE(account_label) to get an arbitrary label for the account
        query = f"""
            SELECT 
                o.account_number,
                ANY_VALUE(o.account_label) as account_label,
                COALESCE(SUM(o.credit - o.debit), 0.0) as aggregate_value,
                COUNT(*) as match_count
            FROM operations o
            WHERE ({account_clauses})
            AND o.operation_date >= ?
            AND o.operation_date <= ?
            GROUP BY o.account_number
            ORDER BY o.account_number
        """

        params = list(account_patterns) + [start_date, end_date]

        results = conn.execute(query, params).fetchall()

        return results

    def close(self) -> None:
        """Close the connection if owned by this repository."""
        if self._owns_connection and self._conn is not None:
            self._conn.close()
            self._conn = None

