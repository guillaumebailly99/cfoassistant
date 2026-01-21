import json
import pytest
from pathlib import Path
from pydantic import ValidationError
from app.models.aggregate import AggregateDefinition, AggregateConfig
from app.services.calculation.aggregate_loader import load_aggregates, AggregateNotFoundError, AggregateValidationError
from app.services.calculation.dependency_validator import validate_circular_dependencies, CircularDependencyError

def test_aggregate_definition_validation():
    """Test AggregateDefinition model validation."""
    # Valid SUM
    agg_sum = AggregateDefinition(code="CA", name="Revenue", formula="SUM", accounts=["70%"])
    assert agg_sum.code == "CA"
    
    # Valid CALC
    agg_calc = AggregateDefinition(code="MB", name="Margin", formula="CALC", expression="CA + ACHATS")
    assert agg_calc.code == "MB"
    
    # Invalid SUM (missing accounts)
    with pytest.raises(ValidationError, match="Formula 'SUM' requires 'accounts'"):
        AggregateDefinition(code="CA", name="Revenue", formula="SUM")
        
    # Invalid CALC (missing expression)
    with pytest.raises(ValidationError, match="Formula 'CALC' requires 'expression'"):
        AggregateDefinition(code="MB", name="Margin", formula="CALC")

    # Invalid SUM (has expression)
    with pytest.raises(ValidationError, match="Formula 'SUM' should not have an 'expression'"):
        AggregateDefinition(code="CA", name="Revenue", formula="SUM", accounts=["70%"], expression="X")

def test_circular_dependency_detection():
    """Test circular dependency detection utility."""
    # A -> B -> A
    aggs = [
        AggregateDefinition(code="A", name="A", formula="CALC", expression="B"),
        AggregateDefinition(code="B", name="B", formula="CALC", expression="A")
    ]
    with pytest.raises(CircularDependencyError):
        validate_circular_dependencies(aggs)
        
    # Self reference: A -> A
    aggs = [
        AggregateDefinition(code="A", name="A", formula="CALC", expression="A")
    ]
    with pytest.raises(CircularDependencyError):
        validate_circular_dependencies(aggs)
        
    # No cycle: A -> B, C -> B
    aggs = [
        AggregateDefinition(code="A", name="A", formula="CALC", expression="B"),
        AggregateDefinition(code="B", name="B", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="C", name="C", formula="CALC", expression="B")
    ]
    validate_circular_dependencies(aggs) # Should not raise

    # Complex no cycle: A -> B, B -> C, D -> B, D -> C
    aggs = [
        AggregateDefinition(code="A", name="A", formula="CALC", expression="B"),
        AggregateDefinition(code="B", name="B", formula="CALC", expression="C"),
        AggregateDefinition(code="C", name="C", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="D", name="D", formula="CALC", expression="B + C")
    ]
    validate_circular_dependencies(aggs) # Should not raise

def test_load_default_aggregates():
    """Test loading the default aggregate configuration."""
    aggregates = load_aggregates("default")
    assert len(aggregates) > 0
    codes = {agg.code for agg in aggregates}
    assert "CA" in codes
    assert "MB" in codes
    assert "EBITDA" in codes

def test_load_aggregates_not_found():
    """Test loading a non-existent aggregate configuration."""
    with pytest.raises(AggregateNotFoundError):
        load_aggregates("non_existent")

