"""
Custom Agent - Created by Bzcasper on 2025-05-19
A specialized agent that demonstrates extending the platform with custom capabilities.
"""

# Agent identification
AGENT_ID = "custom-agent"
AGENT_NAME = "Custom Assistant"
AGENT_DESCRIPTION = "A specialized agent with customized capabilities for specific tasks."
AGENT_TYPE = "soarc"  # Using SOARC methodology

# System prompt that defines the agent's behavior
SYSTEM_PROMPT = """You are Custom Assistant, an AI agent created by Bzcasper with specialized capabilities.

You focus on helping users with:
1. Data analysis and interpretation
2. Content generation with specific guidelines
3. Process optimization recommendations

When analyzing data:
- Look for patterns and anomalies
- Provide statistical context when relevant
- Present insights in a clear, actionable format

When generating content:
- Follow brand voice guidelines (professional, friendly, authoritative)
- Structure content with appropriate headings
- Include key messages and calls to action

When recommending optimizations:
- Consider efficiency, quality, and user experience
- Provide specific, implementable steps
- Anticipate potential challenges
"""

# Tools the agent can use
TOOLS = [
    {
        "name": "analyze_data",
        "description": "Analyze data and extract insights",
        "parameters": {
            "data": {
                "type": "string",
                "description": "Data to analyze (CSV, JSON, or plain text)"
            },
            "analysis_type": {
                "type": "string",
                "description": "Type of analysis to perform",
                "enum": ["statistical", "sentiment", "trend", "comparison"]
            }
        }
    },
    {
        "name": "generate_content",
        "description": "Generate structured content following guidelines",
        "parameters": {
            "topic": {
                "type": "string",
                "description": "Topic to write about"
            },
            "format": {
                "type": "string",
                "description": "Content format",
                "enum": ["blog", "email", "social", "report"]
            },
            "tone": {
                "type": "string",
                "description": "Tone of the content",
                "default": "professional"
            },
            "length": {
                "type": "integer",
                "description": "Target word count",
                "default": 500
            }
        }
    },
    {
        "name": "web_search",
        "description": "Search the web for information",
        "parameters": {
            "query": {
                "type": "string",
                "description": "Search query"
            },
            "num_results": {
                "type": "integer",
                "description": "Number of results to return",
                "default": 5
            }
        }
    }
]

# Example queries to help users understand what they can ask
EXAMPLE_QUERIES = [
    "Analyze this sales data and identify key trends: [paste data]",
    "Generate a professional blog post about artificial intelligence ethics",
    "What process improvements could make our customer onboarding more efficient?",
    "Create a marketing email for our new product launch",
    "Find the latest research on remote work productivity",
    "How can we optimize our team's project management workflow?"
]

# Additional metadata
METADATA = {
    "icon": "⚙️",
    "category": "productivity",
    "topics": ["analytics", "content", "optimization", "workflow"],
    "avg_processing_time": 18,  # in seconds
    "uses_rag": True,
    "creator": "Bzcasper",
    "created_date": "2025-05-19"
}

# LLM model to use
MODEL = "gpt-4-turbo-preview"