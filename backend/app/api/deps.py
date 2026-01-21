from typing import Generator

from fastapi import Depends

from app.repositories.operation_repository import OperationRepository
from app.services.calculation.calculation_engine import CalculationEngine
from app.services.llm.orchestrator import LLMOrchestrator
from app.services.llm.prompts import SystemPromptBuilder
from app.services.llm.tools import ToolExecutor


def get_operation_repository() -> Generator[OperationRepository, None, None]:
    """Dependency for providing OperationRepository."""
    repo = OperationRepository()
    try:
        yield repo
    finally:
        repo.close()


def get_calculation_engine(
    repo: OperationRepository = Depends(get_operation_repository)
) -> CalculationEngine:
    """Dependency for providing CalculationEngine."""
    return CalculationEngine(repo)


def get_tool_executor(
    engine: CalculationEngine = Depends(get_calculation_engine),
    repo: OperationRepository = Depends(get_operation_repository)
) -> ToolExecutor:
    """Dependency for providing ToolExecutor."""
    return ToolExecutor(engine, repo)


def get_llm_orchestrator(
    repo: OperationRepository = Depends(get_operation_repository),
    tool_executor: ToolExecutor = Depends(get_tool_executor)
) -> LLMOrchestrator:
    """Dependency for providing LLMOrchestrator."""
    prompt_builder = SystemPromptBuilder(repo)
    return LLMOrchestrator(prompt_builder, tool_executor)

