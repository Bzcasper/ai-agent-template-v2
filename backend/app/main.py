"""
Main FastAPI application entry point.
"""
import os
import time
import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.core.logging import setup_logging, get_logger
from app.core.agent_manager import AgentManager
from app.core.storage import StorageManager
from app.schemas.agent import AgentRequest, AgentResponse, StreamChunk
from app.schemas.common import ErrorResponse
from app.schemas.memory import MemoryItem

# Initialize logging
logger = get_logger(__name__)

# Application lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan for startup and shutdown events.
    """
    # Startup
    try:
        # Setup logging
        setup_logging()
        
        # Initialize storage
        storage_manager = StorageManager()
        app.state.storage = storage_manager
        
        # Initialize agent manager 
        agent_manager = AgentManager(storage_manager)
        app.state.agent_manager = agent_manager
        
        # Run health checks
        await agent_manager.health_check()
        
        logger.info("Application startup complete")
    except Exception as e:
        logger.error(f"Application startup failed: {str(e)}")
        raise
        
    yield
    
    # Shutdown
    try:
        # Close resources
        await app.state.agent_manager.shutdown()
        await app.state.storage.close()
        logger.info("Application shutdown complete")
    except Exception as e:
        logger.error(f"Error during application shutdown: {str(e)}")

# Initialize FastAPI app
app = FastAPI(
    title="AI Agent Platform API",
    description="State-of-the-art AI agent platform with SOARC reasoning patterns",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware for request timing
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """
    Track processing time for all requests.
    """
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for all unhandled exceptions.
    """
    logger.exception(f"Unhandled exception for {request.url}: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            status="error",
            message="An unexpected error occurred",
            detail=str(exc) if settings.DEBUG else "Internal server error",
        ).dict(),
    )

