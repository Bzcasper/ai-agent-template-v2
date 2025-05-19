"""
Implementation of SOARC (Situation, Objective, Action, Result, Confidence) agent.
This agent uses a structured reasoning methodology for reliable decisions.
"""

import os
import json
import time
import logging
import asyncio
from typing import Dict, List, Any, Optional, AsyncGenerator, Tuple, Union
from datetime import datetime

import openai
from langchain.prompts import ChatPromptTemplate
from langchain.prompts.chat import SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.schema import AIMessage, HumanMessage, SystemMessage
from langgraph.prebuilt import create_react_agent
from langgraph.graph import END, StateGraph
import instructor
from pydantic import BaseModel, Field

from app.config import settings
from app.core.logging import get_logger
from app.core.agents.base import BaseAgent
from app.core.memory.memory_manager import MemoryManager
from app.core.tools.tool_executor import ToolExecutor
from app.core.retrievers.rag_manager import RAGManager

# Configure logger
logger = get_logger(__name__)

class SOARCReasoning(BaseModel):
    """
    Structured reasoning using SOARC methodology.
    """
    situation: str = Field(
        description="Clear understanding of the current context, user needs, and constraints"
    )
    objective: str = Field(
        description="Well-defined goals that need to be accomplished to address the situation"
    )
    actions: List[str] = Field(
        description="Specific steps or procedures to be taken to achieve the objective"
    )
    result: str = Field(
        description="The final answer, solution, or response to the user's query"
    )
    confidence: float = Field(
        description="Confidence score between 0.0 and 1.0 for the result",
        ge=0.0,
        le=1.0
    )
    reasoning_path: Optional[List[str]] = Field(
        default=None,
        description="Chain of thought reasoning steps taken to arrive at the result"
    )

