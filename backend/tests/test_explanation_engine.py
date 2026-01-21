import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from datetime import date
import duckdb
import json

from app.services.calculation.calculation_engine import CalculationEngine
from app.repositories.operation_repository import OperationRepository
from app.models.aggregate import AggregateDefinition, AggregateResult
from app.db.schema import init_schema
from app.services.llm.orchestrator import LLMOrchestrator
from app.services.llm.prompts import SystemPromptBuilder
from app.services.llm.tools import ToolExecutor

@pytest.fixture
def mock_repo():
    # Use a real in-memory DuckDB for the repo
    conn = duckdb.connect(":memory:")
    init_schema(conn)
    
    # Inject test data for two periods
    conn.execute("""
        INSERT INTO source_files (file_id, filename, source_type, period, status)
        VALUES 
        ('550e8400-e29b-41d4-a716-446655440001', 'jan.txt', 'FEC', 'Jan 2024', 'success'),
        ('550e8400-e29b-41d4-a716-446655440002', 'feb.txt', 'FEC', 'Feb 2024', 'success')
    """)
    
    # Jan 2024 data
    conn.execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2024-01-01', '701000', 'Ventes de prod', 'INV001', 'Sale', 0.00, 1000.00, 'EUR', '550e8400-e29b-41d4-a716-446655440001'),
        ('ACH', 'Achats', '2024-01-05', '601000', 'Achats matieres', 'PUR001', 'Purchase', 400.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440001'),
        ('PER', 'Paie', '2024-01-31', '641000', 'Salaires', 'PAY001', 'Payroll', 300.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440001')
    """)
    
    # Feb 2024 data (Revenue up, Achats up, Payroll stable)
    conn.execute("""
        INSERT INTO operations (
            journal_code, journal_label, operation_date, account_number, 
            account_label, document_ref, operation_label, debit, credit, 
            currency, source_file_id
        ) VALUES 
        ('VEN', 'Ventes', '2024-02-01', '701000', 'Ventes de prod', 'INV002', 'Sale', 0.00, 1500.00, 'EUR', '550e8400-e29b-41d4-a716-446655440002'),
        ('ACH', 'Achats', '2024-02-05', '601000', 'Achats matieres', 'PUR002', 'Purchase', 800.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440002'),
        ('PER', 'Paie', '2024-02-28', '641000', 'Salaires', 'PAY002', 'Payroll', 300.00, 0.00, 'EUR', '550e8400-e29b-41d4-a716-446655440002')
    """)
    
    repo = OperationRepository(conn)
    return repo

@pytest.fixture
def engine(mock_repo):
    return CalculationEngine(mock_repo)

@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_calc_aggregate_breakdown(mock_load, engine):
    # Setup mock aggregates. Note: we use sign=1 for ACHATS to get a negative value
    # so that MB = CA + ACHATS = 1000 + (-400) = 600
    mock_load.return_value = [
        AggregateDefinition(code="CA", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="ACHATS", name="Purchases", formula="SUM", accounts=["60%"], sign=1),
        AggregateDefinition(code="MB", name="Margin", formula="CALC", expression="CA + ACHATS"),
    ]
    
    # Jan 2024: CA=1000, ACHATS=-400, MB=600
    breakdown = engine.get_aggregate_breakdown("MB", "Jan 2024")
    
    assert breakdown is not None
    assert breakdown.total_value == 600.0
    assert len(breakdown.contributions) == 2
    
    contribs = {c.account_number: c.value for c in breakdown.contributions}
    assert contribs["701000"] == 1000.0
    assert contribs["601000"] == -400.0

@patch("app.services.calculation.calculation_engine.load_aggregates")
def test_calc_aggregate_comparison(mock_load, engine):
    mock_load.return_value = [
        AggregateDefinition(code="CA", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="ACHATS", name="Purchases", formula="SUM", accounts=["60%"], sign=1),
        AggregateDefinition(code="MB", name="Margin", formula="CALC", expression="CA + ACHATS"),
    ]
    
    # Jan 2024: MB = 1000 - 400 = 600
    # Feb 2024: MB = 1500 - 800 = 700
    # Change: +100
    # Drivers: 701000 (+500), 601000 (-400)
    
    comparison = engine.compare_aggregate("MB", "Jan 2024", "Feb 2024")
    
    assert comparison is not None
    assert comparison.period1_value == 600.0
    assert comparison.period2_value == 700.0
    assert comparison.absolute_change == 100.0
    
    assert len(comparison.top_drivers) == 2
    drivers = {d.account_number: d.absolute_change for d in comparison.top_drivers}
    assert drivers["701000"] == 500.0  # Revenue increased from 1000 to 1500
    assert drivers["601000"] == -400.0 # Purchases increased from 400 to 800 (more negative)

@pytest.mark.asyncio
@patch("app.services.llm.orchestrator.AsyncOpenAI")
@patch("app.services.calculation.calculation_engine.load_aggregates")
async def test_llm_explanation_flow(mock_load, mock_openai_class, engine, mock_repo):
    """Test the full flow from question to explanation."""
    mock_load.return_value = [
        AggregateDefinition(code="CA", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="ACHATS", name="Purchases", formula="SUM", accounts=["60%"], sign=1),
        AggregateDefinition(code="MB", name="Margin", formula="CALC", expression="CA + ACHATS"),
    ]
    
    # 1. Mock OpenAI
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    
    # First call: LLM decides to call compare_periods
    mock_resp1 = MagicMock()
    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_123"
    mock_tool_call.function.name = "compare_periods"
    mock_tool_call.function.arguments = json.dumps({"code": "MB", "period1": "Jan 2024", "period2": "Feb 2024"})
    
    mock_resp1.choices = [
        MagicMock(message=MagicMock(
            content=None,
            tool_calls=[mock_tool_call]
        ))
    ]
    mock_resp1.usage = MagicMock(prompt_tokens=10, completion_tokens=10, total_tokens=20)
    mock_resp1.model = "gpt-4o"
    
    # Second call: LLM provides final explanation
    mock_resp2 = MagicMock()
    mock_resp2.choices = [
        MagicMock(message=MagicMock(
            content="The Margin increased by 100 EUR (16.7%). This was driven by a 500 EUR increase in Revenue (701000), partially offset by a 400 EUR increase in Purchases (601000).",
            tool_calls=None
        ))
    ]
    mock_resp2.usage = MagicMock(prompt_tokens=10, completion_tokens=10, total_tokens=20)
    mock_resp2.model = "gpt-4o"
    
    mock_client.chat.completions.create = AsyncMock(side_effect=[mock_resp1, mock_resp2])
    
    # 2. Setup Orchestrator
    prompt_builder = SystemPromptBuilder(mock_repo)
    tool_executor = ToolExecutor(engine, mock_repo)
    orchestrator = LLMOrchestrator(prompt_builder, tool_executor)
    
    # 3. Run chat
    response = await orchestrator.chat_completion(
        message="Why did Margin change between Jan 2024 and Feb 2024?",
        conversation_id="test-conv"
    )
    
    # 4. Assertions
    assert "Margin increased by 100 EUR" in response.response_text
    assert "Revenue (701000)" in response.response_text
    assert "Purchases (601000)" in response.response_text
    
    # Verify compare_periods was actually called and result passed back
    assert mock_client.chat.completions.create.call_count == 2
    
    # Check the tool result passed to the second call
    second_call_messages = mock_client.chat.completions.create.call_args_list[1][1]["messages"]
    tool_msg = next(m for m in second_call_messages if m.get("role") == "tool")
    tool_result = json.loads(tool_msg["content"])
    
    assert tool_result["absolute_change"] == 100.0
    assert len(tool_result["top_drivers"]) == 2

