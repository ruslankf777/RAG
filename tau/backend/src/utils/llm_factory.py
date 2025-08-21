"""
LLM Factory for TAU RAG System
Simplified factory for creating LLM instances based on MongoDB configuration
Supports OpenAI, Anthropic, and Google Gemini
"""

import os
import logging
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# LangChain imports
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


def get_config_service():
    """Get ConfigService instance with error handling."""
    try:
        from services.config_service import get_config_service as _get_config_service
        return _get_config_service()
    except ImportError:
        logger.error("ConfigService not available")
        return None



def create_llm(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.0,
    max_tokens: Optional[int] = None,
    **kwargs
) -> Any:
    """
    Create a generic LLM instance with specified provider and model
    
    Args:
        provider: LLM provider ("anthropic", "openai", "google") - uses MongoDB config if not specified
        model: Model name to use - uses MongoDB config if not specified
        temperature: Temperature for the model (default: 0.0)
        max_tokens: Maximum tokens for response
        **kwargs: Additional arguments passed to the LLM constructor
        
    Returns:
        LangChain ChatModel instance
        
    Raises:
        ValueError: If provider is unsupported or configuration is invalid
    """
    # If provider and model not specified, get from MongoDB config
    if not provider or not model:
        config_service = get_config_service()
        if config_service:
            try:
                contextual_settings = config_service.get_contextual_settings()
                if not provider:
                    provider = contextual_settings.llm_provider
                if not model:
                    model = contextual_settings.context_generation_model
            except Exception as e:
                logger.warning(f"Failed to get provider/model from MongoDB: {e}")
        
        # Fallback defaults if MongoDB config fails
        if not provider:
            provider = "openai"
        if not model:
            model = "gpt-4o"
    
    provider = provider.lower()
    
    logger.info(f"Creating LLM: {provider} with model {model}")
    
    if provider == "anthropic":
        llm_kwargs = {
            "model": model,
            "temperature": temperature,
            **kwargs
        }
        if max_tokens:
            llm_kwargs["max_tokens"] = max_tokens
        return ChatAnthropic(**llm_kwargs)
    
    elif provider == "openai":
        llm_kwargs = {
            "model": model,
            "temperature": temperature,
            **kwargs
        }
        if max_tokens:
            llm_kwargs["max_tokens"] = max_tokens
        return ChatOpenAI(**llm_kwargs)
    
    elif provider == "google":
        llm_kwargs = {
            "model": model,
            "temperature": temperature,
            **kwargs
        }
        if max_tokens:
            llm_kwargs["max_output_tokens"] = max_tokens
        return ChatGoogleGenerativeAI(**llm_kwargs)
    
    else:
        raise ValueError(f"Unsupported provider: {provider}")



# Convenience function for backward compatibility
def create_chat_llm(model: Optional[str] = None, temperature: float = 0, **kwargs) -> Any:
    """
    Backward compatibility function - creates an LLM with chat interface
    Uses MongoDB configuration for provider and model if not specified
    """
    return create_llm(model=model, temperature=temperature, **kwargs) 