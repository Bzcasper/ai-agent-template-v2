import os
import weaviate
import logging
from typing import Dict, List, Any, Optional
import uuid

logger = logging.getLogger(__name__)

class WeaviateClient:
    """Client for Weaviate vector database operations."""
    
    def __init__(self):
        """Initialize Weaviate client."""
        try:
            # Get Weaviate connection URL from environment or use default for local Docker
            weaviate_url = os.environ.get("WEAVIATE_URL", "http://weaviate:8080")
            
            # Connect to Weaviate
            self.client = weaviate.Client(weaviate_url)
            
            # Ensure schema exists
            self._ensure_schema()
            
            logger.info("Weaviate client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Weaviate client: {str(e)}")
            self.client = None
            
    def _ensure_schema(self):
        """Create schema if it doesn't exist."""
        try:
            # Check if our class exists
            if not self.client.schema.exists("Document"):
                # Define the class for documents
                class_obj = {
                    "class": "Document",
                    "vectorizer": "text2vec-openai",  # Using OpenAI for vectorization
                    "moduleConfig": {
                        "text2vec-openai": {
                            "model": "ada",
                            "modelVersion": "002",
                            "type": "text"
                        }
                    },
                    "properties": [
                        {
                            "name": "text",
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
                                    "vectorizePropertyName": False
                                }
                            }
                        },
                        {
                            "name": "metadata",
                            "dataType": ["string"],
                            "moduleConfig": {
                                "text2vec-openai": {
                                    "skip": True,
                                    "vectorizePropertyName": False
                                }
                            }
                        }
                    ]
                }
                
                # Create the class
                self.client.schema.create_class(class_obj)
                logger.info("Created 'Document' schema in Weaviate")
                
        except Exception as e:
            logger.error(f"Error ensuring schema: {str(e)}")
            raise
            
    def add_document(self, text: str, metadata: Dict[str, Any]) -> str:
        """Add a document to the vector database."""
        if not self.client:
            raise Exception("Weaviate client not initialized")
            
        try:
            # Generate a UUID
            doc_id = str(uuid.uuid4())
            
            # Add the object
            self.client.data_object.create(
                data_object={
                    "text": text,
                    "source": metadata.get("source", "unknown"),
                    "metadata": str(metadata)  # Convert to string as Weaviate expects simple types
                },
                class_name="Document",
                uuid=doc_id
            )
            
            return doc_id
            
        except Exception as e:
            logger.error(f"Error adding document: {str(e)}")
            raise
            
    def semantic_search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Perform semantic search in the vector database."""
        if not self.client:
            raise Exception("Weaviate client not initialized")
            
        try:
            # Perform the vector search
            result = (
                self.client.query
                .get("Document", ["text", "source", "metadata"])
                .with_near_text({"concepts": [query]})
                .with_limit(limit)
                .do()
            )
            
            # Extract and format the results
            documents = []
            if "data" in result and "Get" in result["data"] and "Document" in result["data"]["Get"]:
                for item in result["data"]["Get"]["Document"]:
                    documents.append({
                        "text": item.get("text", ""),
                        "source": item.get("source", "unknown"),
                        "score": item.get("_additional", {}).get("score", 0),
                        "id": item.get("_additional", {}).get("id", "")
                    })
                    
            return documents
            
        except Exception as e:
            logger.error(f"Error in semantic search: {str(e)}")
            return []