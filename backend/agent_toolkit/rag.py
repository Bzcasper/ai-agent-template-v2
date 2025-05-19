import os
import logging
from typing import List, Dict, Any, Optional
import asyncio

logger = logging.getLogger(__name__)

class RAGSystem:
    """Retrieval Augmented Generation system for providing context to AI agents."""
    
    def __init__(self, vector_db_client):
        """Initialize with a vector database client."""
        self.vector_db = vector_db_client
        logger.info("RAG System initialized successfully")
        
    async def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant context for a query from the vector database."""
        try:
            # Get vector search results
            search_results = await asyncio.to_thread(
                self.vector_db.semantic_search,
                query=query,
                limit=top_k
            )
            
            # Format results for the agent
            context = []
            for result in search_results:
                context.append({
                    "content": result.get("text", ""),
                    "metadata": {
                        "source": result.get("source", "unknown"),
                        "score": result.get("score", 0),
                        "id": result.get("id", "")
                    }
                })
                
            logger.info(f"Retrieved {len(context)} context items for query")
            return context
            
        except Exception as e:
            logger.error(f"Error retrieving context: {str(e)}")
            return []
            
    async def index_document(self, text: str, metadata: Dict[str, Any]) -> str:
        """Add a document to the RAG system."""
        try:
            doc_id = await asyncio.to_thread(
                self.vector_db.add_document,
                text=text,
                metadata=metadata
            )
            logger.info(f"Indexed document with ID: {doc_id}")
            return doc_id
            
        except Exception as e:
            logger.error(f"Error indexing document: {str(e)}")
            raise