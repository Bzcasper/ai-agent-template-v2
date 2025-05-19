"""
Storage manager for various persistence needs.
"""

import os
import json
import time
import asyncio
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
import uuid

import weaviate
import redis.asyncio as redis
from supabase import create_client, Client

from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

class StorageManager:
    """
    Manages various storage backends:
    - Vector database (Weaviate)
    - Relational database (Supabase/PostgreSQL)
    - Cache (Redis)
    """
    
    def __init__(self):
        """Initialize storage manager."""
        self._init_vector_db()
        self._init_database()
        self._init_cache()
        
    def _init_vector_db(self) -> None:
        """Initialize vector database client."""
        try:
            self.weaviate_url = settings.WEAVIATE_URL
            
            # Initialize client
            self.vector_db = weaviate.Client(self.weaviate_url)
            
            # Ensure schema exists
            self._ensure_vector_schema()
            
            logger.info(f"Vector database initialized: {self.weaviate_url}")
        except Exception as e:
            logger.error(f"Failed to initialize vector database: {str(e)}")
            self.vector_db = None
            
    def _init_database(self) -> None:
        """Initialize relational database client."""
        try:
            self.supabase_url = settings.SUPABASE_URL
            self.supabase_key = settings.SUPABASE_KEY
            
            if not self.supabase_url or not self.supabase_key:
                logger.warning("Supabase credentials not configured, using mock database")
                self.database = None
            else:
                # Initialize Supabase client
                self.database = create_client(self.supabase_url, self.supabase_key)
                logger.info(f"Database initialized: {self.supabase_url}")
        except Exception as e:
            logger.error(f"Failed to initialize database: {str(e)}")
            self.database = None
            
    def _init_cache(self) -> None:
        """Initialize cache client."""
        try:
            self.redis_url = settings.REDIS_URL
            
            # Initialize Redis client
            self.cache = redis.from_url(self.redis_url)
            
            # Test connection
            asyncio.create_task(self._test_cache_connection())
            
            logger.info(f"Cache initialized: {self.redis_url}")
        except Exception as e:
            logger.error(f"Failed to initialize cache: {str(e)}")
            self.cache = None
            
    async def _test_cache_connection(self) -> None:
        """Test cache connection."""
        try:
            if self.cache:
                await self.cache.ping()
                logger.info("Cache connection successful")
        except Exception as e:
            logger.error(f"Cache connection test failed: {str(e)}")
            
    def _ensure_vector_schema(self) -> None:
        """Ensure vector database schema exists."""
        try:
            if not self.vector_db:
                return
                
            # Check for Document class
            if not self.vector_db.schema.exists("Document"):
                class_obj = {
                    "class": "Document",
                    "vectorizer": "text2vec-openai",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "model": "text-embedding-3-small",
                            "type": "text"
                        }
                    },
                    "properties": [
                        {
                            "name": "content",
                            "dataType": ["text"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": False,
                                    "vectorizePropertyName": False
                                }
                            }
                        },
                        {
                            "name": "source",
                            "dataType": ["string"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": True,
                                }
                            }
                        },
                        {
                            "name": "metadata",
                            "dataType": ["string"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": True,
                                }
                            }
                        },
                        {
                            "name": "collection",
                            "dataType": ["string"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": True,
                                }
                            }
                        },
                        {
                            "name": "timestamp",
                            "dataType": ["date"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": True,
                                }
                            }
                        }
                    ]
                }
                
                self.vector_db.schema.create_class(class_obj)
                logger.info("Created Document schema in vector database")
                
        except Exception as e:
            logger.exception(f"Error ensuring vector schema: {str(e)}")
            
    async def add_to_vector_store(
        self,
        text: str,
        metadata: Dict[str, Any],
        collection: Optional[str] = None,
    ) -> str:
        """
        Add a document to the vector store.
        
        Args:
            text: Document text content
            metadata: Document metadata
            collection: Collection name
            
        Returns:
            Document ID
        """
        if not self.vector_db:
            return f"mock-id-{uuid.uuid4()}"
            
        try:
            # Generate ID
            doc_id = str(uuid.uuid4())
            
            # Add to Weaviate
            self.vector_db.data_object.create(
                data_object={
                    "content": text,
                    "source": metadata.get("source", "unknown"),
                    "metadata": json.dumps(metadata),
                    "collection": collection or "default",
                    "timestamp": datetime.now().isoformat(),
                },
                class_name="Document",
                uuid=doc_id
            )
            
            return doc_id
        except Exception as e:
            logger.exception(f"Error adding to vector store: {str(e)}")
            raise
            
    async def vector_search(
        self,
        query: str,
        limit: int = 5,
        collection: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search the vector store.
        
        Args:
            query: Search query
            limit: Maximum number of results
            collection: Collection to search
            filters: Metadata filters
            
        Returns:
            List of document results
        """
        if not self.vector_db:
            return []
            
        try:
            # Build query
            weaviate_query = (
                self.vector_db.query
                .get("Document", ["content", "source", "metadata", "collection", "timestamp"])
                .with_near_text({"concepts": [query]})
                .with_limit(limit)
            )
            
            # Add collection filter if specified
            if collection:
                weaviate_query = weaviate_query.with_where({
                    "path": ["collection"],
                    "operator": "Equal",
                    "valueString": collection
                })
                
            # Add additional filters if specified
            if filters:
                # Convert filters to Weaviate where clauses
                # This is simplified and would need more complex logic for production
                for key, value in filters.items():
                    filter_obj = {
                        "path": ["metadata"],
                        "operator": "Like",
                        "valueString": f"*\"{key}\"*\"{value}\"*"
                    }
                    weaviate_query = weaviate_query.with_additional_where(filter_obj)
            
            # Execute query
            result = weaviate_query.do()
            
            # Parse results
            documents = []
            if "data" in result and "Get" in result["data"] and "Document" in result["data"]["Get"]:
                for item in result["data"]["Get"]["Document"]:
                    try:
                        metadata = json.loads(item.get("metadata", "{}"))
                    except:
                        metadata = {}
                        
                    documents.append({
                        "content": item.get("content", ""),
                        "source": item.get("source", "unknown"),
                        "metadata": metadata,
                        "id": item.get("_additional", {}).get("id", ""),
                        "score": item.get("_additional", {}).get("score", 0),
                    })
            
            return documents
        except Exception as e:
            logger.exception(f"Error in vector search: {str(e)}")
            return []
            
    async def keyword_search(
        self,
        query: str,
        limit: int = 5,
        collection: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Perform keyword search in the vector store.
        
        Args:
            query: Search query
            limit: Maximum number of results
            collection: Collection to search
            filters: Metadata filters
            
        Returns:
            List of document results
        """
        if not self.vector_db:
            return []
            
        try:
            # Build query with BM25 (if supported by backend)
            # For Weaviate, we'll simulate keyword search with near text
            # In a production system, use a proper sparse retrieval method
            weaviate_query = (
                self.vector_db.query
                .get("Document", ["content", "source", "metadata", "collection", "timestamp"])
                .with_near_text({
                    "concepts": query.split(),  # Split into keywords
                    "certainty": 0.6,  # Lower certainty for broader matches
                })
                .with_limit(limit)
            )
            
            # Add collection filter if specified
            if collection:
                weaviate_query = weaviate_query.with_where({
                    "path": ["collection"],
                    "operator": "Equal",
                    "valueString": collection
                })
            
            # Execute query
            result = weaviate_query.do()
            
            # Parse results
            documents = []
            if "data" in result and "Get" in result["data"] and "Document" in result["data"]["Get"]:
                for item in result["data"]["Get"]["Document"]:
                    try:
                        metadata = json.loads(item.get("metadata", "{}"))
                    except:
                        metadata = {}
                        
                    # Filter results based on additional filters
                    if filters:
                        match = True
                        for key, value in filters.items():
                            if key in metadata and metadata[key] != value:
                                match = False
                                break
                        if not match:
                            continue
                            
                    documents.append({
                        "content": item.get("content", ""),
                        "source": item.get("source", "unknown"),
                        "metadata": metadata,
                        "id": item.get("_additional", {}).get("id", ""),
                        "score": item.get("_additional", {}).get("score", 0),
                    })
            
            return documents
        except Exception as e:
            logger.exception(f"Error in keyword search: {str(e)}")
            return []
            
    async def add_to_cache(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
    ) -> bool:
        """
        Add a value to the cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
            
        Returns:
            Success flag
        """
        if not self.cache:
            return False
            
        try:
            # Serialize value if needed
            if not isinstance(value, (str, bytes)):
                serialized = json.dumps(value)
            else:
                serialized = value
                
            # Add to cache with TTL
            if ttl:
                await self.cache.setex(key, ttl, serialized)
            else:
                await self.cache.set(key, serialized)
                
            return True
        except Exception as e:
            logger.exception(f"Error adding to cache: {str(e)}")
            return False
            
    async def get_from_cache(self, key: str) -> Any:
        """
        Get a value from the cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None
        """
        if not self.cache:
            return None
            
        try:
            # Get from cache
            value = await self.cache.get(key)
            
            # Return None if not found
            if value is None:
                return None
                
            # Try to deserialize
            try:
                return json.loads(value)
            except:
                # Return as-is if not JSON
                return value
        except Exception as e:
            logger.exception(f"Error getting from cache: {str(e)}")
            return None
            
    async def add_interaction(
        self,
        session_id: str,
        user_message: str,
        assistant_message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add an interaction to the database.
        
        Args:
            session_id: Session identifier
            user_message: User's message
            assistant_message: Assistant's response
            metadata: Additional metadata
            
        Returns:
            Interaction ID
        """
        if not self.database:
            # Mock for development without database
            return f"mock-interaction-{uuid.uuid4()}"
            
        try:
            # Create interaction record
            interaction = {
                "session_id": session_id,
                "user_message": user_message,
                "assistant_message": assistant_message,
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat(),
            }
            
            # Insert to database
            result = await asyncio.to_thread(
                self.database.table("interactions").insert,
                interaction
            )
            
            # Get ID from result
            if hasattr(result, "data") and result.data and len(result.data) > 0:
                return result.data[0].get("id")
            return f"mock-interaction-{uuid.uuid4()}"
        except Exception as e:
            logger.exception(f"Error adding interaction: {str(e)}")
            return f"error-interaction-{uuid.uuid4()}"
            
    async def get_session_interactions(
        self,
        session_id: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Get interactions for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of interactions
            
        Returns:
            List of interactions
        """
        if not self.database:
            # Mock for development without database
            return []
            
        try:
            # Query database
            result = await asyncio.to_thread(
                self.database.table("interactions")
                .select("*")
                .eq("session_id", session_id)
                .order("timestamp", desc=True)
                .limit(limit)
                .execute
            )
            
            # Parse result
            if hasattr(result, "data"):
                return result.data
            return []
        except Exception as e:
            logger.exception(f"Error getting session interactions: {str(e)}")
            return []
            
    async def get_agent_config(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """
        Get agent configuration from the database.
        
        Args:
            agent_id: Agent identifier
            
        Returns:
            Agent configuration or None
        """
        if not self.database:
            # Mock for development without database
            return None
            
        try:
            # Query database
            result = await asyncio.to_thread(
                self.database.table("agents")
                .select("*")
                .eq("id", agent_id)
                .execute
            )
            
            # Parse result
            if hasattr(result, "data") and result.data and len(result.data) > 0:
                return result.data[0]
            return None
        except Exception as e:
            logger.exception(f"Error getting agent config: {str(e)}")
            return None
            
    async def add_memory_item(
        self,
        session_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Add a memory item to the database.
        
        Args:
            session_id: Session identifier
            content: Memory content
            metadata: Additional metadata
            
        Returns:
            Memory item ID
        """
        if not self.database:
            # Mock for development without database
            return f"mock-memory-{uuid.uuid4()}"
            
        try:
            # Create memory item
            memory_item = {
                "session_id": session_id,
                "content": content,
                "metadata": metadata or {},
                "timestamp": datetime.now().isoformat(),
            }
            
            # Insert to database
            result = await asyncio.to_thread(
                self.database.table("memory_items").insert,
                memory_item
            )
            
            # Get ID from result
            if hasattr(result, "data") and result.data and len(result.data) > 0:
                return result.data[0].get("id")
            return f"mock-memory-{uuid.uuid4()}"
        except Exception as e:
            logger.exception(f"Error adding memory item: {str(e)}")
            return f"error-memory-{uuid.uuid4()}"
            
    async def get_memory_items(
        self,
        session_id: Optional[str] = None,
        limit: int = 10,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get memory items from the database.
        
        Args:
            session_id: Optional session filter
            limit: Maximum number of items
            filters: Additional filters
            
        Returns:
            List of memory items
        """
        if not self.database:
            # Mock for development without database
            return []
            
        try:
            # Start query
            query = self.database.table("memory_items").select("*")
            
            # Add session filter if provided
            if session_id:
                query = query.eq("session_id", session_id)
                
            # Add order and limit
            query = query.order("timestamp", desc=True).limit(limit)
            
            # Execute query
            result = await asyncio.to_thread(query.execute)
            
            # Parse result
            if hasattr(result, "data"):
                # Apply additional filters if needed
                if filters:
                    filtered_items = []
                    for item in result.data:
                        metadata = item.get("metadata", {})
                        match = True
                        for key, value in filters.items():
                            if key in metadata and metadata[key] != value:
                                match = False
                                break
                        if match:
                            filtered_items.append(item)
                    return filtered_items
                return result.data
            return []
        except Exception as e:
            logger.exception(f"Error getting memory items: {str(e)}")
            return []
            
    async def record_interaction(
        self,
        session_id: str,
        agent_id: str,
        query: str,
        response: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Record an agent interaction for analytics.
        
        Args:
            session_id: Session identifier
            agent_id: Agent identifier
            query: User's query
            response: Agent's response
            metadata: Additional metadata
        """
        try:
            # Add interaction to database
            await self.add_interaction(
                session_id=session_id,
                user_message=query,
                assistant_message=response,
                metadata={
                    "agent_id": agent_id,
                    **(metadata or {})
                }
            )
            
            # Log for analytics
            logger.info(
                f"Recorded interaction: session={session_id}, agent={agent_id}, "
                f"query_len={len(query)}, response_len={len(response)}"
            )
        except Exception as e:
            logger.exception(f"Error recording interaction: {str(e)}")
            
    async def health_check_vector_db(self) -> Dict[str, Any]:
        """
        Check health of vector database.
        
        Returns:
            Health status information
        """
        if not self.vector_db:
            return {"status": "not_configured"}
            
        try:
            # Check schema
            schema_status = self.vector_db.schema.get()
            
            return {
                "status": "healthy",
                "version": self.vector_db._connection.get_meta()["version"],
                "classes": len(schema_status["classes"]),
            }
        except Exception as e:
            logger.exception(f"Vector database health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
            
    async def health_check_db(self) -> Dict[str, Any]:
        """
        Check health of relational database.
        
        Returns:
            Health status information
        """
        if not self.database:
            return {"status": "not_configured"}
            
        try:
            # Simple health check
            result = await asyncio.to_thread(
                self.database.rpc("health_check").execute
            )
            
            return {"status": "healthy"}
        except Exception as e:
            logger.exception(f"Database health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
            
    async def health_check_cache(self) -> Dict[str, Any]:
        """
        Check health of cache.
        
        Returns:
            Health status information
        """
        if not self.cache:
            return {"status": "not_configured"}
            
        try:
            # Ping the cache
            ping_result = await self.cache.ping()
            
            return {
                "status": "healthy",
                "ping": ping_result,
            }
        except Exception as e:
            logger.exception(f"Cache health check failed: {str(e)}")
            return {"status": "unhealthy", "error": str(e)}
            
    async def close(self) -> None:
        """Close all storage connections."""
        try:
            # Close cache connection
            if self.cache:
                await self.cache.close()
                
            logger.info("Closed storage connections")
        except Exception as e:
            logger.exception(f"Error closing storage connections: {str(e)}")