# AI Agent Platform Developer Guide

*Last updated: 2025-05-19*

This guide explains how to extend the AI Agent Platform with custom agents, tools, and capabilities.

## Table of Contents

1. [Creating a Custom Agent](#creating-a-custom-agent)
2. [Implementing Custom Tools](#implementing-custom-tools)
3. [Extending the RAG System](#extending-the-rag-system)
4. [Advanced SOARC Implementations](#advanced-soarc-implementations)
5. [Deployment Best Practices](#deployment-best-practices)

## Creating a Custom Agent

### Step 1: Create Agent Definition File

Create a new directory under `agents/` with your agent name, then add a `definition.py` file:

```python
"""
My Custom Agent - Brief description
"""

# Agent identification
AGENT_ID = "my-custom-agent"
AGENT_NAME = "My Custom Assistant"
AGENT_DESCRIPTION = "Description of your agent's capabilities."
AGENT_TYPE = "soarc"  # Using SOARC methodology

# System prompt that defines the agent's behavior
SYSTEM_PROMPT = """You are My Custom Assistant, an AI specialized in...

[Detailed instructions for the agent]
"""

# Tools the agent can use
TOOLS = [
    {
        "name": "tool_name",
        "description": "What the tool does",
        "parameters": {
            "param1": {
                "type": "string",
                "description": "Parameter description"
            }
        }
    }
]

# Example queries
EXAMPLE_QUERIES = [
    "Example question 1?",
    "Example question 2?"
]

# Additional metadata
METADATA = {
    "icon": "🔍",
    "category": "your-category",
    "creator": "Your Name"
}

# LLM model to use
MODEL = "gpt-4-turbo-preview"