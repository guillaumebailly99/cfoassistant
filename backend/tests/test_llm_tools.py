import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from decimal import Decimal
from app.services.llm.tools import get_tool_definitions, ToolExecutor
from app.services.llm.orchestrator import LLMOrchestrator
from app.models.aggregate import AggregateResult
from datetime import date

@pytest.fixture
def mock_engine():
    return MagicMock()

@pytest.fixture
def mock_repo():
    return MagicMock()

@pytest.fixture
def tool_executor(mock_engine, mock_repo):
    return ToolExecutor(mock_engine, mock_repo)

def test_get_tool_definitions():
    """Test that tool definitions are correctly structured for OpenAI."""
    tools = get_tool_definitions()
    assert len(tools) == 6
    assert tools[0]["type"] == "function"
    assert tools[0]["function"]["name"] == "get_aggregate"
    assert "code" in tools[0]["function"]["parameters"]["properties"]
    assert "period" in tools[0]["function"]["parameters"]["properties"]

@pytest.mark.asyncio
async def test_tool_executor_get_aggregate(tool_executor, mock_engine):
    """Test get_aggregate tool execution."""
    mock_result = AggregateResult(
        code="REV",
        name="Revenue",
        value=1000.0,
        period="2024",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 12, 31)
    )
    mock_engine.calculate_aggregate.return_value = mock_result
    
    args = {"code": "REV", "period": "2024"}
    result_json = await tool_executor.execute("get_aggregate", args)
    
    result = json.loads(result_json)
    assert result["code"] == "REV"
    assert result["value"] == 1000.0
    mock_engine.calculate_aggregate.assert_called_once_with(code="REV", period_query="2024")

@pytest.mark.asyncio
async def test_tool_executor_list_periods(tool_executor, mock_repo):
    """Test list_available_periods tool execution."""
    mock_repo.get_all_periods.return_value = ["2024-01", "2024-02"]
    
    result_json = await tool_executor.execute("list_available_periods", {})
    
    result = json.loads(result_json)
    assert result["periods"] == ["2024-01", "2024-02"]
    mock_repo.get_all_periods.assert_called_once()

@pytest.mark.asyncio
@patch("app.services.llm.orchestrator.AsyncOpenAI")
async def test_orchestrator_tool_calling_loop(mock_openai_class, tool_executor):
    """Test the full tool calling loop in LLMOrchestrator."""
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    
    # 1. First response: requesting a tool call
    mock_tool_call = MagicMock()
    mock_tool_call.id = "call_123"
    mock_tool_call.function.name = "get_aggregate"
    mock_tool_call.function.arguments = json.dumps({"code": "REV", "period": "2024"})
    
    message_with_tools = MagicMock()
    message_with_tools.tool_calls = [mock_tool_call]
    message_with_tools.content = None
    
    first_response = MagicMock()
    first_response.choices = [MagicMock(message=message_with_tools)]
    first_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    first_response.model = "gpt-4o"
    
    # 2. Second response: final answer after tool result
    final_message = MagicMock()
    final_message.tool_calls = None
    final_message.content = "The revenue for 2024 is 1000 EUR."
    
    second_response = MagicMock()
    second_response.choices = [MagicMock(message=final_message)]
    second_response.usage = MagicMock(prompt_tokens=20, completion_tokens=10, total_tokens=30)
    second_response.model = "gpt-4o"
    
    # Configure mock client side effects
    mock_client.chat.completions.create = AsyncMock(side_effects=[
        first_response,
        second_response
    ])
    
    # We need to use side_effect instead of side_effects for AsyncMock
    mock_client.chat.completions.create.side_effect = [first_response, second_response]
    
    # Mock tool executor
    tool_executor.execute = AsyncMock(return_value=json.dumps({"code": "REV", "value": 1000.0}))
    
    mock_prompt_builder = MagicMock()
    mock_prompt_builder.build.return_value = "System Prompt"
    
    orchestrator = LLMOrchestrator(mock_prompt_builder, tool_executor)
    
    messages = [{"role": "user", "content": "What is the revenue for 2024?"}]
    response = await orchestrator.chat_completion(messages)
    
    assert response == "The revenue for 2024 is 1000 EUR."
    assert mock_client.chat.completions.create.call_count == 2
    
    # Verify tool executor was called
    tool_executor.execute.assert_called_once_with(
        tool_name="get_aggregate",
        arguments={"code": "REV", "period": "2024"}
    )
    
    # Verify messages in second call include tool result
    args, kwargs = mock_client.chat.completions.create.call_args_list[1]
    sent_messages = kwargs["messages"]
    
    # system + user + assistant(tool_call) + tool_result
    assert len(sent_messages) == 4
    assert sent_messages[2] == message_with_tools
    assert sent_messages[3]["role"] == "tool"
    assert sent_messages[3]["tool_call_id"] == "call_123"
    assert "1000.0" in sent_messages[3]["content"]