class SOARCAgent(BaseAgent):
    """
    Agent implementation using SOARC methodology for structured, traceable reasoning.
    """
    
    def __init__(
        self,
        agent_id: str,
        name: str,
        description: str,
        system_prompt: str,
        tools: List[Dict[str, Any]],
        model: str,
        storage: Any,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize SOARC agent.
        
        Args:
            agent_id: Unique identifier for the agent
            name: Display name of the agent
            description: Description of the agent's capabilities
            system_prompt: System message defining the agent's behavior
            tools: List of tools available to the agent
            model: LLM model to use for the agent
            storage: Storage manager instance
            metadata: Additional agent metadata
        """
        super().__init__(
            agent_id=agent_id,
            name=name,
            description=description,
            system_prompt=system_prompt,
            tools=tools,
            model=model,
            storage=storage,
            metadata=metadata,
        )
        
        # Set up instructor client for structured outputs
        openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.client = instructor.from_openai(openai_client)
        
        # Initialize memory manager
        self.memory = MemoryManager(storage)
        
        # Initialize tool executor
        self.tool_executor = ToolExecutor()
        for tool in tools:
            self.tool_executor.register_tool(tool)
            
        # Initialize RAG manager
        self.rag = RAGManager(storage)
        
        # Set up SOARC prompt
        self._setup_soarc_prompt()
        
        # Initialize langgraph for complex reasoning
        self._setup_langgraph()
        
        logger.info(f"Initialized SOARC agent: {agent_id}")
        
    def _setup_soarc_prompt(self) -> None:
        """Set up the SOARC methodology prompt."""
        # Base system message with SOARC methodology guidance
        soarc_guidance = """
You are an advanced AI assistant using the SOARC methodology for structured reasoning:

S - SITUATION: Understand the context, user needs, and constraints.
O - OBJECTIVE: Define clear goals to address the situation.
A - ACTIONS: Identify specific steps to achieve the objective.
R - RESULT: Provide a final answer or solution based on your actions.
C - CONFIDENCE: Assess your confidence in the result.

Follow this framework for every query:
1. Analyze and understand the user's query (Situation)
2. Determine what needs to be accomplished (Objective)
3. List specific steps or research needed (Actions)
4. Execute those actions using available tools
5. Synthesize a complete response (Result)
6. Rate your confidence in the answer (Confidence)

{custom_system_instructions}
"""
        
        # Add custom system instructions
        system_with_soarc = soarc_guidance.format(
            custom_system_instructions=self.system_prompt
        )
        
        # Create the complete prompt template
        self.soarc_prompt = ChatPromptTemplate.from_messages([
            SystemMessagePromptTemplate.from_template(system_with_soarc),
            HumanMessagePromptTemplate.from_template(
                "User Query: {query}\n\n"
                "Context (if available): {context}\n\n"
                "Previous conversation history: {history}\n\n"
                "Please think through this using the SOARC methodology."
            )
        ])
        
    def _setup_langgraph(self) -> None:
        """Set up LangGraph for complex reasoning flows."""
        # Setup will be implemented in the future
        # This will use LangGraph for more complex workflows
        pass
        
    async def process_query(
        self, 
        query: str, 
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Process a query using SOARC methodology.
        
        Args:
            query: User's query
            session_id: Session identifier for conversation context
            context: Additional context for the query
            
        Returns:
            Dict containing response and metadata
        """
        # Generate session ID if not provided
        if not session_id:
            session_id = f"session_{int(time.time())}"
            
        try:
            # Get conversation history
            history = await self.memory.get_conversation_history(session_id)
            
            # Retrieve relevant information using RAG
            rag_context = await self.rag.retrieve(query, limit=5)
            context_text = self._format_rag_context(rag_context)
            
            # Format context
            formatted_context = context_text
            if context:
                formatted_context += "\n\n" + json.dumps(context)
                
            # Format conversation history
            formatted_history = self._format_conversation_history(history)
            
            # Prepare inputs for reasoning
            inputs = {
                "query": query,
                "context": formatted_context,
                "history": formatted_history,
            }
            
            # Generate structured reasoning using SOARC
            structured_reasoning = await self._generate_soarc_reasoning(inputs)
            
            # Execute any tools if needed
            result = structured_reasoning.result
            if structured_reasoning.actions:
                for action in structured_reasoning.actions:
                    # Check if action is a tool call
                    if action.startswith("Use tool:"):
                        tool_result = await self._execute_tool_from_action(action)
                        # Incorporate tool result into the final result
                        if tool_result:
                            result += f"\n\nAdditional information from tools:\n{tool_result}"
            
            # Store memory
            await self.memory.add_interaction(
                session_id=session_id,
                user_message=query,
                assistant_message=result,
                metadata={
                    "reasoning": structured_reasoning.dict(),
                    "confidence": structured_reasoning.confidence,
                }
            )
            
            # Return result with metadata
            return {
                "response": result,
                "session_id": session_id,
                "metadata": {
                    "confidence": structured_reasoning.confidence,
                    "reasoning": {
                        "situation": structured_reasoning.situation,
                        "objective": structured_reasoning.objective,
                        "actions": structured_reasoning.actions,
                    }
                }
            }
            
        except Exception as e:
            logger.exception(f"Error processing query: {str(e)}")
            return {
                "response": f"I encountered an error while processing your request. Please try again or rephrase your query. Error details: {str(e)}",
                "session_id": session_id,
                "metadata": {"error": str(e)}
            }
            
    async def stream_reasoning(
        self,
        query: str,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream the SOARC reasoning process in real-time.
        
        Args:
            query: User's query
            session_id: Session identifier for conversation context
            context: Additional context for the query
            
        Yields:
            Dict with reasoning step text, done flag, and metadata
        """
        # Generate session ID if not provided
        if not session_id:
            session_id = f"session_{int(time.time())}"
            
        try:
            # Get conversation history
            history = await self.memory.get_conversation_history(session_id)
            
            # Retrieve relevant information using RAG
            rag_context = await self.rag.retrieve(query, limit=5)
            context_text = self._format_rag_context(rag_context)
            
            # Format context
            formatted_context = context_text
            if context:
                formatted_context += "\n\n" + json.dumps(context)
                
            # Format conversation history
            formatted_history = self._format_conversation_history(history)
            
            # Prepare model for streaming
            openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
            
            # Stream the reasoning process
            all_chunks = []
            current_section = "situation"
            
            # Inform that we're starting to process
            yield {
                "text": "Thinking...\n\n",
                "done": False,
                "metadata": {"phase": "start"}
            }
            
            # Format prompt with inputs
            prompt_inputs = {
                "query": query,
                "context": formatted_context,
                "history": formatted_history,
            }
            prompt = self.soarc_prompt.format_messages(**prompt_inputs)
            
            # Convert to OpenAI format
            messages = []
            for msg in prompt:
                if isinstance(msg, SystemMessage):
                    messages.append({"role": "system", "content": msg.content})
                elif isinstance(msg, HumanMessage):
                    messages.append({"role": "user", "content": msg.content})
                elif isinstance(msg, AIMessage):
                    messages.append({"role": "assistant", "content": msg.content})
            
            # Make streaming call to model
            stream = await asyncio.to_thread(
                openai_client.chat.completions.create,
                model=self.model,
                messages=messages,
                temperature=0.7,
                stream=True,
            )
            
            # Process the streaming response
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    chunk_text = chunk.choices[0].delta.content
                    all_chunks.append(chunk_text)
                    
                    # Determine current section based on content
                    if "SITUATION:" in chunk_text:
                        current_section = "situation"
                        yield {
                            "text": "\n## Analyzing the Situation\n",
                            "done": False,
                            "metadata": {"phase": "situation"}
                        }
                    elif "OBJECTIVE:" in chunk_text:
                        current_section = "objective"
                        yield {
                            "text": "\n## Defining Objectives\n",
                            "done": False,
                            "metadata": {"phase": "objective"}
                        }
                    elif "ACTIONS:" in chunk_text:
                        current_section = "actions"
                        yield {
                            "text": "\n## Planning Actions\n",
                            "done": False,
                            "metadata": {"phase": "actions"}
                        }
                    elif "RESULT:" in chunk_text:
                        current_section = "result"
                        yield {
                            "text": "\n## Final Result\n",
                            "done": False,
                            "metadata": {"phase": "result"}
                        }
                    elif "CONFIDENCE:" in chunk_text:
                        current_section = "confidence"
                        
                    # Yield the chunk
                    yield {
                        "text": chunk_text,
                        "done": False,
                        "metadata": {"phase": current_section}
                    }
            
            # Once done, extract the structured reasoning
            full_response = "".join(all_chunks)
            
            # Try to parse the SOARC structure
            structured_reasoning = self._parse_soarc_from_text(full_response)
            
            # Execute any tools if needed
            result = structured_reasoning.result
            if structured_reasoning.actions:
                yield {
                    "text": "\n\n## Executing Tools\n",
                    "done": False,
                    "metadata": {"phase": "tools"}
                }
                
                for action in structured_reasoning.actions:
                    # Check if action is a tool call
                    if action.startswith("Use tool:"):
                        yield {
                            "text": f"\nExecuting: {action}\n",
                            "done": False,
                            "metadata": {"phase": "tools"}
                        }
                        
                        tool_result = await self._execute_tool_from_action(action)
                        
                        # Incorporate tool result
                        if tool_result:
                            yield {
                                "text": f"\nTool result: {tool_result}\n",
                                "done": False,
                                "metadata": {"phase": "tools"}
                            }
                            result += f"\n\nAdditional information from tools:\n{tool_result}"
            
            # Store memory
            await self.memory.add_interaction(
                session_id=session_id,
                user_message=query,
                assistant_message=result,
                metadata={
                    "reasoning": structured_reasoning.dict(),
                    "confidence": structured_reasoning.confidence,
                }
            )
            
            # Final step - just show the clean result
            yield {
                "text": f"\n\n{result}",
                "done": True,
                "metadata": {
                    "confidence": structured_reasoning.confidence,
                    "phase": "complete",
                    "reasoning": {
                        "situation": structured_reasoning.situation,
                        "objective": structured_reasoning.objective,
                        "actions": structured_reasoning.actions,
                    }
                }
            }
            
        except Exception as e:
            logger.exception(f"Error in stream_reasoning: {str(e)}")
            yield {
                "text": f"I encountered an error while processing your request. Please try again or rephrase your query. Error details: {str(e)}",
                "done": True,
                "metadata": {"error": str(e), "phase": "error"}
            }
            
    async def _generate_soarc_reasoning(self, inputs: Dict[str, Any]) -> SOARCReasoning:
        """
        Generate SOARC reasoning structure.
        
        Args:
            inputs: Input parameters including query, context, history
            
        Returns:
            Structured SOARC reasoning
        """
        try:
            # Format the prompt with inputs
            messages = self.soarc_prompt.format_messages(**inputs)
            
            # Convert to OpenAI format
            openai_messages = []
            for msg in messages:
                if isinstance(msg, SystemMessage):
                    openai_messages.append({"role": "system", "content": msg.content})
                elif isinstance(msg, HumanMessage):
                    openai_messages.append({"role": "user", "content": msg.content})
                elif isinstance(msg, AIMessage):
                    openai_messages.append({"role": "assistant", "content": msg.content})
            
            # Use instructor to get structured output
            response = await asyncio.to_thread(
                self.client.chat.completions.create,
                model=self.model,
                response_model=SOARCReasoning,
                messages=openai_messages,
                max_retries=2,
            )
            
            return response
            
        except Exception as e:
            logger.exception(f"Error generating SOARC reasoning: {str(e)}")
            # Return a fallback reasoning structure
            return SOARCReasoning(
                situation=f"Error analyzing situation: {str(e)}",
                objective="Recover from error and provide a helpful response",
                actions=["Simplify processing", "Deliver error information"],
                result=f"I encountered an error while processing your request. Please try again with a simpler query. Error: {str(e)}",
                confidence=0.1,
            )
            
    def _parse_soarc_from_text(self, text: str) -> SOARCReasoning:
        """
        Parse SOARC structure from raw text response.
        
        Args:
            text: Raw text response from LLM
            
        Returns:
            Structured SOARC reasoning
        """
        # Default values
        situation = ""
        objective = ""
        actions = []
        result = ""
        confidence = 0.5
        
        # Extract sections based on headers
        sections = text.split("\n")
        current_section = None
        
        for line in sections:
            if "SITUATION:" in line:
                current_section = "situation"
                situation = line.split("SITUATION:")[1].strip()
            elif "OBJECTIVE:" in line:
                current_section = "objective"
                objective = line.split("OBJECTIVE:")[1].strip()
            elif "ACTIONS:" in line:
                current_section = "actions"
                actions_text = line.split("ACTIONS:")[1].strip()
                # Parse actions list
                actions = [action.strip() for action in actions_text.split("\n") if action.strip()]
            elif "RESULT:" in line:
                current_section = "result"
                result = line.split("RESULT:")[1].strip()
            elif "CONFIDENCE:" in line:
                try:
                    confidence_text = line.split("CONFIDENCE:")[1].strip()
                    # Extract numeric value if present
                    confidence_value = ""
                    for char in confidence_text:
                        if char.isdigit() or char == ".":
                            confidence_value += char
                        else:
                            break
                            
                    confidence = float(confidence_value) if confidence_value else 0.5
                    # Ensure value is between 0 and 1
                    confidence = max(0.0, min(1.0, confidence))
                except:
                    confidence = 0.5
            elif current_section == "situation":
                situation += " " + line.strip()
            elif current_section == "objective":
                objective += " " + line.strip()
            elif current_section == "actions":
                if line.strip():
                    actions.append(line.strip())
            elif current_section == "result":
                result += "\n" + line.strip()
                
        # If result is empty, use last part of text
        if not result and len(text) > 100:
            result = text.split("\n")[-5:]
            result = "\n".join(result)
            
        # Create the structured output
        return SOARCReasoning(
            situation=situation if situation else "Situation analysis not provided",
            objective=objective if objective else "Objective not clearly defined",
            actions=actions if actions else ["Direct response without specific actions"],
            result=result if result else text,
            confidence=confidence,
        )
        
    async def _execute_tool_from_action(self, action: str) -> Optional[str]:
        """
        Execute a tool based on action text.
        
        Args:
            action: Action text describing tool usage
            
        Returns:
            Tool execution result or None if no tool was executed
        """
        try:
            # Parse tool name and arguments from action text
            # Format: "Use tool: tool_name(arg1=value1, arg2=value2)"
            if "Use tool:" not in action:
                return None
                
            tool_call = action.split("Use tool:")[1].strip()
            if "(" not in tool_call or ")" not in tool_call:
                return None
                
            tool_name = tool_call.split("(")[0].strip()
            args_text = tool_call.split("(")[1].split(")")[0].strip()
            
            # Parse arguments
            args = {}
            for arg_pair in args_text.split(","):
                if "=" in arg_pair:
                    key, value = arg_pair.split("=", 1)
                    args[key.strip()] = value.strip().strip('"\'')
            
            # Execute tool
            result = await self.tool_executor.execute_tool(tool_name, args)
            return result
            
        except Exception as e:
            logger.exception(f"Error executing tool from action: {str(e)}")
            return f"Error executing tool: {str(e)}"
    
    def _format_rag_context(self, context_items: List[Dict[str, Any]]) -> str:
        """
        Format RAG context items for inclusion in prompt.
        
        Args:
            context_items: List of context items from RAG retriever
            
        Returns:
            Formatted context text
        """
        if not context_items:
            return "No additional context available."
            
        context_text = "RELEVANT CONTEXT:\n\n"
        for i, item in enumerate(context_items, 1):
            content = item.get("content", "")
            source = item.get("metadata", {}).get("source", "unknown source")
            context_text += f"[{i}] {content}\nSource: {source}\n\n"
            
        return context_text
        
    def _format_conversation_history(self, history: List[Dict[str, Any]]) -> str:
        """
        Format conversation history for inclusion in prompt.
        
        Args:
            history: List of conversation history items
            
        Returns:
            Formatted history text
        """
        if not history:
            return "No previous conversation history."
            
        history_text = ""
        for item in history:
            user_message = item.get("user_message", "")
            assistant_message = item.get("assistant_message", "")
            
            if user_message:
                history_text += f"User: {user_message}\n\n"
            if assistant_message:
                history_text += f"Assistant: {assistant_message}\n\n"
                
        return history_text

    async def cleanup(self) -> None:
        """Clean up resources used by the agent."""
        # No special cleanup needed for this agent
        pass