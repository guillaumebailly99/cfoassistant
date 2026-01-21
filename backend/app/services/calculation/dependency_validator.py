import re
import logging
from typing import List, Dict, Set
from app.models.aggregate import AggregateDefinition

logger = logging.getLogger(__name__)


class CircularDependencyError(Exception):
    """Raised when a circular dependency is detected in aggregate calculations."""
    pass


def validate_circular_dependencies(aggregates: List[AggregateDefinition]):
    """
    Validate that there are no circular dependencies in CALC expressions.
    
    Args:
        aggregates: List of aggregate definitions to validate.
        
    Raises:
        CircularDependencyError: If a cycle is detected.
    """
    # Create a mapping of code -> dependencies
    adj: Dict[str, Set[str]] = {}
    aggregate_codes = {agg.code for agg in aggregates}
    
    for agg in aggregates:
        deps = set()
        if agg.formula == "CALC" and agg.expression:
            # Extract potential aggregate codes from expression
            # Assuming codes are uppercase alphanumeric strings (e.g., CA, EBITDA, MB_1)
            found_codes = re.findall(r'\b[A-Z][A-Z0-9_]*\b', agg.expression)
            for code in found_codes:
                if code in aggregate_codes:
                    deps.add(code)
        adj[agg.code] = deps

    # DFS to detect cycles
    visited: Set[str] = set()
    path: Set[str] = set()

    def has_cycle(u: str) -> bool:
        visited.add(u)
        path.add(u)
        
        for v in adj.get(u, []):
            if v in path:
                logger.error(f"Circular dependency detected: {' -> '.join(list(path) + [v])}")
                return True
            if v not in visited:
                if has_cycle(v):
                    return True
        
        path.remove(u)
        return False

    for code in aggregate_codes:
        if code not in visited:
            if has_cycle(code):
                raise CircularDependencyError(f"Circular dependency detected involving aggregate '{code}'")

