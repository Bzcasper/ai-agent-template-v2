"""
Web search implementation using a search API.
"""
import os
import json
import asyncio
from typing import Dict, List, Any, Optional
import httpx

from app.core.logging import get_logger

logger = get_logger(__name__)

# Set API key from environment
API_KEY = os.environ.get("SEARCH_API_KEY", "")
SEARCH_API_URL = os.environ.get("SEARCH_API_URL", "https://api.search.com/v1/search")

async def execute(query: str, num_results: int = 5, search_type: str = "web") -> str:
    """
    Execute a web search query.
    
    Args:
        query: Search query string
        num_results: Number of results to return
        search_type: Type of search (web, news, images)
        
    Returns:
        Formatted search results
    """
    try:
        if not API_KEY:
            logger.warning("No SEARCH_API_KEY provided, using mock results")
            return _get_mock_results(query, num_results, search_type)
            
        # Make API request
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                SEARCH_API_URL,
                params={
                    "q": query,
                    "count": num_results,
                    "type": search_type,
                },
                headers={
                    "X-API-Key": API_KEY,
                    "Accept": "application/json",
                },
            )
            
        # Handle errors
        if response.status_code != 200:
            logger.error(f"Search API error: {response.status_code} - {response.text}")
            return f"Error searching web: API returned status code {response.status_code}"
            
        # Parse results
        results = response.json()
        
        # Format results
        formatted_results = f"Search results for '{query}':\n\n"
        
        for i, result in enumerate(results.get("webPages", {}).get("value", []), 1):
            title = result.get("name", "Untitled")
            url = result.get("url", "")
            snippet = result.get("snippet", "No description available")
            
            formatted_results += f"{i}. **{title}**\n"
            formatted_results += f"   {snippet}\n"
            formatted_results += f"   URL: {url}\n\n"
            
        if not results.get("webPages", {}).get("value", []):
            formatted_results += "No results found for this query."
            
        return formatted_results
        
    except Exception as e:
        logger.exception(f"Error executing web search: {str(e)}")
        return f"Error searching web: {str(e)}"
        
def _get_mock_results(query: str, num_results: int, search_type: str) -> str:
    """
    Generate mock search results for development/testing.
    
    Args:
        query: Search query
        num_results: Number of results
        search_type: Type of search
        
    Returns:
        Formatted mock results
    """
    current_date = "2025-05-19"  # Using the current date from the context
    
    results = f"Search results for '{query}' (MOCK DATA - {current_date}):\n\n"
    
    # Generate mock results
    for i in range(1, min(num_results + 1, 6)):
        results += f"{i}. **Mock search result {i} for: {query}**\n"
        results += f"   This is a simulated result for development purposes. It contains information related to {query} that would typically be found in a search result.\n"
        results += f"   URL: https://example.com/result-{i}-{query.replace(' ', '-')}\n\n"
        
    results += "\n*Note: These are mock results for development. Connect a real search API for production use.*"
    
    return results