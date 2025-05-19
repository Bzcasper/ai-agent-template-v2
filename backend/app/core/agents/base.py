"""
Base class for all agent implementations.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, AsyncGenerator, Union

class BaseAgent(ABC):
    """
    Abstract base class that all agent implementations should extend.
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str,
        system_prompt: str,
        tools: List[Dict[str, Any]],
        model: str,
        storage: Any,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize base agent.
        
        Args:
            agent_id: Unique identifier for the agent
            name: Display name of the agent
            description: Description of the agent's capabilities
            system_prompt: System message defining the agent's behavior
            tools: List of tools available to the agent
            model: LLM model to use for the agent
            storage: Storage manager instance
            metadata: Additional agent metadata
        """
        self.agent_id = agent_id
        self.name = name
        self.description = description
        self.system_prompt = system_prompt
        self.tools = tools
        self.model = model
        self.storage = storage
        self.metadata = metadata or {}
        
    @abstractmethod
    async def process_query(
        self, 
        query: str, 
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Process a query and generate a response.
        
        Args:
            query: User's query
            session_id: Session identifier for conversation context
            context: Additional context for the query
            
        Returns:
            Dict containing response and metadata
        """
        pass
        
    @abstractmethod
    async def stream_reasoning(
        self,
        query: str,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream the reasoning process in real-time.
        
        Args:
            query: User's query
            session_id: Session identifier for conversation context
            context: Additional context for the query
            
        Yields:
            Dict with reasoning step text, done flag, and metadata
        """
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """Clean up resources used by the agent."""
        pass