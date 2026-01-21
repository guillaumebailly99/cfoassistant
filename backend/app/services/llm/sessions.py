from typing import Dict, List
from app.models.chat import ChatMessage

class SessionManager:
    """In-memory manager for chat conversation history."""
    
    def __init__(self):
        self._sessions: Dict[str, List[ChatMessage]] = {}

    def get_history(self, conversation_id: str) -> List[ChatMessage]:
        """Retrieve the message history for a given conversation ID."""
        return self._sessions.get(conversation_id, [])

    def add_message(self, conversation_id: str, message: ChatMessage):
        """Add a new message to the conversation history."""
        if conversation_id not in self._sessions:
            self._sessions[conversation_id] = []
        self._sessions[conversation_id].append(message)

    def clear_session(self, conversation_id: str):
        """Clear the history for a given conversation ID."""
        if conversation_id in self._sessions:
            del self._sessions[conversation_id]

# Singleton instance for the application
session_manager = SessionManager()

