"""
Pydantic schemas for agent-related data structures.
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    """
    Request to an agent.
    """
    query: str = Field(..., description="User's query or message")
    session_id: Optional[str] = Field(None, description="Session identifier for conversation context")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context for the query")

class AgentResponse(BaseModel):
    """
    Response from an agent.
    """
    response: str = Field(..., description="Agent's response text")
    session_id: str = Field(..., description="Session identifier")
    agent_id: str = Field(..., description="Agent identifier")
    timestamp: str = Field(..., description="ISO timestamp of the response")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional response metadata")

class StreamChunk(BaseModel):
    """
    Chunk of a streaming response.
    """
    chunk: str = Field(..., description="Text chunk")
    done: bool = Field(..., description="Whether this is the final chunk")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Chunk metadata")

class AgentConfig(BaseModel):
    """
    Agent configuration.
    """
    id: str = Field(..., description="Unique identifier")
    name: str = Field(..., description="Display name")
    description: str = Field(..., description="Description of capabilities")
    type: str = Field("soarc", description="Agent type (soarc, react, etc.)")
    system_prompt: str = Field(..., description="System message defining behavior")
    tools: List[Dict[str, Any]] = Field(default_factory=list, description="Available tools")
    model: str = Field("gpt-4-turbo-preview", description="LLM model to use")
    example_queries: List[str] = Field(default_factory=list, description="Example queries for the agent")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

class AgentDetail(BaseModel):
    """
    Public agent details for API responses.
    """
    id: str = Field(..., description="Unique identifier")
    name: str = Field(..., description="Display name")
    description: str = Field(..., description="Description of capabilities")
    type: str = Field(..., description="Agent type")
    capabilities: List[str] = Field(..., description="List of capabilities or tools")
    example_queries: List[str] = Field(..., description="Example queries for the agent")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")