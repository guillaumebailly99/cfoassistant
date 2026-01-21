import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.config import settings
import duckdb
from app.db.schema import init_schema
from unittest.mock import patch
from app.models.aggregate import AggregateDefinition

@pytest.fixture
def test_client():
    """Create a test client with a clean temporary database and sample data."""
    # Setup test database
    test_db_path = "test_aggregates.duckdb"
    original_db_path = settings.DATABASE_PATH
    settings.DATABASE_PATH = test_db_path
    
    # Initialize schema
    conn = duckdb.connect(test_db_path)
    init_schema(conn)
    
    # Inject sample data
    conn.execute("""
        INSERT INTO source_files (file_id, filename, source_type, period, status)
        VALUES ('550e8400-e29b-41d4-a716-446655440000', 'test.txt', 'FEC', '2023', 'success')
    """)
    
    conn.execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2023-01-01', '707000', 'Ventes 1', 'INV001', 'Sale 1', 0.00, 100.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('VEN', 'Ventes', '2023-01-15', '701000', 'Ventes 2', 'INV002', 'Sale 2', 0.00, 200.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('ACH', 'Achats', '2023-01-05', '607000', 'Achats 1', 'PUR001', 'Purchase 1', 50.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000')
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


@patch("app.api.routes.aggregates.load_aggregates")
def test_list_aggregates(mock_load, test_client):
    """Test listing all aggregates."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"])
    ]
    response = test_client.get("/api/aggregates")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["code"] == "REV"


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_calculate_all(mock_load, test_client):
    """Test calculating all aggregates for a period."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="EXP", name="Expenses", formula="SUM", accounts=["60%"], sign=-1)
    ]
    response = test_client.get("/api/aggregates/all?period=January 2023")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    res_dict = {r["code"]: r["value"] for r in data}
    assert res_dict["REV"] == 300.0
    assert res_dict["EXP"] == 50.0


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_get_aggregate(mock_load, test_client):
    """Test calculating a single aggregate."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"])
    ]
    response = test_client.get("/api/aggregates/REV?period=January 2023")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == "REV"
    assert data["value"] == 300.0


def test_get_aggregate_not_found(test_client):
    """Test 404 error for non-existent aggregate."""
    response = test_client.get("/api/aggregates/NONEXISTENT?period=January 2023")
    assert response.status_code == 404
    assert response.json()["detail"]["error"]["code"] == "AGGREGATE_NOT_FOUND"


def test_get_aggregate_invalid_period(test_client):
    """Test 400 error for invalid period string."""
    response = test_client.get("/api/aggregates/REV?period=INVALID_PERIOD_STRING")
    assert response.status_code == 400
    assert response.json()["detail"]["error"]["code"] == "INVALID_PERIOD"


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_get_breakdown(mock_load, test_client):
    """Test getting breakdown for an aggregate."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"])
    ]
    response = test_client.get("/api/aggregates/REV/breakdown?period=January 2023")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == "REV"
    assert data["value"] == 300.0
    assert len(data["items"]) == 2


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_compare_aggregate_api(mock_load, test_client):
    """Test the comparison endpoint."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"])
    ]
    
    # Inject more data for another period (Feb) in the test database
    conn = duckdb.connect(settings.DATABASE_PATH)
    conn.execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2023-02-01', '707000', 'Ventes 1', 'INV003', 'Sale 3', 0.00, 150.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000')
    """)
    conn.close()
    
    response = test_client.get("/api/aggregates/REV/compare?period1=January 2023&period2=February 2023")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == "REV"
    assert data["period1_value"] == 300.0
    assert data["period2_value"] == 150.0
    assert data["absolute_change"] == -150.0
    assert data["percent_change"] == -50.0
    assert len(data["top_drivers"]) > 0

