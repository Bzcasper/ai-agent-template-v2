import os
import json
import logging
import google.generativeai as genai
from typing import Dict, List, Any, Optional, AsyncGenerator
import asyncio

logger = logging.getLogger(__name__)

class GoogleADKAgent:
    """Integration with Google's Agent Development Kit."""
    
    def __init__(self):
        api_key = os.environ.get("GOOGLE_ADK_API_KEY")
        if not api_key:
            logger.warning("GOOGLE_ADK_API_KEY not found in environment variables")
            return
            
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        logger.info("Google ADK Agent initialized successfully")
        
    async def process_query(self, query: str, context: Optional[List[Dict[str, Any]]] = None, 
                           session_id: Optional[str] = None) -> str:
        """Process a single query with context."""
        try:
            # Prepare the prompt with context if available
            prompt = self._build_prompt(query, context)
            
            # Call the Gemini model
            response = await asyncio.to_thread(
                self.model.generate_content, 
                prompt
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"Error in Google ADK processing: {str(e)}")
            return f"I encountered an error processing your request: {str(e)}"
            
    async def stream_response(self, query: str, context: Optional[List[Dict[str, Any]]] = None,
                             session_id: Optional[str] = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream a response from the AI model."""
        try:
            # Prepare the prompt with context
            prompt = self._build_prompt(query, context)
            
            # Get streaming response
            response = await asyncio.to_thread(
                self.model.generate_content,
                prompt,
                stream=True
            )
            
            # Stream the chunks
            async for chunk in self._process_stream(response):
                yield chunk
                
        except Exception as e:
            logger.error(f"Error in Google ADK streaming: {str(e)}")
            yield {"text": f"Error: {str(e)}", "done": True, "metadata": {"error": True}}
    
    async def _process_stream(self, response):
        """Process the streaming response from Google ADK."""
        for chunk in response:
            if hasattr(chunk, 'text') and chunk.text:
                yield {"text": chunk.text, "done": False}
            await asyncio.sleep(0.01)  # Small delay to avoid blocking
        
        yield {"text": "", "done": True}
            
    def _build_prompt(self, query: str, context: Optional[List[Dict[str, Any]]] = None) -> str:
        """Build a prompt with context for the AI model."""
        if not context:
            return query
            
        # Format context for the model
        context_text = "\n\n".join([
            f"CONTEXT ITEM {i+1}:\n{item.get('content', '')}" 
            for i, item in enumerate(context)
        ])
        
        prompt = f"""I have the following context that might be relevant to answer the query:

{context_text}

Based on this context and your knowledge, please answer the query:
{query}"""
        
        return prompt