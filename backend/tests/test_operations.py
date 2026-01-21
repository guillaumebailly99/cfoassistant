import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
import duckdb
from app.db.schema import init_schema
from decimal import Decimal

@pytest.fixture
def test_client():
    """Create a test client with a clean temporary database and sample data."""
    # Setup test database
    test_db_path = "test_operations.duckdb"
    original_db_path = settings.DATABASE_PATH
    settings.DATABASE_PATH = test_db_path
    
    # Initialize schema
    conn = duckdb.connect(test_db_path)
    init_schema(conn)
    
    # Inject sample data
    # 1. Source File
    conn.execute("""
        INSERT INTO source_files (file_id, filename, source_type, period, status)
        VALUES ('550e8400-e29b-41d4-a716-446655440000', 'test.txt', 'FEC', '2023', 'success')
    """)
    
    # 2. Operations
    conn.execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2023-01-01', '707000', 'Ventes de marchandises', 'INV001', 'Sale 1', 0.00, 100.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('VEN', 'Ventes', '2023-01-02', '411000', 'Clients', 'INV001', 'Sale 1', 100.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('ACH', 'Achats', '2023-01-05', '607000', 'Achats de marchandises', 'PUR001', 'Purchase 1', 50.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000')
    """)
    
    conn.close()
    
    with TestClient(app) as client:
        yield client
    
    # Teardown
    if os.path.exists(test_db_path):
        try:
            os.remove(test_db_path)
        except PermissionError:
            pass
    
    # Restore settings
    settings.DATABASE_PATH = original_db_path


def test_get_operations_no_filters(test_client):
    """Test retrieving all operations without filters."""
    response = test_client.get("/api/operations")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["summary"]["total_count"] == 3
    assert Decimal(str(data["summary"]["total_debit"])) == Decimal("150.00")
    assert Decimal(str(data["summary"]["total_credit"])) == Decimal("100.00")
    assert Decimal(str(data["summary"]["balance"])) == Decimal("50.00")
    assert data["items"][0]["filename"] == "test.txt"


def test_get_operations_filter_account(test_client):
    """Test filtering operations by account number."""
    response = test_client.get("/api/operations?account_number=707000")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 1
    assert data["items"][0]["account_number"] == "707000"
    assert data["summary"]["total_count"] == 1
    assert Decimal(str(data["summary"]["total_credit"])) == Decimal("100.00")


def test_get_operations_filter_journal(test_client):
    """Test filtering operations by journal code."""
    response = test_client.get("/api/operations?journal_code=VEN")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 2
    for item in data["items"]:
        assert item["journal_code"] == "VEN"


def test_get_operations_pagination(test_client):
    """Test pagination (limit/offset)."""
    response = test_client.get("/api/operations?limit=1&offset=1")
    assert response.status_code == 200
    data = response.json()
    
    assert data["total"] == 3
    assert len(data["items"]) == 1
    assert data["offset"] == 1
    assert data["limit"] == 1

