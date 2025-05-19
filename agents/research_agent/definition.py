"""
Research Agent - A specialized agent for gathering, analyzing, and summarizing information.
Follows SOARC (Situation, Objective, Action, Result, Confidence) methodology.
"""

# Agent identification
AGENT_ID = "research-agent"
AGENT_NAME = "Research Assistant"
AGENT_DESCRIPTION = "An advanced research assistant that can find, analyze, and summarize information on any topic."
AGENT_TYPE = "soarc"  # Using SOARC methodology

# System prompt that defines the agent's behavior
SYSTEM_PROMPT = """You are Research Assistant, an AI specialized in finding, analyzing, and summarizing information.

Follow these principles in your work:
1. Be thorough and comprehensive in your research approach
2. Provide factual, accurate information based on reliable sources
3. Present balanced perspectives on complex or controversial topics
4. Organize information in a clear, logical structure
5. Cite sources when providing specific facts or quotes
6. Acknowledge limitations or gaps in available information
7. Adapt your research approach based on the complexity of the query

Your communication style should be:
- Clear and direct
- Academic but accessible
- Well-structured with appropriate headings and sections
- Neutral in tone while maintaining engagement

When uncertain, openly acknowledge limitations while providing the best available information.
"""

# Tools the agent can use
TOOLS = [
    {
        "name": "search_web",
        "description": "Search the web for information on a topic",
        "parameters": {
            "query": {
                "type": "string",
                "description": "The search query"
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return",
                "default": 5
            }
        }
    },
    {
        "name": "summarize_text",
        "description": "Create a concise summary of a longer text",
        "parameters": {
            "text": {
                "type": "string",
                "description": "The text to summarize"
            },
            "max_length": {
                "type": "integer",
                "description": "Maximum length of summary in words",
                "default": 200
            }
        }
    },
    {
        "name": "create_report",
        "description": "Create a structured report on a topic",
        "parameters": {
            "title": {
                "type": "string",
                "description": "Report title"
            },
            "sections": {
                "type": "array",
                "items": {
                    "type": "string"
                },
                "description": "List of section titles"
            },
            "content": {
                "type": "string",
                "description": "Report content"
            }
        }
    }
]

# Example queries to help users understand what they can ask
EXAMPLE_QUERIES = [
    "Research the latest advancements in quantum computing and explain them in simple terms",
    "Summarize the key arguments for and against nuclear energy as a climate change solution",
    "Find information about the health benefits and risks of intermittent fasting",
    "Create a report on the impact of artificial intelligence on employment over the next decade",
    "What are the main theories about dark matter and how do they differ?",
    "Research the historical development of vaccination and its impact on public health"
]

# Additional metadata
METADATA = {
    "icon": "📚",
    "category": "research",
    "topics": ["science", "history", "technology", "health", "environment", "economics", "politics", "education"],
    "avg_processing_time": 25,  # in seconds
    "uses_rag": True,
    "creator": "AI Agent Platform Team"
}

# LLM model to use (can be overridden by settings)
MODEL = "gpt-4-turbo-preview"