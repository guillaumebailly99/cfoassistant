import json
import logging
from decimal import Decimal
from typing import Any, Dict, List

from app.repositories.operation_repository import OperationRepository
from app.services.calculation.calculation_engine import CalculationEngine

logger = logging.getLogger(__name__)

def get_tool_definitions() -> List[Dict[str, Any]]:
    """Return the tool definitions for OpenAI function calling."""
    return [
        {
            "type": "function",
            "function": {
                "name": "get_aggregate",
                "description": (
                    "Get the value of a single financial aggregate (KPI) for a specific period."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The code of the aggregate (e.g., 'REVENUE', 'EBITDA').",
                        },
                        "period": {
                            "type": "string",
                            "description": (
                                "The financial period (e.g., '2024', 'Q3 2024', 'January 2024')."
                            ),
                        },
                    },
                    "required": ["code", "period"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "compare_periods",
                "description": (
                    "Compare a financial aggregate across two different periods, "
                    "including variance analysis."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": (
                                "The code of the aggregate (e.g., 'REVENUE', 'NET_PROFIT')."
                            ),
                        },
                        "period1": {
                            "type": "string",
                            "description": "The first period (base period, e.g., '2023').",
                        },
                        "period2": {
                            "type": "string",
                            "description": "The second period (current period, e.g., '2024').",
                        },
                    },
                    "required": ["code", "period1", "period2"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "breakdown_aggregate",
                "description": (
                    "Get a detailed breakdown of a financial aggregate by account "
                    "for a specific period."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "The code of the aggregate to break down.",
                        },
                        "period": {
                            "type": "string",
                            "description": "The financial period.",
                        },
                    },
                    "required": ["code", "period"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_account_detail",
                "description": (
                    "Get detailed journal entries for specific accounts or account patterns."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "account_pattern": {
                            "type": "string",
                            "description": "The account number or pattern (e.g., '701%', '60%').",
                        },
                        "period": {
                            "type": "string",
                            "description": "The financial period (optional, e.g., '2024-01').",
                        },
                    },
                    "required": ["account_pattern"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_operations",
                "description": (
                    "Search and filter journal entries (operations) with optional filters."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "period": {
                            "type": "string",
                            "description": "Filter by period."
                        },
                        "account_number": {
                            "type": "string",
                            "description": "Filter by exact account number."
                        },
                        "journal_code": {
                            "type": "string",
                            "description": "Filter by journal code."
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Number of operations to return (default 50).",
                            "default": 50
                        }
                    }
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "list_available_periods",
                "description": "List all financial periods that have data available in the system.",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        }
    ]

class ToolExecutor:
    """Executes financial tools called by the LLM."""

    def __init__(self, calculation_engine: CalculationEngine, operation_repo: OperationRepository):
        self.calculation_engine = calculation_engine
        self.operation_repo = operation_repo

    async def execute(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a tool and return the result as a JSON string."""
        logger.info(f"Executing tool: {tool_name} with args: {arguments}")

        try:
            if tool_name == "get_aggregate":
                result = self.calculation_engine.calculate_aggregate(
                    code=arguments["code"], period_query=arguments["period"]
                )
                return self._serialize(
                    result.model_dump() if result else {"error": "Aggregate not found"}
                )

            elif tool_name == "compare_periods":
                result = self.calculation_engine.compare_aggregate(
                    code=arguments["code"],
                    period1_query=arguments["period1"],
                    period2_query=arguments["period2"],
                )
                return self._serialize(
                    result.model_dump() if result else {"error": "Comparison failed"}
                )

            elif tool_name == "breakdown_aggregate":
                result = self.calculation_engine.get_aggregate_breakdown(
                    code=arguments["code"], period_query=arguments["period"]
                )
                return self._serialize(
                    result.model_dump() if result else {"error": "Breakdown failed"}
                )

            elif tool_name == "get_account_detail":
                # get_account_detail uses get_operations with account_number filter
                ops, total = self.operation_repo.get_operations(
                    account_number=arguments["account_pattern"],
                    period=arguments.get("period"),
                    limit=50
                )
                return self._serialize({
                    "items": [op.model_dump() for op in ops],
                    "total": total
                })

            elif tool_name == "get_operations":
                ops, total = self.operation_repo.get_operations(
                    period=arguments.get("period"),
                    account_number=arguments.get("account_number"),
                    journal_code=arguments.get("journal_code"),
                    limit=arguments.get("limit", 50)
                )
                return self._serialize({
                    "items": [op.model_dump() for op in ops],
                    "total": total
                })

            elif tool_name == "list_available_periods":
                periods = self.operation_repo.get_all_periods()
                return self._serialize({"periods": periods})

            else:
                return self._serialize({"error": f"Unknown tool: {tool_name}"})

        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {str(e)}", exc_info=True)
            return self._serialize({"error": str(e)})

    def _serialize(self, data: Any) -> str:
        """Helper to serialize data to JSON, handling Decimals."""
        def default(obj):
            if isinstance(obj, Decimal):
                return float(obj)
            if hasattr(obj, "isoformat"):
                return obj.isoformat()
            raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

        return json.dumps(data, default=default)

