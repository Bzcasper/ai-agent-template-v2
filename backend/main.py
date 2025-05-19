import os
from typing import Dict, List, Optional, Any
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
import asyncio
import json
import logging
from datetime import datetime

# Import agent frameworks
from agent_toolkit.google_adk import GoogleADKAgent
from agent_toolkit.rag import RAGSystem
from agent_toolkit.weaviate_client import WeaviateClient
from agent_toolkit.supabase_client import SupabaseClient
from agent_toolkit.modal_client import ModalClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Agent Platform API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, specify your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize clients
@app.on_event("startup")
async def startup_event():
    app.state.weaviate = WeaviateClient()
    app.state.supabase = SupabaseClient()
    app.state.modal = ModalClient()
    app.state.rag = RAGSystem(app.state.weaviate)
    app.state.google_adk = GoogleADKAgent()
    
    logger.info("All services initialized successfully")

# Request and response models
class AgentRequest(BaseModel):
    query: str
    agent_id: str
    session_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    
class AgentResponse(BaseModel):
    response: str
    session_id: str
    agent_id: str
    timestamp: str
    metadata: Optional[Dict[str, Any]] = None

class StreamChunk(BaseModel):
    chunk: str
    done: bool
    metadata: Optional[Dict[str, Any]] = None

# Agent endpoints
@app.post("/api/agent/query", response_model=AgentResponse)
async def query_agent(request: AgentRequest, background_tasks: BackgroundTasks):
    """Process a single query to an AI agent."""
    try:
        # Record the interaction in database
        session_id = request.session_id or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        background_tasks.add_task(
            app.state.supabase.record_interaction,
            session_id=session_id,
            agent_id=request.agent_id,
            query=request.query
        )
        
        # Get context-relevant information using RAG
        context = await app.state.rag.retrieve(request.query)
        
        # Process with Google ADK
        response = await app.state.google_adk.process_query(
            query=request.query,
            context=context,
            session_id=session_id
        )
        
        return AgentResponse(
            response=response,
            session_id=session_id,
            agent_id=request.agent_id,
            timestamp=datetime.now().isoformat(),
            metadata={"context_used": bool(context)}
        )
        
    except Exception as e:
        logger.error(f"Error processing agent query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agent processing error: {str(e)}")

@app.post("/api/agent/query/stream")
async def stream_agent_response(request: AgentRequest):
    """Stream an agent's response in chunks."""
    async def event_generator():
        try:
            # Get context using RAG
            context = await app.state.rag.retrieve(request.query)
            
            # Stream response from Google ADK
            async for chunk in app.state.google_adk.stream_response(
                query=request.query,
                context=context,
                session_id=request.session_id
            ):
                yield json.dumps(
                    StreamChunk(
                        chunk=chunk["text"],
                        done=chunk["done"],
                        metadata=chunk.get("metadata")
                    ).dict()
                )
                
        except Exception as e:
            logger.error(f"Error in streaming response: {str(e)}")
            yield json.dumps(
                StreamChunk(
                    chunk=f"Error: {str(e)}",
                    done=True,
                    metadata={"error": True}
                ).dict()
            )
    
    return EventSourceResponse(event_generator())

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)