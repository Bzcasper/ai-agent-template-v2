"""
Memory manager for agent conversation history and knowledge persistence.
"""

import time
import json
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta

from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

class MemoryManager:
    """
    Manages different types of memory for agents:
    - Conversation history (short-term)
    - Knowledge items (long-term)
    - Working memory (temporary reasoning artifacts)
    """
    
    def __init__(self, storage):
        """
        Initialize memory manager.
        
        Args:
            storage: Storage manager instance
        """
        self.storage = storage
        self.retention_days = settings.MEMORY_RETENTION_DAYS
        self.max_tokens = settings.MEMORY_MAX_TOKENS
        
    async def get_conversation_history(
        self, 
        session_id: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get recent conversation history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of interactions to return
            
        Returns:
            List of conversation history items (user and assistant messages)
        """
        try:
            history = await self.storage.get_session_interactions(
                session_id=session_id,
                limit=limit,
            )
            return history
        except Exception as e:
            logger.exception(f"Error getting conversation history: {str(e)}")
            return []
            
    async def add_interaction(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a new interaction to conversation history.
        
        Args:
            session_id: Session identifier
            user_message: User's message
            assistant_message: Assistant's response
            metadata: Additional metadata for the interaction
            
        Returns:
            Interaction ID
        """
        try:
            interaction_id = await self.storage.add_interaction(
                session_id=session_id,
                user_message=user_message,
                assistant_message=assistant_message,
                metadata=metadata,
            )
            return interaction_id
        except Exception as e:
            logger.exception(f"Error adding interaction: {str(e)}")
            return ""
            
    async def add_knowledge_item(
        self,
        session_id: str,
        content: str,
        source: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a knowledge item to long-term memory.
        
        Args:
            session_id: Session identifier
            content: Knowledge content
            source: Source of the knowledge
            metadata: Additional metadata
            
        Returns:
            Knowledge item ID
        """
        try:
            # Combine metadata
            combined_metadata = metadata or {}
            if source:
                combined_metadata["source"] = source
                
            # Add knowledge item
            item_id = await self.storage.add_memory_item(
                session_id=session_id,
                content=content,
                metadata=combined_metadata,
            )
            
            # Index in vector store for retrieval
            await self.storage.add_to_vector_store(
                text=content,
                metadata={
                    "session_id": session_id,
                    "item_id": item_id,
                    "source": source or "memory",
                    "timestamp": datetime.now().isoformat(),
                    **combined_metadata,
                },
                collection="knowledge",
            )
            
            return item_id
        except Exception as e:
            logger.exception(f"Error adding knowledge item: {str(e)}")
            return ""
            
    async def get_knowledge_items(
        self,
        session_id: Optional[str] = None,
        query: Optional[str] = None,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get knowledge items from long-term memory.
        
        Args:
            session_id: Optional session filter
            query: Optional semantic search query
            limit: Maximum number of items to return
            filters: Additional metadata filters
            
        Returns:
            List of knowledge items
        """
        try:
            # Prepare filters
            combined_filters = filters or {}
            if session_id:
                combined_filters["session_id"] = session_id
                
            # If query is provided, use vector search
            if query:
                items = await self.storage.vector_search(
                    query=query,
                    limit=limit,
                    collection="knowledge",
                    filters=combined_filters,
                )
            else:
                # Otherwise, get latest items
                items = await self.storage.get_memory_items(
                    session_id=session_id,
                    limit=limit,
                    filters=combined_filters,
                )
                
            return items
        except Exception as e:
            logger.exception(f"Error getting knowledge items: {str(e)}")
            return []
            
    async def set_working_memory(
        self,
        session_id: str,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Set a value in working memory (temporary).
        
        Args:
            session_id: Session identifier
            key: Memory key
            value: Memory value
            ttl: Time-to-live in seconds
            
        Returns:
            Success flag
        """
        try:
            # Create cache key
            cache_key = f"working_memory:{session_id}:{key}"
            
            # Store value in cache
            success = await self.storage.add_to_cache(
                key=cache_key,
                value=value,
                ttl=ttl or 3600,  # Default 1 hour TTL
            )
            
            return success
        except Exception as e:
            logger.exception(f"Error setting working memory: {str(e)}")
            return False
            
    async def get_working_memory(
        self,
        session_id: str,
        key: str,
        default: Any = None,
    ) -> Any:
        """
        Get a value from working memory.
        
        Args:
            session_id: Session identifier
            key: Memory key
            default: Default value if not found
            
        Returns:
            Memory value or default
        """
        try:
            # Create cache key
            cache_key = f"working_memory:{session_id}:{key}"
            
            # Get value from cache
            value = await self.storage.get_from_cache(cache_key)
            
            return value if value is not None else default
        except Exception as e:
            logger.exception(f"Error getting working memory: {str(e)}")
            return default