import json
import logging
import uuid
from typing import Any, Dict, List, Optional, Union, AsyncGenerator

from openai import AsyncOpenAI

from app.config import settings
from app.models.chat import ChatMessage, ChatResponse, ToolCall, DataTable, VisualizationHint
from app.services.llm.prompts import SystemPromptBuilder
from app.services.llm.sessions import session_manager
from app.services.llm.tools import ToolExecutor, get_tool_definitions

logger = logging.getLogger(__name__)

class LLMOrchestrator:
    """Orchestrator for interacting with OpenAI LLM with tool calling support."""

    def __init__(self, prompt_builder: SystemPromptBuilder, tool_executor: ToolExecutor):
        """Initialize the orchestrator.

        Args:
            prompt_builder: Builder for constructing the system prompt.
            tool_executor: Executor for financial tools.
        """
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.prompt_builder = prompt_builder
        self.tool_executor = tool_executor

    async def chat_completion(
        self, 
        message: str, 
        conversation_id: Optional[str] = None,
        stream: bool = False
    ) -> Union[ChatResponse, AsyncGenerator[str, None]]:
        """Get a chat completion from the LLM, handling tool calls and history.

        Args:
            message: The user's message.
            conversation_id: Unique ID for the conversation session.
            stream: Whether to stream the response.

        Returns:
            A ChatResponse object or an async generator for streaming.
        """
        if not conversation_id:
            conversation_id = str(uuid.uuid4())

        # 1. Retrieve history
        history = session_manager.get_history(conversation_id)

        # 2. Add user message to history
        user_msg = ChatMessage(role="user", content=message)
        session_manager.add_message(conversation_id, user_msg)
        # Note: history is already updated because session_manager.add_message 
        # appends to the same list object.

        # 3. Prepare full message list for OpenAI
        system_prompt = self.prompt_builder.build()
        openai_messages = [{"role": "system", "content": system_prompt}]
        for msg in history:
            openai_messages.append({"role": msg.role, "content": msg.content})

        tools = get_tool_definitions()

        if stream:
            return self._stream_chat_completion(openai_messages, conversation_id)
        else:
            return await self._process_chat_completion(openai_messages, conversation_id, tools)

    async def _process_chat_completion(
        self, 
        messages: List[Dict[str, Any]], 
        conversation_id: str,
        tools: List[Dict[str, Any]]
    ) -> ChatResponse:
        """Process a non-streaming chat completion."""
        try:
            # First LLM call
            response = await self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                tools=tools,
                tool_choice="auto",
            )

            self._log_usage(response)

            message_obj = response.choices[0].message
            tool_calls_made = []
            data_tables = []
            visualization_hints = []

            # Check if the LLM wants to call tools
            if message_obj.tool_calls:
                # Add the assistant's tool call message to history for the LLM
                messages.append(message_obj)

                # Execute all tool calls
                for tool_call in message_obj.tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)

                    # Execute tool
                    tool_result_str = await self.tool_executor.execute(
                        tool_name=function_name,
                        arguments=function_args
                    )
                    
                    tool_result_data = json.loads(tool_result_str)
                    
                    # Create ToolCall model
                    tc = ToolCall(
                        id=tool_call.id,
                        function_name=function_name,
                        arguments=function_args,
                        result=tool_result_data
                    )
                    tool_calls_made.append(tc)

                    # Generate visualization hints
                    hints = self._get_visualization_hints(function_name, tool_result_data)
                    visualization_hints.extend(hints)

                    # Check if result is tabular and should be a DataTable
                    if "items" in tool_result_data and isinstance(tool_result_data["items"], list):
                        items = tool_result_data["items"]
                        if items:
                            columns = list(items[0].keys())
                            data_tables.append(DataTable(
                                title=f"Result from {function_name}",
                                columns=columns,
                                rows=items
                            ))
                    elif "top_drivers" in tool_result_data and isinstance(tool_result_data["top_drivers"], list):
                        drivers = tool_result_data["top_drivers"]
                        if drivers:
                            columns = list(drivers[0].keys())
                            data_tables.append(DataTable(
                                title=f"Top Drivers for {tool_result_data.get('name', 'Aggregate')}",
                                columns=columns,
                                rows=drivers
                            ))

                    # Add tool result to messages for second LLM call
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "name": function_name,
                        "content": tool_result_str,
                    })

                # Second LLM call with tool results
                second_response = await self.client.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    temperature=settings.LLM_TEMPERATURE,
                    max_tokens=settings.LLM_MAX_TOKENS,
                )

                self._log_usage(second_response)
                final_content = second_response.choices[0].message.content or ""
            else:
                final_content = message_obj.content or ""

            # Create ChatResponse
            chat_response = ChatResponse(
                response_text=final_content,
                conversation_id=conversation_id,
                tool_calls_made=tool_calls_made if tool_calls_made else None,
                data_tables=data_tables if data_tables else None,
                visualization_hints=visualization_hints if visualization_hints else None
            )

            # Add assistant message to history
            assistant_msg = ChatMessage(
                role="assistant", 
                content=final_content,
                tool_calls=tool_calls_made if tool_calls_made else None,
                data_tables=data_tables if data_tables else None,
                visualization_hints=visualization_hints if visualization_hints else None
            )
            session_manager.add_message(conversation_id, assistant_msg)

            return chat_response

        except Exception as e:
            logger.error(f"Error during OpenAI chat completion: {str(e)}", exc_info=True)
            raise

    async def _stream_chat_completion(
        self, 
        messages: List[Dict[str, Any]], 
        conversation_id: str
    ) -> AsyncGenerator[str, None]:
        """Process a streaming chat completion using SSE."""
        try:
            # First LLM call with streaming
            response = await self.client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                tools=get_tool_definitions(),
                tool_choice="auto",
                stream=True,
            )

            full_content = ""
            tool_calls_dict = {}

            async for chunk in response:
                if not chunk.choices:
                    continue
                
                delta = chunk.choices[0].delta
                
                # Handle content
                if delta.content:
                    full_content += delta.content
                    yield json.dumps({
                        "type": "content",
                        "text": delta.content,
                        "conversation_id": conversation_id
                    })
                
                # Handle tool calls in stream
                if delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        if tc_delta.id:
                            tool_calls_dict[tc_delta.index] = {
                                "id": tc_delta.id,
                                "name": tc_delta.function.name,
                                "arguments": tc_delta.function.arguments or ""
                            }
                        elif tc_delta.function.arguments:
                            tool_calls_dict[tc_delta.index]["arguments"] += tc_delta.function.arguments

            # If there were tool calls, execute them and continue
            if tool_calls_dict:
                # 1. Add assistant tool calls to messages
                # We need to format them as proper ToolCall objects for OpenAI
                assistant_tool_calls = []
                for idx in sorted(tool_calls_dict.keys()):
                    tc = tool_calls_dict[idx]
                    assistant_tool_calls.append({
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["name"],
                            "arguments": tc["arguments"]
                        }
                    })
                
                # Notify frontend about tool calls starting
                yield json.dumps({
                    "type": "tool_calls",
                    "tool_calls": assistant_tool_calls,
                    "conversation_id": conversation_id
                })

                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": assistant_tool_calls
                })

                tool_calls_made = []
                data_tables = []
                visualization_hints = []

                # 2. Execute tools
                for tc in assistant_tool_calls:
                    function_name = tc["function"]["name"]
                    function_args = json.loads(tc["function"]["arguments"])

                    tool_result_str = await self.tool_executor.execute(
                        tool_name=function_name,
                        arguments=function_args
                    )
                    
                    tool_result_data = json.loads(tool_result_str)
                    
                    # Create ToolCall model for our history
                    tool_calls_made.append(ToolCall(
                        id=tc["id"],
                        function_name=function_name,
                        arguments=function_args,
                        result=tool_result_data
                    ))

                    # Generate visualization hints
                    hints = self._get_visualization_hints(function_name, tool_result_data)
                    for hint in hints:
                        visualization_hints.append(hint)
                        yield json.dumps({
                            "type": "visualization_hint",
                            "visualization_hint": hint.model_dump(),
                            "conversation_id": conversation_id
                        })

                    # Check for data tables
                    if "items" in tool_result_data and isinstance(tool_result_data["items"], list):
                        items = tool_result_data["items"]
                        if items:
                            columns = list(items[0].keys())
                            dt = DataTable(
                                title=f"Result from {function_name}",
                                columns=columns,
                                rows=items
                            )
                            data_tables.append(dt)
                            # Notify frontend about data table
                            yield json.dumps({
                                "type": "data_table",
                                "data_table": dt.model_dump(),
                                "conversation_id": conversation_id
                            })

                    # Add tool result to messages for final LLM call
                    messages.append({
                        "tool_call_id": tc["id"],
                        "role": "tool",
                        "name": function_name,
                        "content": tool_result_str,
                    })

                # Send completed tool calls with results to frontend
                yield json.dumps({
                    "type": "tool_calls_complete",
                    "tool_calls": [tc.model_dump() for tc in tool_calls_made],
                    "conversation_id": conversation_id
                })

                # 3. Final LLM call (streaming)
                final_response = await self.client.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    temperature=settings.LLM_TEMPERATURE,
                    max_tokens=settings.LLM_MAX_TOKENS,
                    stream=True
                )

                async for chunk in final_response:
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta
                    if delta.content:
                        full_content += delta.content
                        yield json.dumps({
                            "type": "content",
                            "text": delta.content,
                            "conversation_id": conversation_id
                        })

                # Finalize history
                assistant_msg = ChatMessage(
                    role="assistant",
                    content=full_content,
                    tool_calls=tool_calls_made if tool_calls_made else None,
                    data_tables=data_tables if data_tables else None,
                    visualization_hints=visualization_hints if visualization_hints else None
                )
                session_manager.add_message(conversation_id, assistant_msg)

            else:
                # No tool calls, just finalize history
                assistant_msg = ChatMessage(role="assistant", content=full_content)
                session_manager.add_message(conversation_id, assistant_msg)

            # Signal end of stream
            yield json.dumps({"type": "done", "conversation_id": conversation_id})

        except Exception as e:
            logger.error(f"Error during OpenAI streaming: {str(e)}", exc_info=True)
            yield json.dumps({"type": "error", "message": str(e), "conversation_id": conversation_id})

    def _log_usage(self, response: Any) -> None:
        """Track and log token usage."""
        usage = response.usage
        if usage:
            logger.info(
                "LLM Token Usage: "
                f"model={response.model}, "
                f"prompt_tokens={usage.prompt_tokens}, "
                f"completion_tokens={usage.completion_tokens}, "
                f"total_tokens={usage.total_tokens}"
            )

    def _get_visualization_hints(self, tool_name: str, result_data: Dict[str, Any]) -> List[VisualizationHint]:
        """Generate visualization hints based on tool results."""
        hints = []
        
        if tool_name == "compare_periods" and "period1_value" in result_data:
            # Comparison of two periods -> Bar Chart
            hints.append(VisualizationHint(
                type="bar",
                title=f"Comparison: {result_data.get('name', 'Aggregate')}",
                data=[
                    {"name": result_data.get("period1", "Period 1"), "value": result_data.get("period1_value")},
                    {"name": result_data.get("period2", "Period 2"), "value": result_data.get("period2_value")},
                ]
            ))
            
        elif tool_name == "breakdown_aggregate" and "contributions" in result_data:
            # Breakdown by account -> Bar Chart (Top 10)
            contributions = result_data.get("contributions", [])
            if contributions:
                # Use top 10 for visualization to avoid clutter
                # Sort them first just in case
                sorted_contributions = sorted(contributions, key=lambda x: abs(x.get("value", 0)), reverse=True)
                top_contributions = sorted_contributions[:10]
                hints.append(VisualizationHint(
                    type="bar",
                    title=f"Breakdown: {result_data.get('name', 'Aggregate')}",
                    data=[
                        {"name": c.get("account_label") or c.get("account_number"), "value": c.get("value")}
                        for c in top_contributions
                    ]
                ))
                
        return hints

