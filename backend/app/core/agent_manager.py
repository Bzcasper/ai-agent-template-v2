"""
Agent Manager responsible for loading, initializing, and managing agent instances.
"""
import os
import importlib.util
import json
import glob
from typing import Dict, List, Any, Optional, Type, Union
import asyncio
import logging
from datetime import datetime

from app.config import settings
from app.core.logging import get_logger
from app.core.storage import StorageManager
from app.core.agents.base import BaseAgent
from app.core.agents.soarc_agent import SOARCAgent
from app.schemas.agent import AgentDetail, AgentConfig

logger = get_logger(__name__)

class AgentManager:
    """
    Manages agent loading, configuration, and lifecycle.
    """
    def __init__(self, storage: StorageManager):
        """
        Initialize the AgentManager.
        
        Args:
            storage: StorageManager instance for agent configuration and data
        """
        self.storage = storage
        self.agents: Dict[str, BaseAgent] = {}
        self.agent_configs: Dict[str, AgentConfig] = {}
        self._agent_classes: Dict[str, Type[BaseAgent]] = {
            "soarc": SOARCAgent,
        }
        
    async def load_agents(self) -> List[str]:
        """
        Load all agents from the agents directory.
        
        Returns:
            List of agent IDs that were successfully loaded
        """
        loaded_agents = []
        agent_dirs = glob.glob(os.path.join(settings.AGENTS_DIR, "*"))
        
        for agent_dir in agent_dirs:
            if not os.path.isdir(agent_dir):
                continue
                
            # Check for definition.py file
            definition_path = os.path.join(agent_dir, "definition.py")
            config_path = os.path.join(agent_dir, "config.json")
            
            try:
                agent_id = os.path.basename(agent_dir)
                
                # Load from config.json if available
                if os.path.exists(config_path):
                    with open(config_path, "r") as f:
                        config_data = json.load(f)
                    agent_config = AgentConfig.parse_obj(config_data)
                    
                # Load from definition.py if available
                elif os.path.exists(definition_path):
                    # Load module dynamically
                    spec = importlib.util.spec_from_file_location(
                        f"agent_{agent_id}", definition_path
                    )
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        spec.loader.exec_module(module)
                        
                        # Extract configuration from module variables
                        agent_config = AgentConfig(
                            id=getattr(module, "AGENT_ID", agent_id),
                            name=getattr(module, "AGENT_NAME", f"Agent {agent_id}"),
                            description=getattr(module, "AGENT_DESCRIPTION", ""),
                            type=getattr(module, "AGENT_TYPE", "soarc"),
                            system_prompt=getattr(module, "SYSTEM_PROMPT", ""),
                            tools=getattr(module, "TOOLS", []),
                            model=getattr(module, "MODEL", settings.DEFAULT_LLM_MODEL),
                            example_queries=getattr(module, "EXAMPLE_QUERIES", []),
                            metadata=getattr(module, "METADATA", {}),
                        )
                else:
                    logger.warning(f"No definition.py or config.json found for agent {agent_id}")
                    continue
                
                # Store config
                self.agent_configs[agent_id] = agent_config
                
                # Initialize agent
                await self._initialize_agent(agent_id, agent_config)
                loaded_agents.append(agent_id)
                
                logger.info(f"Successfully loaded agent: {agent_id}")
                
            except Exception as e:
                logger.error(f"Error loading agent {os.path.basename(agent_dir)}: {str(e)}")
                continue
                
        return loaded_agents
        
    async def _initialize_agent(self, agent_id: str, config: AgentConfig) -> None:
        """
        Initialize an agent from its configuration.
        
        Args:
            agent_id: Unique ID for the agent
            config: Agent configuration
        """
        # Get the appropriate agent class based on type
        agent_class = self._agent_classes.get(config.type)
        if not agent_class:
            raise ValueError(f"Unknown agent type: {config.type}")
            
        # Initialize agent
        agent = agent_class(
            agent_id=agent_id,
            name=config.name,
            description=config.description,
            system_prompt=config.system_prompt,
            tools=config.tools,
            model=config.model,
            storage=self.storage,
            metadata=config.metadata,
        )
        
        # Store agent instance
        self.agents[agent_id] = agent
        
    async def get_agent(self, agent_id: str) -> Optional[BaseAgent]:
        """
        Get an agent instance by ID.
        
        Args:
            agent_id: ID of the agent to retrieve
            
        Returns:
            BaseAgent instance if found, None otherwise
        """
        # Check if agent is already loaded
        if agent_id in self.agents:
            return self.agents[agent_id]
            
        # Try to load agent from storage
        if agent_id not in self.agent_configs:
            config = await self.storage.get_agent_config(agent_id)
            if not config:
                # Not found
                return None
                
            self.agent_configs[agent_id] = config
            
        # Initialize the agent
        await self._initialize_agent(agent_id, self.agent_configs[agent_id])
        return self.agents.get(agent_id)
        
    async def list_agents(self) -> List[AgentDetail]:
        """
        Get a list of all available agents.
        
        Returns:
            List of agent details
        """
        # Ensure agents are loaded
        if not self.agents:
            await self.load_agents()
            
        agent_details = []
        for agent_id, config in self.agent_configs.items():
            agent_details.append(
                AgentDetail(
                    id=agent_id,
                    name=config.name,
                    description=config.description,
                    type=config.type,
                    capabilities=[tool.get("name") for tool in config.tools],
                    example_queries=config.example_queries,
                    metadata=config.metadata,
                )
            )
            
        return agent_details
        
    async def get_agent_detail(self, agent_id: str) -> Optional[AgentDetail]:
        """
        Get detailed information about an agent.
        
        Args:
            agent_id: ID of the agent
            
        Returns:
            AgentDetail if found, None otherwise
        """
        # Ensure agent is loaded
        agent = await self.get_agent(agent_id)
        if not agent:
            return None
            
        config = self.agent_configs[agent_id]
        return AgentDetail(
            id=agent_id,
            name=config.name,
            description=config.description,
            type=config.type,
            capabilities=[tool.get("name") for tool in config.tools],
            example_queries=config.example_queries,
            metadata=config.metadata,
        )
        
    async def health_check(self) -> Dict[str, Any]:
        """
        Run health check on agent system.
        
        Returns:
            Health status information
        """
        # Load agents
        try:
            agent_ids = await self.load_agents()
            return {
                "status": "healthy",
                "loaded_agents": len(agent_ids),
                "agent_ids": agent_ids,
            }
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                "status": "unhealthy",
                "error": str(e),
            }
            
    async def shutdown(self) -> None:
        """
        Perform cleanup operations when shutting down.
        """
        logger.info("Shutting down AgentManager")
        # Clean up agent resources
        for agent_id, agent in self.agents.items():
            try:
                await agent.cleanup()
            except Exception as e:
                logger.error(f"Error cleaning up agent {agent_id}: {str(e)}")