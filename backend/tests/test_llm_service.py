import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.services.llm.orchestrator import LLMOrchestrator
from app.services.llm.prompts import SystemPromptBuilder
from app.models.aggregate import AggregateDefinition
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def mock_repo():
    repo = MagicMock()
    repo.get_all_periods.return_value = ["2024-01", "2024-02"]
    return repo

@pytest.fixture
def prompt_builder(mock_repo):
    return SystemPromptBuilder(mock_repo)

@patch("app.services.llm.prompts.load_aggregates")
def test_system_prompt_builder(mock_load, prompt_builder, mock_repo):
    """Test that SystemPromptBuilder constructs the prompt correctly with dynamic data."""
    mock_load.return_value = [
        AggregateDefinition(code="REV", name="Revenue", formula="SUM", accounts=["70%"]),
        AggregateDefinition(code="EXP", name="Expenses", formula="SUM", accounts=["60%"])
    ]
    
    prompt = prompt_builder.build()
    
    # Check for dynamic data
    assert "2024-01, 2024-02" in prompt
    assert "REV: Revenue" in prompt
    assert "EXP: Expenses" in prompt
    # Check for core persona
    assert "expert financial analyst" in prompt.lower()
    assert "cfo" in prompt.lower()

@pytest.mark.asyncio
@patch("app.services.llm.orchestrator.AsyncOpenAI")
async def test_llm_orchestrator_chat_completion(mock_openai_class, prompt_builder):
    """Test that LLMOrchestrator calls OpenAI API with correct messages and parameters."""
    # Setup mock client and response
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hello! I am your assistant.", tool_calls=None))]
    mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    mock_response.model = "gpt-4o"
    
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
    
    mock_tool_executor = MagicMock()
    orchestrator = LLMOrchestrator(prompt_builder, mock_tool_executor)
    
    messages = [{"role": "user", "content": "How is the revenue?"}]
    response = await orchestrator.chat_completion(messages)
    
    assert response == "Hello! I am your assistant."
    mock_client.chat.completions.create.assert_called_once()
    
    # Verify messages sent to OpenAI
    args, kwargs = mock_client.chat.completions.create.call_args
    sent_messages = kwargs["messages"]
    assert sent_messages[0]["role"] == "system"
    assert "expert financial analyst" in sent_messages[0]["content"].lower()
    assert sent_messages[1]["role"] == "user"
    assert sent_messages[1]["content"] == "How is the revenue?"
    
    # Verify usage of settings
    assert kwargs["model"] == "gpt-4o"
    assert kwargs["temperature"] == 0.3
    assert kwargs["max_tokens"] == 2000

@pytest.mark.asyncio
@patch("app.services.llm.orchestrator.AsyncOpenAI")
async def test_llm_orchestrator_error_handling(mock_openai_class, prompt_builder):
    """Test that LLMOrchestrator handles API errors gracefully."""
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    mock_client.chat.completions.create = AsyncMock(side_effect=Exception("OpenAI API Error"))
    
    mock_tool_executor = MagicMock()
    orchestrator = LLMOrchestrator(prompt_builder, mock_tool_executor)
    
    with pytest.raises(Exception) as excinfo:
        await orchestrator.chat_completion([{"role": "user", "content": "Hi"}])
    
    assert "OpenAI API Error" in str(excinfo.value)

def test_chat_endpoint(mock_repo):
    """Integration test for the chat API endpoint with mocked LLM orchestrator."""
    client = TestClient(app)
    
    with patch("app.api.deps.get_llm_orchestrator") as mock_get_orchestrator:
        mock_orchestrator = AsyncMock()
        mock_orchestrator.chat_completion.return_value = "This is a mocked response."
        mock_get_orchestrator.return_value = mock_orchestrator
        
        response = client.post(
            "/api/chat",
            json={
                "messages": [
                    {"role": "user", "content": "Hello assistant"}
                ]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["response"]["role"] == "assistant"
        assert data["response"]["content"] == "This is a mocked response."
        mock_orchestrator.chat_completion.assert_called_once_with([
            {"role": "user", "content": "Hello assistant"}
        ])

