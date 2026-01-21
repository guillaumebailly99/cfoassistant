import pytest
from unittest.mock import patch
from datetime import date
import duckdb
import os

from app.services.calculation.calculation_engine import CalculationEngine
from app.repositories.operation_repository import OperationRepository
from app.models.aggregate import AggregateDefinition, AggregateResult
from app.db.schema import init_schema

@pytest.fixture
def mock_repo():
    # Use a real in-memory DuckDB for the repo to test wildcard matching
    conn = duckdb.connect(":memory:")
    init_schema(conn)
    
    # Inject test data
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
    
    repo = OperationRepository(conn)
    return repo

@pytest.fixture
def engine(mock_repo):
    return CalculationEngine(mock_repo)

def test_resolve_calculation_order(engine):
    aggregates = [
        AggregateDefinition(code="C", name="Agg C", formula="CALC", expression="A + B"),
        AggregateDefinition(code="A", name="Agg A", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="B", name="Agg B", formula="CALC", expression="A * 0.5"),
    ]
    
    ordered = engine._resolve_calculation_order(aggregates)
    codes = [agg.code for agg in ordered]
    
    assert "A" in codes
    assert "B" in codes
    assert "C" in codes
    assert codes.index("A") < codes.index("B")
    assert codes.index("B") < codes.index("C")

@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_calculate_all_aggregates(mock_load, engine):
    # Setup mock aggregates
    mock_load.return_value = [
        AggregateDefinition(code="REVENUE", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="EXPENSES", name="Expenses", formula="SUM", accounts=["60%"], sign=-1),
        AggregateDefinition(code="MARGIN", name="Margin", formula="CALC", expression="REVENUE - EXPENSES"),
    ]
    
    # REVENUE: 100 (707000) + 200 (701000) = 300
    # EXPENSES: (0 - 50) * -1 = 50
    # MARGIN: 300 - 50 = 250
    
    results = engine.calculate_all_aggregates("January 2023")
    
    res_dict = {r.code: r.value for r in results}
    
    assert res_dict["REVENUE"] == 300.0
    assert res_dict["EXPENSES"] == 50.0
    assert res_dict["MARGIN"] == 250.0
    
    # Check metadata
    rev_res = next(r for r in results if r.code == "REVENUE")
    assert rev_res.accounts_matched == 2
    assert "test.txt" in rev_res.source_files

def test_evaluate_calc(engine):
    results = {
        "A": AggregateResult(
            code="A", name="A", value=100.0, period="test", 
            start_date=date(2023,1,1), end_date=date(2023,1,31)
        ),
        "B": AggregateResult(
            code="B", name="B", value=50.0, period="test", 
            start_date=date(2023,1,1), end_date=date(2023,1,31)
        ),
    }
    
    assert engine._evaluate_calc("A + B", results) == 150.0
    assert engine._evaluate_calc("A * 2", results) == 200.0
    assert engine._evaluate_calc("A / B", results) == 2.0


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_calculate_single_aggregate(mock_load, engine):
    mock_load.return_value = [
        AggregateDefinition(code="REVENUE", name="Revenue", formula="SUM", accounts=["70%"]),
    ]

    res = engine.calculate_aggregate("REVENUE", "January 2023")
    assert res is not None
    assert res.value == 300.0
    assert res.code == "REVENUE"


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_get_aggregate_breakdown(mock_load, engine):
    mock_load.return_value = [
        AggregateDefinition(code="REVENUE", name="Revenue", formula="SUM", accounts=["70%"]),
    ]

    breakdown = engine.get_aggregate_breakdown("REVENUE", "January 2023")
    assert breakdown is not None
    breakdown_res = breakdown
    assert breakdown_res.code == "REVENUE"
    assert breakdown_res.total_value == 300.0
    assert len(breakdown_res.contributions) == 2

    items_dict = {i.account_number: i.value for i in breakdown_res.contributions}
    assert items_dict["707000"] == 100.0
    assert items_dict["701000"] == 200.0


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_compare_aggregate(mock_load, engine, mock_repo):
    # Setup mock aggregates
    mock_load.return_value = [
        AggregateDefinition(code="REVENUE", name="Revenue", formula="SUM", accounts=["70%"]),
    ]
    
    # Add data for another period (February 2023)
    engine.repo._get_conn().execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2023-02-01', '707000', 'Ventes 1', 'INV003', 'Sale 3', 0.00, 150.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('VEN', 'Ventes', '2023-02-15', '701000', 'Ventes 2', 'INV004', 'Sale 4', 0.00, 250.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000'),
        ('VEN', 'Ventes', '2023-02-20', '702000', 'Ventes 3', 'INV005', 'Sale 5', 0.00, 50.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000')
    """)
    
    # Jan 2023: 707000=100, 701000=200, Total=300
    # Feb 2023: 707000=150, 701000=250, 702000=50, Total=450
    # Change: 150, % Change: (150/300)*100 = 50%
    
    comparison = engine.compare_aggregate("REVENUE", "January 2023", "February 2023")
    
    assert comparison is not None
    assert comparison.period1_value == 300.0
    assert comparison.period2_value == 450.0
    assert comparison.absolute_change == 150.0
    assert comparison.percent_change == 50.0
    
    # Top drivers (absolute change)
    # 707000: 150 - 100 = 50
    # 701000: 250 - 200 = 50
    # 702000: 50 - 0 = 50
    assert len(comparison.top_drivers) == 3
    for item in comparison.top_drivers:
        assert item.absolute_change == 50.0


@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_compare_aggregate_zero_division(mock_load, engine, mock_repo):
    mock_load.return_value = [
        AggregateDefinition(code="NEW_KPI", name="New KPI", formula="SUM", accounts=["999%"]),
    ]
    
    # P1 has no data (0.0)
    # P2 has some data
    engine.repo._get_conn().execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('MISC', 'Misc', '2023-02-01', '999000', 'Misc 1', 'M001', 'Misc 1', 0.00, 100.00, 'EUR', '550e8400-e29b-41d4-a716-446655440000')
    """)
    
    comparison = engine.compare_aggregate("NEW_KPI", "January 2023", "February 2023")
    
    assert comparison is not None
    assert comparison.period1_value == 0.0
    assert comparison.period2_value == 100.0
    assert comparison.percent_change is None

