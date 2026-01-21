import pytest
from unittest.mock import MagicMock
from app.services.llm.orchestrator import LLMOrchestrator

class MockOrchestrator(LLMOrchestrator):
    def __init__(self):
        # Skip original __init__ to avoid AsyncOpenAI initialization
        pass

def test_get_visualization_hints_compare_periods():
    orchestrator = MockOrchestrator()
    
    result_data = {
        "code": "REVENUE",
        "name": "Revenue",
        "period1": "2023",
        "period2": "2024",
        "period1_value": 1000.0,
        "period2_value": 1200.0,
        "absolute_change": 200.0,
        "percent_change": 20.0
    }
    
    hints = orchestrator._get_visualization_hints("compare_periods", result_data)
    
    assert len(hints) == 1
    hint = hints[0]
    assert hint.type == "bar"
    assert "Revenue" in hint.title
    assert hint.data == [
        {"name": "2023", "value": 1000.0},
        {"name": "2024", "value": 1200.0}
    ]

def test_get_visualization_hints_breakdown():
    orchestrator = MockOrchestrator()
    
    result_data = {
        "code": "REVENUE",
        "name": "Revenue",
        "contributions": [
            {"account_number": "701", "account_label": "Sales", "value": 800.0},
            {"account_number": "706", "account_label": "Services", "value": 200.0}
        ]
    }
    
    hints = orchestrator._get_visualization_hints("breakdown_aggregate", result_data)
    
    assert len(hints) == 1
    hint = hints[0]
    assert hint.type == "bar"
    assert "Revenue" in hint.title
    assert len(hint.data) == 2
    assert hint.data[0] == {"name": "Sales", "value": 800.0}
    assert hint.data[1] == {"name": "Services", "value": 200.0}

def test_get_visualization_hints_empty():
    orchestrator = MockOrchestrator()
    
    # Tool that doesn't trigger visualization
    hints = orchestrator._get_visualization_hints("get_aggregate", {"value": 1000.0})
    assert len(hints) == 0
