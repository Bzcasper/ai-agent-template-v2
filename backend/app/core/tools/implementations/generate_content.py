"""
Content generation tool implementation.
"""
import time
import json
from typing import Dict, List, Any, Optional
import asyncio
import openai

from app.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

async def execute(
    topic: str, 
    format: str = "blog", 
    tone: str = "professional", 
    length: int = 500
) -> str:
    """
    Generate content based on specified parameters.
    
    Args:
        topic: Topic to write about
        format: Content format (blog, email, social, report)
        tone: Desired tone
        length: Target word count
        
    Returns:
        Generated content
    """
    try:
        # Create client
        client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Create system prompt based on parameters
        system_prompt = _get_content_prompt(format, tone, length)
        
        # Make API request
        response = await asyncio.to_thread(
            client.chat.completions.create,
            model=settings.DEFAULT_LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Create content about: {topic}"}
            ],
            temperature=0.7,
            max_tokens=min(length * 5, 4000),  # Approximate tokens based on length
        )
        
        # Extract and return content
        if response.choices and len(response.choices) > 0:
            return response.choices[0].message.content
        else:
            return "Error: No content generated"
            
    except Exception as e:
        logger.exception(f"Error generating content: {str(e)}")
        return f"Error generating content: {str(e)}"
        
def _get_content_prompt(format: str, tone: str, length: int) -> str:
    """
    Create a specialized system prompt based on content parameters.
    
    Args:
        format: Content format
        tone: Desired tone
        length: Target word count
        
    Returns:
        Specialized system prompt
    """
    # Base prompt
    prompt = f"""You are a professional content creator specializing in {format} writing.
Your task is to create {format} content with approximately {length} words in a {tone} tone.

Follow these guidelines:
"""
    
    # Format-specific guidelines
    if format == "blog":
        prompt += """
- Create an engaging headline
- Include an introduction that hooks the reader
- Structure with clear h2 and h3 headings
- Use bullet points for readability where appropriate
- Include a conclusion with a call to action
- Write in a web-friendly format with short paragraphs
"""
    elif format == "email":
        prompt += """
- Create a compelling subject line
- Begin with a personalized greeting
- Keep paragraphs short and scannable
- Include clear call-to-action buttons/links
- End with a professional signature
- Ensure the content is direct and focused
"""
    elif format == "social":
        prompt += """
- Keep content concise and engaging
- Use hashtags appropriately
- Include a hook in the first line
- Consider adding a question or call to engagement
- Format appropriately for social media
- Use emojis sparingly but effectively
"""
    elif format == "report":
        prompt += """
- Include an executive summary
- Structure with formal headings and subheadings
- Present information in a logical sequence
- Include data points and evidence
- Maintain a professional, analytical tone
- End with conclusions and recommendations
"""
    
    # Tone-specific guidelines
    prompt += f"\nFor a {tone} tone, your writing should be "
    
    if tone == "professional":
        prompt += "formal, authoritative, and focused on expertise while remaining accessible."
    elif tone == "friendly":
        prompt += "warm, conversational, and approachable while maintaining clarity."
    elif tone == "authoritative":
        prompt += "confident, evidence-based, and definitive in style and assertions."
    elif tone == "casual":
        prompt += "relaxed, conversational, and informal while remaining respectful and clear."
    else:
        prompt += "balanced, clear, and appropriate for general audiences."
    
    return prompt