from datetime import datetime
from typing import List, Literal, Optional, Any, Dict
from pydantic import BaseModel, Field

class ToolCall(BaseModel):
    """Details of a tool call made by the LLM."""
    id: str
    function_name: str
    arguments: Dict[str, Any]
    result: Optional[Any] = None

class DataTable(BaseModel):
    """Structured data returned by a tool and intended for table display."""
    title: str
    columns: List[str]
    rows: List[Dict[str, Any]]

class VisualizationHint(BaseModel):
    """Configuration for a data visualization."""
    type: Literal["bar", "line", "table"]
    title: str
    data: List[Dict[str, Any]]
    options: Optional[Dict[str, Any]] = None

class ChatMessage(BaseModel):
    """A message in the conversation thread."""
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tool_calls: Optional[List[ToolCall]] = None
    data_tables: Optional[List[DataTable]] = None
    visualization_hints: Optional[List[VisualizationHint]] = None

class ChatRequest(BaseModel):
    """Input for the chat API."""
    message: str
    conversation_id: Optional[str] = None
    stream: bool = False

class ChatResponse(BaseModel):
    """Output from the chat API."""
    response_text: str
    conversation_id: str
    tool_calls_made: Optional[List[ToolCall]] = None
    data_tables: Optional[List[DataTable]] = None
    visualization_hints: Optional[List[VisualizationHint]] = None

