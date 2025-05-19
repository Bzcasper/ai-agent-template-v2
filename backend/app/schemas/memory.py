"""
Memory-related schema definitions.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

class MemoryItem(BaseModel):
    """
    Item in agent memory.
    """
    content: str = Field(..., description="Memory content")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Memory metadata")

class ConversationItem(BaseModel):
    """
    Item in conversation history.
    """
    user_message: str = Field(..., description="User's message")
    assistant_message: str = Field(..., description="Assistant's response")
    timestamp: str = Field(..., description="ISO timestamp of the interaction")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Interaction metadata")