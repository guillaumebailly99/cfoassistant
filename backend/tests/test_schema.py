"""Unit tests for database schema and PCG seed data.

Tests verify schema creation, table structure, indexes, views,
and French PCG reference data seeding.
"""

import duckdb
import pytest

from app.db.schema import (
    get_table_names,
    init_schema,
    reset_schema,
    table_exists,
)
from app.db.seed_data import PCG_ACCOUNTS, get_accounts_by_class, seed_accounts
from app.repositories.schema_repository import SchemaRepository


@pytest.fixture
def test_db() -> duckdb.DuckDBPyConnection:
    """Create an in-memory test database."""
    conn = duckdb.connect(":memory:")
    yield conn
    conn.close()


@pytest.fixture
def initialized_db(test_db: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyConnection:
    """Create an in-memory test database with schema initialized."""
    init_schema(test_db)
    return test_db


@pytest.fixture
def seeded_db(initialized_db: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyConnection:
    """Create an in-memory test database with schema and seed data."""
    seed_accounts(initialized_db)
    return initialized_db


# =============================================================================
# Schema Creation Tests
# =============================================================================


class TestSourceFilesTable:
    """Tests for source_files table creation."""

    def test_source_files_table_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify source_files table exists after initialization."""
        assert table_exists(initialized_db, "source_files")

    def test_source_files_has_correct_columns(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify source_files table has all required columns."""
        result = initialized_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'source_files' ORDER BY ordinal_position"
        ).fetchall()
        columns = [row[0] for row in result]

        expected_columns = [
            "file_id",
            "filename",
            "source_type",
            "period",
            "version",
            "imported_at",
            "status",
            "operations_count",
        ]
        assert columns == expected_columns

    def test_source_files_file_id_is_primary_key(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify file_id is the primary key."""
        # Insert a record
        initialized_db.execute(
            "INSERT INTO source_files (filename, source_type, period) VALUES ('test.txt', 'FEC', '2024-01')"
        )
        # Attempt duplicate insert should fail
        with pytest.raises(duckdb.ConstraintException):
            # Get the file_id first
            result = initialized_db.execute("SELECT file_id FROM source_files LIMIT 1").fetchone()
            file_id = result[0]
            initialized_db.execute(
                f"INSERT INTO source_files (file_id, filename, source_type, period) VALUES ('{file_id}', 'test2.txt', 'FEC', '2024-02')"
            )

    def test_source_type_check_constraint(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify source_type only accepts valid values."""
        with pytest.raises(duckdb.ConstraintException):
            initialized_db.execute(
                "INSERT INTO source_files (filename, source_type, period) VALUES ('test.txt', 'INVALID', '2024-01')"
            )


class TestAccountsTable:
    """Tests for accounts table creation."""

    def test_accounts_table_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify accounts table exists after initialization."""
        assert table_exists(initialized_db, "accounts")

    def test_accounts_has_correct_columns(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify accounts table has all required columns."""
        result = initialized_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'accounts' ORDER BY ordinal_position"
        ).fetchall()
        columns = [row[0] for row in result]

        expected_columns = ["account_number", "account_label", "account_class", "account_type"]
        assert columns == expected_columns

    def test_accounts_account_number_is_primary_key(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify account_number is the primary key."""
        initialized_db.execute(
            "INSERT INTO accounts (account_number, account_label, account_class, account_type) "
            "VALUES ('101', 'Capital', 1, 'equity')"
        )
        with pytest.raises(duckdb.ConstraintException):
            initialized_db.execute(
                "INSERT INTO accounts (account_number, account_label, account_class, account_type) "
                "VALUES ('101', 'Different Label', 1, 'equity')"
            )

    def test_account_class_check_constraint(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify account_class only accepts values 1-9."""
        with pytest.raises(duckdb.ConstraintException):
            initialized_db.execute(
                "INSERT INTO accounts (account_number, account_label, account_class, account_type) "
                "VALUES ('999', 'Invalid', 10, 'equity')"
            )


class TestOperationsTable:
    """Tests for operations table creation."""

    def test_operations_table_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify operations table exists after initialization."""
        assert table_exists(initialized_db, "operations")

    def test_operations_has_correct_columns(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify operations table has all required columns."""
        result = initialized_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'operations' ORDER BY ordinal_position"
        ).fetchall()
        columns = [row[0] for row in result]

        expected_columns = [
            "operation_id",
            "source_file_id",
            "journal_code",
            "journal_label",
            "operation_date",
            "account_number",
            "account_label",
            "document_ref",
            "operation_label",
            "debit",
            "credit",
            "currency",
        ]
        assert columns == expected_columns

    def test_operations_foreign_key_to_source_files(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify operations has foreign key reference to source_files."""
        # First create a source file
        initialized_db.execute(
            "INSERT INTO source_files (filename, source_type, period) VALUES ('test.txt', 'FEC', '2024-01')"
        )
        result = initialized_db.execute("SELECT file_id FROM source_files LIMIT 1").fetchone()
        file_id = result[0]

        # Insert operation with valid FK should succeed
        initialized_db.execute(
            f"INSERT INTO operations (source_file_id, journal_code, operation_date, account_number, debit, credit) "
            f"VALUES ('{file_id}', 'VE', '2024-01-15', '701', 0, 1000)"
        )

        # Verify the record exists
        count = initialized_db.execute("SELECT COUNT(*) FROM operations").fetchone()[0]
        assert count == 1


class TestOperationHistoryTable:
    """Tests for operation_history table creation."""

    def test_operation_history_table_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify operation_history table exists after initialization."""
        assert table_exists(initialized_db, "operation_history")

    def test_operation_history_has_correct_columns(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify operation_history table has all required columns."""
        result = initialized_db.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'operation_history' ORDER BY ordinal_position"
        ).fetchall()
        columns = [row[0] for row in result]

        expected_columns = [
            "history_id",
            "operation_id",
            "previous_debit",
            "previous_credit",
            "changed_at",
            "change_type",
            "source_file_id",
        ]
        assert columns == expected_columns


# =============================================================================
# Index Tests
# =============================================================================


class TestIndexes:
    """Tests for performance indexes."""

    def test_idx_operations_account_date_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify idx_operations_account_date index exists."""
        result = initialized_db.execute(
            "SELECT index_name FROM duckdb_indexes() WHERE index_name = 'idx_operations_account_date'"
        ).fetchall()
        assert len(result) == 1

    def test_idx_operations_source_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify idx_operations_source index exists."""
        result = initialized_db.execute(
            "SELECT index_name FROM duckdb_indexes() WHERE index_name = 'idx_operations_source'"
        ).fetchall()
        assert len(result) == 1


# =============================================================================
# View Tests
# =============================================================================


class TestViews:
    """Tests for database views."""

    def test_v_active_operations_created(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify v_active_operations view exists."""
        result = initialized_db.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'main' AND table_type = 'VIEW' AND table_name = 'v_active_operations'"
        ).fetchall()
        assert len(result) == 1

    def test_v_active_operations_filters_by_success_status(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify v_active_operations only shows operations from successful imports."""
        # Create source files with different statuses
        initialized_db.execute(
            "INSERT INTO source_files (filename, source_type, period, status) VALUES ('success.txt', 'FEC', '2024-01', 'success')"
        )
        initialized_db.execute(
            "INSERT INTO source_files (filename, source_type, period, status) VALUES ('failed.txt', 'FEC', '2024-02', 'failed')"
        )

        # Get file IDs
        success_id = initialized_db.execute(
            "SELECT file_id FROM source_files WHERE status = 'success'"
        ).fetchone()[0]
        failed_id = initialized_db.execute(
            "SELECT file_id FROM source_files WHERE status = 'failed'"
        ).fetchone()[0]

        # Insert operations for both
        initialized_db.execute(
            f"INSERT INTO operations (source_file_id, journal_code, operation_date, account_number, debit, credit) "
            f"VALUES ('{success_id}', 'VE', '2024-01-15', '701', 0, 1000)"
        )
        initialized_db.execute(
            f"INSERT INTO operations (source_file_id, journal_code, operation_date, account_number, debit, credit) "
            f"VALUES ('{failed_id}', 'VE', '2024-02-15', '701', 0, 2000)"
        )

        # Verify only success operation is in view
        result = initialized_db.execute("SELECT COUNT(*) FROM v_active_operations").fetchone()[0]
        assert result == 1

        # Verify it's the right one (credit = 1000)
        credit = initialized_db.execute("SELECT credit FROM v_active_operations").fetchone()[0]
        assert credit == 1000


# =============================================================================
# PCG Seed Data Tests
# =============================================================================


class TestPCGSeedData:
    """Tests for French PCG reference data seeding."""

    def test_seed_accounts_populates_data(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify seed_accounts inserts PCG reference data."""
        count = seed_accounts(initialized_db)
        assert count == len(PCG_ACCOUNTS)

        # Verify data in database
        db_count = initialized_db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        assert db_count == len(PCG_ACCOUNTS)

    def test_class_6_accounts_exist(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify Class 6 (expense) accounts are seeded."""
        result = seeded_db.execute(
            "SELECT COUNT(*) FROM accounts WHERE account_class = 6"
        ).fetchone()[0]
        assert result > 0

        # Verify key expense accounts
        accounts = seeded_db.execute(
            "SELECT account_number FROM accounts WHERE account_class = 6"
        ).fetchall()
        account_numbers = [row[0] for row in accounts]

        # Check critical expense accounts exist
        assert "601" in account_numbers  # Achats stockés - Matières premières
        assert "607" in account_numbers  # Achats de marchandises
        assert "64" in account_numbers   # Charges de personnel

    def test_class_7_accounts_exist(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify Class 7 (revenue) accounts are seeded."""
        result = seeded_db.execute(
            "SELECT COUNT(*) FROM accounts WHERE account_class = 7"
        ).fetchone()[0]
        assert result > 0

        # Verify key revenue accounts
        accounts = seeded_db.execute(
            "SELECT account_number FROM accounts WHERE account_class = 7"
        ).fetchall()
        account_numbers = [row[0] for row in accounts]

        # Check critical revenue accounts exist
        assert "701" in account_numbers  # Ventes de produits finis
        assert "706" in account_numbers  # Prestations de services
        assert "707" in account_numbers  # Ventes de marchandises

    def test_all_classes_represented(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify all account classes (1-7) are represented."""
        result = seeded_db.execute(
            "SELECT DISTINCT account_class FROM accounts ORDER BY account_class"
        ).fetchall()
        classes = [row[0] for row in result]

        assert classes == [1, 2, 3, 4, 5, 6, 7]

    def test_seed_idempotency(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify running seed twice doesn't duplicate data."""
        # First seed
        count1 = seed_accounts(initialized_db)

        # Second seed
        count2 = seed_accounts(initialized_db)

        # Counts should match
        assert count1 == count2

        # Database should have same count (no duplicates)
        db_count = initialized_db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        assert db_count == len(PCG_ACCOUNTS)

    def test_get_accounts_by_class(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_accounts_by_class returns correct accounts."""
        class_7_accounts = get_accounts_by_class(seeded_db, 7)

        assert len(class_7_accounts) > 0
        # All returned accounts should be class 7 (revenue)
        for account in class_7_accounts:
            assert account[2] == "revenue"


# =============================================================================
# Schema Reset Tests
# =============================================================================


class TestSchemaReset:
    """Tests for schema reset functionality."""

    def test_reset_schema_clears_data(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify reset_schema removes all data."""
        # Verify data exists before reset
        count_before = seeded_db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        assert count_before > 0

        # Reset schema
        reset_schema(seeded_db)

        # Verify tables exist but are empty
        count_after = seeded_db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        assert count_after == 0

    def test_reset_schema_recreates_tables(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify reset_schema recreates all tables."""
        reset_schema(seeded_db)

        # All tables should exist
        tables = get_table_names(seeded_db)
        assert "source_files" in tables
        assert "accounts" in tables
        assert "operations" in tables
        assert "operation_history" in tables


# =============================================================================
# Schema Repository Tests
# =============================================================================


class TestSchemaRepository:
    """Tests for SchemaRepository."""

    def test_check_schema_exists_false_when_empty(self, test_db: duckdb.DuckDBPyConnection) -> None:
        """Verify check_schema_exists returns False for empty database."""
        repo = SchemaRepository(test_db)
        assert repo.check_schema_exists() is False

    def test_check_schema_exists_true_when_initialized(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify check_schema_exists returns True after initialization."""
        repo = SchemaRepository(initialized_db)
        assert repo.check_schema_exists() is True

    def test_get_table_list(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_table_list returns all tables."""
        repo = SchemaRepository(initialized_db)
        tables = repo.get_table_list()

        assert "source_files" in tables
        assert "accounts" in tables
        assert "operations" in tables
        assert "operation_history" in tables

    def test_get_account_count_zero_when_empty(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_account_count returns 0 for empty accounts table."""
        repo = SchemaRepository(initialized_db)
        assert repo.get_account_count() == 0

    def test_get_account_count_after_seed(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_account_count returns correct count after seeding."""
        repo = SchemaRepository(seeded_db)
        assert repo.get_account_count() == len(PCG_ACCOUNTS)

    def test_table_exists(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify table_exists method works correctly."""
        repo = SchemaRepository(initialized_db)
        assert repo.table_exists("source_files") is True
        assert repo.table_exists("nonexistent_table") is False

    def test_get_table_columns(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_table_columns returns correct columns."""
        repo = SchemaRepository(initialized_db)
        columns = repo.get_table_columns("accounts")

        assert columns == ["account_number", "account_label", "account_class", "account_type"]

    def test_index_exists(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify index_exists method works correctly."""
        repo = SchemaRepository(initialized_db)
        assert repo.index_exists("idx_operations_account_date") is True
        assert repo.index_exists("nonexistent_index") is False

    def test_view_exists(self, initialized_db: duckdb.DuckDBPyConnection) -> None:
        """Verify view_exists method works correctly."""
        repo = SchemaRepository(initialized_db)
        assert repo.view_exists("v_active_operations") is True
        assert repo.view_exists("nonexistent_view") is False

    def test_get_accounts_by_class(self, seeded_db: duckdb.DuckDBPyConnection) -> None:
        """Verify get_accounts_by_class returns correct format."""
        repo = SchemaRepository(seeded_db)
        accounts = repo.get_accounts_by_class(7)

        assert len(accounts) > 0
        # Check dict format
        for account in accounts:
            assert "account_number" in account
            assert "account_label" in account
            assert "account_type" in account
            assert account["account_type"] == "revenue"