# Agent endpoints
@app.post(
    "/api/agents/{agent_id}/query", 
    response_model=AgentResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    }
)
async def query_agent(
    agent_id: str, 
    request: AgentRequest, 
    background_tasks: BackgroundTasks,
):
    """
    Process a single query to an AI agent using the SOARC methodology.
    """
    start_time = time.time()
    
    try:
        # Get agent by ID
        agent = await app.state.agent_manager.get_agent(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent with ID {agent_id} not found")
        
        # Process with SOARC agent
        result = await agent.process_query(
            query=request.query,
            session_id=request.session_id,
            context=request.context,
        )
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        # Record the interaction asynchronously
        background_tasks.add_task(
            app.state.storage.record_interaction,
            session_id=result.session_id,
            agent_id=agent_id,
            query=request.query,
            response=result.response,
            metadata=result.metadata,
        )
        
        # Return response
        return AgentResponse(
            response=result.response,
            session_id=result.session_id,
            agent_id=agent_id,
            timestamp=datetime.now().isoformat(),
            metadata={
                **result.metadata, 
                "processing_time_ms": processing_time_ms
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error processing agent query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agent processing error: {str(e)}")

@app.post("/api/agents/{agent_id}/stream")
async def stream_agent_response(
    agent_id: str,
    request: AgentRequest,
    background_tasks: BackgroundTasks,
):
    """
    Stream an agent's response including reasoning steps in real-time.
    """
    async def event_generator():
        try:
            # Get agent by ID
            agent = await app.state.agent_manager.get_agent(agent_id)
            if not agent:
                error_msg = json.dumps(
                    StreamChunk(
                        chunk=f"Error: Agent with ID {agent_id} not found",
                        done=True,
                        metadata={"error": True, "status_code": 404}
                    ).dict()
                )
                yield error_msg
                return
                
            # Record start for analytics
            start_time = time.time()
            full_response = []
            last_metadata = None
            
            # Stream response and reasoning from SOARC agent
            async for step in agent.stream_reasoning(
                query=request.query,
                session_id=request.session_id,
                context=request.context,
            ):
                # Extract step data
                step_text = step.get("text", "")
                step_done = step.get("done", False)
                step_metadata = step.get("metadata", {})
                
                # Keep track of last metadata for final processing
                if step_metadata:
                    last_metadata = step_metadata
                
                # Append to full response for later storage
                full_response.append(step_text)
                
                # Stream to client
                yield json.dumps(
                    StreamChunk(
                        chunk=step_text,
                        done=step_done,
                        metadata=step_metadata
                    ).dict()
                )
                
                # Small delay to avoid CPU spinning
                await asyncio.sleep(0.01)
            
            # Processing complete - compute time
            processing_time_ms = int((time.time() - start_time) * 1000)
            
            # Join the complete response for storage
            complete_response = "".join(full_response)
            
            # Store interaction asynchronously
            background_tasks.add_task(
                app.state.storage.record_interaction,
                session_id=request.session_id or f"session_{int(time.time())}",
                agent_id=agent_id,
                query=request.query,
                response=complete_response,
                metadata={
                    **(last_metadata or {}),
                    "streaming": True,
                    "processing_time_ms": processing_time_ms
                }
            )
                
        except Exception as e:
            logger.exception(f"Error in streaming response: {str(e)}")
            yield json.dumps(
                StreamChunk(
                    chunk=f"Error: {str(e)}",
                    done=True,
                    metadata={"error": True}
                ).dict()
            )
    
    return EventSourceResponse(event_generator())

@app.get("/api/agents")
async def list_agents():
    """
    Get a list of all available agents.
    """
    try:
        agents = await app.state.agent_manager.list_agents()
        return {"agents": agents}
    except Exception as e:
        logger.exception(f"Error listing agents: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error listing agents: {str(e)}")

@app.get("/api/agents/{agent_id}")
async def get_agent(agent_id: str):
    """
    Get agent details by ID.
    """
    try:
        agent = await app.state.agent_manager.get_agent_detail(agent_id)
        if not agent:
            raise HTTPException(status_code=404, detail=f"Agent with ID {agent_id} not found")
        return agent
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error getting agent: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting agent: {str(e)}")

# Memory and session endpoints
@app.get("/api/sessions/{session_id}/memory")
async def get_session_memory(session_id: str):
    """
    Get memory items for a specific session.
    """
    try:
        memory_items = await app.state.storage.get_session_memory(session_id)
        return {"memory_items": memory_items}
    except Exception as e:
        logger.exception(f"Error getting session memory: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting session memory: {str(e)}")

@app.post("/api/sessions/{session_id}/memory")
async def add_memory_item(session_id: str, memory_item: MemoryItem):
    """
    Add a new memory item to a session.
    """
    try:
        item_id = await app.state.storage.add_memory_item(
            session_id=session_id,
            content=memory_item.content,
            metadata=memory_item.metadata,
        )
        return {"item_id": item_id}
    except Exception as e:
        logger.exception(f"Error adding memory item: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error adding memory item: {str(e)}")

# Health check endpoint
@app.get("/health")
async def health_check():
    """
    Health check endpoint that verifies all components are working.
    """
    services_status = {}
    
    # Check vector database
    try:
        vector_db_status = await app.state.storage.health_check_vector_db()
        services_status["vector_db"] = {
            "status": "healthy" if vector_db_status else "unhealthy",
            "details": vector_db_status
        }
    except Exception as e:
        services_status["vector_db"] = {"status": "unhealthy", "error": str(e)}
    
    # Check database
    try:
        db_status = await app.state.storage.health_check_db()
        services_status["database"] = {
            "status": "healthy" if db_status else "unhealthy",
            "details": db_status
        }
    except Exception as e:
        services_status["database"] = {"status": "unhealthy", "error": str(e)}
    
    # Check cache
    try:
        cache_status = await app.state.storage.health_check_cache()
        services_status["cache"] = {
            "status": "healthy" if cache_status else "unhealthy",
            "details": cache_status
        }
    except Exception as e:
        services_status["cache"] = {"status": "unhealthy", "error": str(e)}
    
    # Overall status
    all_healthy = all(
        service["status"] == "healthy" 
        for service in services_status.values()
    )
    
    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.now().isoformat(),
        "services": services_status,
        "version": app.version,
    }

# Only for direct execution (not when imported)
if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)