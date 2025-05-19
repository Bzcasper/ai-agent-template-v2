import os
import logging
from supabase import create_client, Client
from typing import Dict, Any, Optional
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class SupabaseClient:
    """Client for Supabase operations (database, auth, storage)."""
    
    def __init__(self):
        """Initialize Supabase client."""
        try:
            # Get Supabase credentials
            supabase_url = os.environ.get("SUPABASE_URL")
            supabase_key = os.environ.get("SUPABASE_KEY")
            
            if not supabase_url or not supabase_key:
                logger.warning("Supabase credentials not found. Using mock client.")
                self.client = None
                return
                
            # Initialize client
            self.client = create_client(supabase_url, supabase_key)
            
            logger.info("Supabase client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {str(e)}")
            self.client = None
            
    async def record_interaction(self, session_id: str, agent_id: str, query: str,
                                response: Optional[str] = None) -> str:
        """Record an agent interaction in the database."""
        if not self.client:
            logger.warning("Supabase client not available, skipping interaction recording")
            return "mock-id"
            
        try:
            # Create interaction record
            interaction = {
                "session_id": session_id,
                "agent_id": agent_id,
                "query": query,
                "response": response,
                "timestamp": datetime.now().isoformat(),
            }
            
            # Insert record
            result = self.client.table("agent_interactions").insert(interaction).execute()
            
            # Get the ID
            if result.data and len(result.data) > 0:
                return result.data[0].get("id")
            return "unknown"
            
        except Exception as e:
            logger.error(f"Error recording interaction: {str(e)}")
            return "error"
            
    async def get_agent_config(self, agent_id: str) -> Dict[str, Any]:
        """Get agent configuration from Supabase."""
        if not self.client:
            # Return mock data for development without Supabase
            return {
                "id": agent_id,
                "name": "Mock Agent",
                "description": "This is a mock agent configuration",
                "model": "gemini-pro",
                "system_prompt": "You are a helpful AI assistant.",
                "tools": []
            }
            
        try:
            # Get agent configuration
            result = self.client.table("agents").select("*").eq("id", agent_id).execute()
            
            if result.data and len(result.data) > 0:
                return result.data[0]
            else:
                logger.warning(f"Agent with ID {agent_id} not found")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting agent config: {str(e)}")
            return {}