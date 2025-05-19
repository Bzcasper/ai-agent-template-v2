"""
Tool executor for handling agent tool calls.
"""

import os
import importlib
import inspect
import json
import asyncio
from typing import Dict, List, Any, Optional, Callable, Union
import logging

from app.core.logging import get_logger

logger = get_logger(__name__)

class ToolExecutor:
    """
    Manages tool registration and execution for agents.
    """
    
    def __init__(self):
        """Initialize tool executor."""
        self.tools: Dict[str, Dict[str, Any]] = {}
        self.tool_functions: Dict[str, Callable] = {}
        
    def register_tool(self, tool_spec: Dict[str, Any]) -> None:
        """
        Register a tool with the executor.
        
        Args:
            tool_spec: Tool specification including name, description, and parameters
        """
        try:
            tool_name = tool_spec.get("name")
            if not tool_name:
                logger.error("Tool specification missing name")
                return
            
            # Store tool specification
            self.tools[tool_name] = tool_spec
            
            # Try to load implementation
            self._load_tool_implementation(tool_name)
            
            logger.info(f"Registered tool: {tool_name}")
        except Exception as e:
            logger.exception(f"Error registering tool: {str(e)}")
            
    def _load_tool_implementation(self, tool_name: str) -> None:
        """
        Load the implementation for a tool.
        
        Args:
            tool_name: Name of the tool to load
        """
        try:
            # Check for built-in tools first
            tool_function = getattr(self, f"_tool_{tool_name}", None)
            
            if tool_function:
                self.tool_functions[tool_name] = tool_function
                return
                
            # Try to load from tools directory
            tool_module_path = f"app.core.tools.implementations.{tool_name}"
            try:
                tool_module = importlib.import_module(tool_module_path)
                # Look for execute function
                if hasattr(tool_module, "execute"):
                    self.tool_functions[tool_name] = tool_module.execute
                    logger.info(f"Loaded tool implementation from module: {tool_name}")
                else:
                    logger.warning(f"Tool module {tool_name} has no execute function")
            except ImportError:
                logger.info(f"No module implementation found for tool: {tool_name}")
                
        except Exception as e:
            logger.exception(f"Error loading tool implementation: {str(e)}")
    
    async def execute_tool(
        self, 
        tool_name: str, 
        parameters: Dict[str, Any]
    ) -> Any:
        """
        Execute a tool with the given parameters.
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters for the tool
            
        Returns:
            Tool execution result
        """
        try:
            # Validate tool exists
            if tool_name not in self.tools:
                return f"Error: Tool '{tool_name}' not found"
                
            # Validate parameters match tool spec
            validated_params = self._validate_parameters(tool_name, parameters)
            if "error" in validated_params:
                return f"Error: {validated_params['error']}"
                
            # Get tool function
            tool_function = self.tool_functions.get(tool_name)
            if not tool_function:
                return f"Error: No implementation found for tool '{tool_name}'"
                
            # Execute the tool
            is_async = inspect.iscoroutinefunction(tool_function)
            if is_async:
                result = await tool_function(**validated_params)
            else:
                result = await asyncio.to_thread(tool_function, **validated_params)
                
            # Format result if it's a dict
            if isinstance(result, dict):
                return json.dumps(result, indent=2)
                
            return result
            
        except Exception as e:
            logger.exception(f"Error executing tool {tool_name}: {str(e)}")
            return f"Error executing tool {tool_name}: {str(e)}"
            
    def _validate_parameters(
        self, 
        tool_name: str, 
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate parameters against tool specification.
        
        Args:
            tool_name: Name of the tool
            parameters: Parameters to validate
            
        Returns:
            Validated parameters or error
        """
        tool_spec = self.tools.get(tool_name, {})
        param_specs = tool_spec.get("parameters", {})
        
        validated = {}
        
        # Check for missing required parameters
        for param_name, param_spec in param_specs.items():
            if param_name not in parameters:
                # Check if required
                if not param_spec.get("optional", False) and "default" not in param_spec:
                    return {"error": f"Missing required parameter: {param_name}"}
                
                # Use default if available
                if "default" in param_spec:
                    validated[param_name] = param_spec["default"]
            else:
                # Parameter was provided, do type checking
                param_value = parameters[param_name]
                param_type = param_spec.get("type", "string")
                
                # Basic type checking
                if param_type == "string" and not isinstance(param_value, str):
                    return {"error": f"Parameter {param_name} must be a string"}
                elif param_type == "integer" and not isinstance(param_value, int):
                    # Try to convert to int
                    try:
                        validated[param_name] = int(param_value)
                    except:
                        return {"error": f"Parameter {param_name} must be an integer"}
                elif param_type == "number" and not isinstance(param_value, (int, float)):
                    # Try to convert to float
                    try:
                        validated[param_name] = float(param_value)
                    except:
                        return {"error": f"Parameter {param_name} must be a number"}
                elif param_type == "boolean" and not isinstance(param_value, bool):
                    # Try to convert to bool
                    if param_value.lower() in ["true", "yes", "1"]:
                        validated[param_name] = True
                    elif param_value.lower() in ["false", "no", "0"]:
                        validated[param_name] = False
                    else:
                        return {"error": f"Parameter {param_name} must be a boolean"}
                elif param_type == "array" and not isinstance(param_value, list):
                    # Try to parse JSON if string
                    if isinstance(param_value, str):
                        try:
                            validated[param_name] = json.loads(param_value)
                            if not isinstance(validated[param_name], list):
                                return {"error": f"Parameter {param_name} must be an array"}
                        except:
                            return {"error": f"Parameter {param_name} must be a valid array"}
                    else:
                        return {"error": f"Parameter {param_name} must be an array"}
                elif param_type == "object" and not isinstance(param_value, dict):
                    # Try to parse JSON if string
                    if isinstance(param_value, str):
                        try:
                            validated[param_name] = json.loads(param_value)
                            if not isinstance(validated[param_name], dict):
                                return {"error": f"Parameter {param_name} must be an object"}
                        except:
                            return {"error": f"Parameter {param_name} must be a valid object"}
                    else:
                        return {"error": f"Parameter {param_name} must be an object"}
                else:
                    # Type is valid or unknown, use as-is
                    validated[param_name] = param_value
        
        # Add any extra parameters not in the spec
        for param_name, param_value in parameters.items():
            if param_name not in validated:
                validated[param_name] = param_value
                
        return validated
        
    # Built-in tool implementations
    
    async def _tool_search_web(self, query: str, num_results: int = 5) -> str:
        """
        Built-in tool for searching the web.
        
        Args:
            query: Search query
            num_results: Number of results to return
            
        Returns:
            Search results as text
        """
        try:
            # Mock implementation - would be replaced with actual search API
            return f"Web search results for '{query}':\n\n" + "\n".join([
                f"{i+1}. Example search result {i+1} for query '{query}'"
                for i in range(min(num_results, 10))
            ])
        except Exception as e:
            logger.exception(f"Error in search_web tool: {str(e)}")
            return f"Error searching web: {str(e)}"
            
    async def _tool_summarize_text(self, text: str, max_length: int = 200) -> str:
        """
        Built-in tool for text summarization.
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary in words
            
        Returns:
            Summarized text
        """
        try:
            # Mock implementation - would be replaced with actual summarization
            words = text.split()
            if len(words) <= max_length:
                return f"Summary (original text was already concise):\n\n{text}"
                
            summary = " ".join(words[:max_length]) + "..."
            return f"Summary of {len(words)} words:\n\n{summary}"
        except Exception as e:
            logger.exception(f"Error in summarize_text tool: {str(e)}")
            return f"Error summarizing text: {str(e)}"