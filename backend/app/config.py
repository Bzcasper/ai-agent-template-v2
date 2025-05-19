"""
Configuration settings for the application.
"""
import os
from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API settings
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    
    # CORS settings
    CORS_ORIGINS: List[str] = os.getenv("CORS_ORIGINS", "*").split(",")
    
    # Logging settings
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: Optional[str] = os.getenv("LOG_FILE")
    
    # API keys
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    
    # Vector database (Weaviate) settings
    WEAVIATE_URL: str = os.getenv("WEAVIATE_URL", "http://weaviate:8080")
    
    # Redis settings
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    
    # Supabase settings
    SUPABASE_URL: Optional[str] = os.getenv("SUPABASE_URL")
    SUPABASE_KEY: Optional[str] = os.getenv("SUPABASE_KEY")
    
    # Modal settings
    MODAL_TOKEN_ID: Optional[str] = os.getenv("MODAL_TOKEN_ID")
    MODAL_TOKEN_SECRET: Optional[str] = os.getenv("MODAL_TOKEN_SECRET")
    
    # Default model settings
    DEFAULT_LLM_MODEL: str = os.getenv("DEFAULT_LLM_MODEL", "gpt-4-turbo-preview")
    DEFAULT_EMBEDDING_MODEL: str = os.getenv("DEFAULT_EMBEDDING_MODEL", "text-embedding-3-small")
    
    # LLM request settings
    LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    
    # Agent settings
    AGENTS_DIR: str = os.getenv("AGENTS_DIR", "agents")
    DEFAULT_AGENT_ID: str = os.getenv("DEFAULT_AGENT_ID", "research-agent")
    ENABLE_AGENT_CACHING: bool = os.getenv("ENABLE_AGENT_CACHING", "True").lower() == "true"
    CACHE_TTL_SECONDS: int = int(os.getenv("CACHE_TTL_SECONDS", "3600"))
    
    # Memory settings
    MEMORY_RETENTION_DAYS: int = int(os.getenv("MEMORY_RETENTION_DAYS", "30"))
    MEMORY_MAX_TOKENS: int = int(os.getenv("MEMORY_MAX_TOKENS", "2000"))
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

    def get_llm_settings(self, model_name: Optional[str] = None) -> Dict[str, Any]:
        """Get appropriate settings for specific LLM model."""
        model = model_name or self.DEFAULT_LLM_MODEL
        
        base_settings = {
            "max_tokens": self.LLM_MAX_TOKENS,
            "temperature": self.LLM_TEMPERATURE,
        }
        
        # Add model-specific settings
        if "gpt" in model:
            return {
                **base_settings,
                "model": model,
                "api_key": self.OPENAI_API_KEY,
            }
        elif "claude" in model:
            return {
                **base_settings,
                "model": model,
                "api_key": self.ANTHROPIC_API_KEY,
            }
        elif "gemini" in model:
            return {
                **base_settings,
                "model": model,
                "api_key": self.GOOGLE_API_KEY,
            }
        else:
            # Default to OpenAI if model provider can't be determined
            return {
                **base_settings,
                "model": model,
                "api_key": self.OPENAI_API_KEY,
            }
            
    def validate_required_settings(self) -> List[str]:
        """
        Validate that all required settings are present.
        Returns a list of missing required settings.
        """
        required_settings = [
            "OPENAI_API_KEY",  # At minimum we need one LLM provider
        ]
        
        missing = []
        for setting in required_settings:
            if not getattr(self, setting, None):
                missing.append(setting)
                
        return missing


# Create settings instance
settings = Settings()