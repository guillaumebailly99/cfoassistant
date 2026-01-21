import sys
from unittest.mock import MagicMock, AsyncMock

# Mock dependencies that might be missing in the environment
mock_sse = MagicMock()
class MockEventSourceResponse:
    def __init__(self, generator):
        self.generator = generator
        self.headers = {"content-type": "text/event-stream"}
    def __call__(self, *args, **kwargs):
        # This is what FastAPI calls to execute the response
        return self

sys.modules["openai"] = MagicMock()
sys.modules["sse_starlette"] = mock_sse
sys.modules["sse_starlette.sse"] = mock_sse
mock_sse.EventSourceResponse = MockEventSourceResponse

import pytest
import json
import asyncio
from unittest.mock import patch
from fastapi.testclient import TestClient

# We need to mock these before importing app.main
with patch("app.services.llm.orchestrator.AsyncOpenAI"):
    from app.main import app
    from app.models.chat import ChatResponse, ChatMessage

from app.api.deps import get_llm_orchestrator

client = TestClient(app)

@pytest.mark.asyncio
async def test_chat_endpoint_non_streaming():
    """Test standard non-streaming chat request."""
    mock_orchestrator = AsyncMock()
    mock_orchestrator.chat_completion.return_value = ChatResponse(
        response_text="Hello, how can I help you?",
        conversation_id="test-conv-123"
    )
    
    app.dependency_overrides[get_llm_orchestrator] = lambda: mock_orchestrator
    
    try:
        response = client.post(
            "/api/chat",
            json={
                "message": "Hello",
                "stream": False
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["response_text"] == "Hello, how can I help you?"
        assert data["conversation_id"] == "test-conv-123"
    finally:
        app.dependency_overrides = {}

@pytest.mark.asyncio
async def test_chat_endpoint_streaming():
    """Test streaming chat request with SSE."""
    mock_orchestrator = AsyncMock()
    
    async def mock_generator():
        yield json.dumps({"type": "content", "text": "Hello", "conversation_id": "test-conv-sse"})
        yield json.dumps({"type": "done", "conversation_id": "test-conv-sse"})
        
    mock_orchestrator.chat_completion.return_value = mock_generator()
    app.dependency_overrides[get_llm_orchestrator] = lambda: mock_orchestrator
    
    try:
        with patch("app.api.routes.chat.EventSourceResponse", side_effect=lambda g: {"streamed": True}):
            response = client.post(
                "/api/chat",
                json={
                    "message": "Hello",
                    "stream": True
                }
            )
            
            assert response.status_code == 200
            assert response.json() == {"streamed": True}
    finally:
        app.dependency_overrides = {}

@pytest.mark.asyncio
async def test_chat_endpoint_timeout():
    """Test chat endpoint timeout handling."""
    mock_orchestrator = AsyncMock()
    app.dependency_overrides[get_llm_orchestrator] = lambda: mock_orchestrator
    
    try:
        # We mock wait_for to raise TimeoutError immediately
        with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError()):
            response = client.post(
                "/api/chat",
                json={
                    "message": "Too slow",
                    "stream": False
                }
            )
            assert response.status_code == 504
            assert "timed out" in response.json()["detail"]
    finally:
        app.dependency_overrides = {}

@pytest.mark.asyncio
@patch("app.services.llm.orchestrator.AsyncOpenAI")
async def test_conversation_history_persistence(mock_openai_class):
    """Test that history is maintained across calls for the same conversation_id."""
    from app.services.llm.orchestrator import LLMOrchestrator
    from app.services.llm.sessions import session_manager
    
    # Clear session manager before test
    session_manager._sessions = {}
    
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    
    # Mock responses
    mock_resp1 = MagicMock()
    mock_resp1.choices = [MagicMock(message=MagicMock(content="Response 1", tool_calls=None))]
    mock_resp1.usage = MagicMock(prompt_tokens=5, completion_tokens=5, total_tokens=10)
    mock_resp1.model = "gpt-4o"
    
    mock_resp2 = MagicMock()
    mock_resp2.choices = [MagicMock(message=MagicMock(content="Response 2", tool_calls=None))]
    mock_resp2.usage = MagicMock(prompt_tokens=5, completion_tokens=5, total_tokens=10)
    mock_resp2.model = "gpt-4o"
    
    mock_client.chat.completions.create = AsyncMock(side_effect=[mock_resp1, mock_resp2])
    
    mock_tool_executor = MagicMock()
    mock_prompt_builder = MagicMock()
    mock_prompt_builder.build.return_value = "System Prompt"
    
    orchestrator = LLMOrchestrator(mock_prompt_builder, mock_tool_executor)
    
    conv_id = "test-history-id"
    
    # First call
    await orchestrator.chat_completion(message="Message 1", conversation_id=conv_id)
    
    # Second call
    await orchestrator.chat_completion(message="Message 2", conversation_id=conv_id)
    
    # Verify OpenAI was called with history
    assert mock_client.chat.completions.create.call_count == 2
    
    second_call_kwargs = mock_client.chat.completions.create.call_args_list[1][1]
    messages = second_call_kwargs["messages"]
    
    # System + User 1 + Assistant 1 + User 2
    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "Message 1"
    assert messages[2]["role"] == "assistant"
    assert messages[2]["content"] == "Response 1"
    assert messages[3]["role"] == "user"
    assert messages[3]["content"] == "Message 2"

