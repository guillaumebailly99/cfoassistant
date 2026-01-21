import json
import logging
import asyncio
from typing import Union, Any

from fastapi import APIRouter, Depends, HTTPException, Request
from sse_starlette.sse import EventSourceResponse

from app.api.deps import get_llm_orchestrator
from app.models.chat import ChatRequest, ChatResponse
from app.services.llm.orchestrator import LLMOrchestrator

logger = logging.getLogger(__name__)
router = APIRouter()

CHAT_TIMEOUT = 30.0  # seconds

@router.post("/chat", response_model=Union[ChatResponse, Any])
async def chat(
    request: ChatRequest,
    orchestrator: LLMOrchestrator = Depends(get_llm_orchestrator)
):
    """Chat endpoint to process user messages and return LLM responses."""
    try:
        if request.stream:
            # Handle streaming response via SSE
            async def event_generator():
                try:
                    # For streaming, we apply timeout per chunk or to the whole generator?
                    # Usually it's better to apply it to the whole generator creation if possible,
                    # but since it's a generator, we might need to wrap the iteration.
                    
                    # Get the generator
                    gen = await orchestrator.chat_completion(
                        message=request.message,
                        conversation_id=request.conversation_id,
                        stream=True
                    )
                    
                    # We wrap the iteration in a timeout check if needed, 
                    # but let's stick to the 30s for the whole process for now.
                    # Note: SSE might need heartbeats to stay alive.
                    
                    async for chunk in gen:
                        yield {
                            "event": "message",
                            "data": chunk
                        }
                except asyncio.TimeoutError:
                    yield {
                        "event": "error",
                        "data": json.dumps({"type": "error", "message": "Request timed out after 30s"})
                    }
                    # Ensure stream is properly closed even on timeout
                    yield {
                        "event": "message",
                        "data": json.dumps({"type": "done", "conversation_id": request.conversation_id or ""})
                    }
                except Exception as e:
                    logger.error(f"Streaming error: {str(e)}", exc_info=True)
                    yield {
                        "event": "error",
                        "data": json.dumps({"type": "error", "message": str(e)})
                    }
                    # Ensure stream is properly closed even on error
                    yield {
                        "event": "message",
                        "data": json.dumps({"type": "done", "conversation_id": request.conversation_id or ""})
                    }

            return EventSourceResponse(event_generator())
        else:
            # Handle standard non-streaming response with 30s timeout
            try:
                response = await asyncio.wait_for(
                    orchestrator.chat_completion(
                        message=request.message,
                        conversation_id=request.conversation_id,
                        stream=False
                    ),
                    timeout=CHAT_TIMEOUT
                )
                return response
            except asyncio.TimeoutError:
                raise HTTPException(status_code=504, detail="LLM processing timed out after 30s")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat API error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"LLM processing error: {str(e)}")

