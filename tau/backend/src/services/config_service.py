"""
Configuration Service for TAU RAG System
Manages system configuration stored in MongoDB with environment variable fallbacks for API keys only.
Provides runtime configuration updates, validation, and integration management.
"""

import os
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure


# Load environment variables from .env file (for API keys only)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Using system environment variables only.")


@dataclass
class SystemSettings:
    """System-level configuration settings."""
    max_file_size_mb: int = 100
    supported_file_types: List[str] = field(default_factory=lambda: [
        ".txt", ".csv", ".md", ".markdown", ".rst"
        # ".pdf", ".docx"  # TODO: Add support for these file types
    ])
    chunk_size: int = 1000
    chunk_overlap: int = 200
    vector_dimension: int = 1536
    max_concurrent_indexing: int = 2
    retention_days: int = 90
    max_documents_per_batch: int = 1000
    enable_duplicate_detection: bool = True
    enable_file_validation: bool = True
    upload_dir: str = "./data/uploads"


@dataclass
class ContextualSettings:
    """Contextual RAG configuration settings."""
    enabled: bool = True
    context_window_size: int = 5
    similarity_threshold: float = 0.7
    max_context_length: int = 2000
    enable_contextual_search: bool = True
    context_generation_timeout: int = 300
    max_contexts_per_document: int = 10
    enable_reranking: bool = False
    reranking_method: str = "embedding"
    reranking_top_k: int = 10
    parallel_threads: int = 5
    context_generation_model: str = "gpt-4.1-mini"
    llm_provider: str = "openai"
    
@dataclass
class DatabaseSettings:
    """Database connection and configuration settings."""
    connection_string: str = ""  # Will be set from MongoDB config
    max_connections: int = 10
    timeout_seconds: int = 30
    enable_connection_pooling: bool = True
    max_pool_size: int = 50
    min_pool_size: int = 5
    max_idle_time_ms: int = 30000


@dataclass
class DocumentTrackingSettings:
    """Document tracking and management settings."""
    enable_document_registry: bool = True
    enable_audit_trail: bool = True
    enable_soft_delete: bool = True
    enable_versioning: bool = False
    max_versions_per_document: int = 5
    enable_automatic_cleanup: bool = True
    cleanup_interval_hours: int = 24
    enable_storage_optimization: bool = True
    orphaned_vector_cleanup_days: int = 30


@dataclass
class SecuritySettings:
    """Security and authentication settings."""
    enable_authentication: bool = True
    enable_authorization: bool = True
    session_timeout_minutes: int = 60
    max_login_attempts: int = 5
    password_min_length: int = 8
    enable_api_rate_limiting: bool = True
    max_requests_per_minute: int = 100
    enable_cors: bool = True
    allowed_origins: List[str] = field(default_factory=lambda: ["http://localhost:3000", "http://localhost:3001"])


@dataclass
class LoggingSettings:
    """Logging configuration settings."""
    log_level: str = "INFO"
    enable_file_logging: bool = True
    enable_console_logging: bool = True
    log_file_path: str = "./logs/tau_rag.log"
    max_log_file_size_mb: int = 100
    max_log_files: int = 10
    enable_structured_logging: bool = True
    enable_performance_logging: bool = True


@dataclass
class APISettings:
    """API server configuration settings."""
    host: str = "0.0.0.0"
    port: int = 8000
    enable_swagger_ui: bool = True
    enable_reload: bool = True
    workers: int = 4
    enable_compression: bool = True
    max_request_size_mb: int = 100
    enable_request_logging: bool = True
    enable_response_caching: bool = True
    cache_ttl_seconds: int = 300


@dataclass
class VectorDatabaseSettings:
    """Vector database configuration settings."""
    persist_directory: str = "./data/chroma_db_contextual"
    collection_name: str = "tau_rag_documents"
    embedding_model: str = "text-embedding-ada-002"
    enable_metadata_filtering: bool = True
    enable_similarity_search: bool = True
    max_results: int = 20
    similarity_threshold: float = 0.7
    enable_hybrid_search: bool = True
    bm25_weight: float = 0.3
    vector_weight: float = 0.7


@dataclass
class LLMSettings:
    """LLM configuration settings."""
    provider: str = "openai"
    model: str = "gpt-4.1"
    temperature: float = 0.7
    max_tokens: int = 2000
    enable_streaming: bool = True
    enable_function_calling: bool = True
    max_retries: int = 3
    timeout_seconds: int = 60
    enable_fallback_models: bool = True
    fallback_models: List[str] = field(default_factory=lambda: ["gpt-4.1-mini", "claude-3-7-sonnet-latest"])


@dataclass
class MonitoringSettings:
    """Monitoring and metrics settings."""
    enable_health_checks: bool = True
    enable_metrics_collection: bool = True
    enable_performance_monitoring: bool = True
    metrics_retention_days: int = 30
    enable_alerting: bool = False
    alert_thresholds: Dict[str, Any] = field(default_factory=lambda: {
        "cpu_usage_percent": 80,
        "memory_usage_percent": 80,
        "disk_usage_percent": 90,
        "response_time_ms": 5000
    })
    enable_dashboard: bool = True
    dashboard_port: int = 8080


class ConfigService:
    """Comprehensive configuration service for managing system settings in MongoDB."""
    
    def __init__(self, connection_string: Optional[str] = None):
        # Base directory is the project root (RAG/) - used only for relative path resolution
        self.base_dir = Path(__file__).parent.parent.parent.parent.parent
        self.data_dir = self.base_dir / "data"
        self.mongo_database = os.getenv("MONGO_DATABASE")
        
        # Only use environment variable for MongoDB connection if explicitly provided
        # Otherwise, get it from environment variables MONGO_DB_CONFIG and MONGO_DATABASE
        if connection_string:
            self.connection_string = connection_string
        else:
            # Get MongoDB connection string from environment variables
            mongo_config = os.getenv("MONGO_DB_CONFIG")
            
            self.connection_string = f"{mongo_config}"
            
            if not mongo_config:
                raise ValueError("MONGO_DB_CONFIG environment variable is required. Please set it to your MongoDB connection string.")
            
            if not self.mongo_database:
                raise ValueError("MONGO_DATABASE environment variable is required. Please set it to your database name.")          
           
        
        self.client = None
        self.db = None
        self.config_collection = None
        self.cache = {}
        self.cache_timestamp = None
        self.cache_ttl = 300  # 5 minutes
        
        # Load main configuration from MongoDB only (no environment fallback for non-API keys)
        self.contextual_mode_enabled = self._get_contextual_setting("enabled", True)
        self.enable_reranking = self._get_contextual_setting("enable_reranking", False)
        
        # data_directory is now derived from vector_database_settings.persist_directory via property
        # This ensures consistency and avoids hardcoded defaults
    
    def _resolve_path(self, path: str) -> str:
        """
        Resolve relative paths to absolute paths based on project root.
        
        Args:
            path: Relative or absolute path string
            
        Returns:
            Absolute path string with proper separators
        """
        if not path:
            return path
            
        path_obj = Path(path)
        
        # If already absolute, return as-is with normalized separators
        if path_obj.is_absolute():
            return str(path_obj)
        
        # For relative paths starting with ./ or just relative
        if path.startswith('./'):
            # Remove ./ prefix and resolve from project root
            relative_part = path[2:]
            resolved_path = self.base_dir / relative_part
        else:
            # Plain relative path, resolve from project root
            resolved_path = self.base_dir / path
        
        # Return absolute path with proper separators
        result = str(resolved_path.resolve())
        print(f"[RESOLVE] Resolved path: {path} -> {result}")
        return result

    def _validate_path_exists(self, path: str, path_type: str = "directory") -> bool:
        """
        Validate that a resolved path exists.
        
        Args:
            path: Absolute path to validate
            path_type: "directory", "file", or "any"
            
        Returns:
            True if path exists and matches type, False otherwise
        """
        if not path:
            return False
            
        path_obj = Path(path)
        
        if path_type == "directory":
            return path_obj.exists() and path_obj.is_dir()
        elif path_type == "file":
            return path_obj.exists() and path_obj.is_file()
        else:  # "any"
            return path_obj.exists()
        
    def connect(self) -> bool:
        """Connect to MongoDB."""
        try:
            self.client = MongoClient(self.connection_string)
            # Test the connection
            self.client.admin.command('ping')
            self.db = self.client[self.mongo_database]
            self.config_collection = self.db.configs
            return True
        except ConnectionFailure:
            print("Failed to connect to MongoDB")
            return False
    
    def disconnect(self):
        """Disconnect from MongoDB."""
        if self.client:
            self.client.close()
    
    def _is_cache_valid(self) -> bool:
        """Check if the cached configuration is still valid."""
        if not self.cache_timestamp:
            return False
        
        elapsed = (datetime.now() - self.cache_timestamp).total_seconds()
        return elapsed < self.cache_ttl
    
    def _load_config_from_db(self, config_key: str) -> Optional[Dict[str, Any]]:
        """Load configuration from database."""
        try:
            if self.config_collection is None:
                return None
            
            config_doc = self.config_collection.find_one({"config_key": config_key})
            return config_doc
        except Exception as e:
            print(f"Error loading config {config_key}: {e}")
            return None
    
    def _update_cache(self, config_key: str, config_value: Dict[str, Any]):
        """Update the configuration cache."""
        self.cache[config_key] = config_value
        self.cache_timestamp = datetime.now()
    
    def get_config(self, config_key: str, use_cache: bool = True) -> Optional[Dict[str, Any]]:
        """Get configuration by key."""
        if use_cache and self._is_cache_valid() and config_key in self.cache:
            return self.cache[config_key]
        
        config_value = self._load_config_from_db(config_key)
        if config_value:
            self._update_cache(config_key, config_value)
        
        return config_value
    
    def update_config(self, config_key: str, config_value: Dict[str, Any]) -> bool:
        """Update configuration in database."""
        try:
            if self.config_collection is None:
                return False
            
            # Add timestamp
            config_value["updated_at"] = datetime.utcnow()
            
            result = self.config_collection.update_one(
                {"config_key": config_key},
                {"$set": config_value},
                upsert=True
            )
            
            # Invalidate cache for this config
            if config_key in self.cache:
                del self.cache[config_key]
            
            return result.modified_count > 0 or result.upserted_id is not None
        except Exception as e:
            print(f"Error updating config {config_key}: {e}")
            return False
    
    def _get_contextual_setting(self, key: str, default: Any) -> Any:
        """Get a specific contextual setting from any contextual integration with fallback to default."""
        try:
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # Get the first active contextual integration (no hardcoded names)
                integration = integrations_collection.find_one({
                    "type": "contextual",
                    "active": True
                })
                
                if integration and integration.get("config"):
                    config = integration["config"]
                    # Map common contextual setting keys to integration config keys
                    key_mapping = {
                        "enabled": "enable_contextual_search",
                        "context_window_size": "context_window_size",
                        "similarity_threshold": "similarity_threshold",
                        "max_context_length": "max_context_length",
                        "enable_contextual_search": "enable_contextual_search",
                        "context_generation_timeout": "context_generation_timeout",
                        "max_contexts_per_document": "max_contexts_per_document",
                        "enable_reranking": "enable_reranking",
                        "reranking_method": "reranking_method",
                        "reranking_top_k": "reranking_top_k",
                        "parallel_threads": "parallel_threads",
                        "context_generation_model": "context_generation_model",
                        "llm_provider": "llm_provider"
                    }
                    
                    integration_key = key_mapping.get(key, key)
                    return config.get(integration_key, default)
        except Exception as e:
            print(f"Warning: Failed to get contextual setting '{key}' from integration: {e}")
        
        return default
    
    def _get_system_setting(self, key: str, default: Any) -> Any:
        """Get system setting from MongoDB only."""
        try:
            system_config = self.get_config("system_settings")
            if system_config and system_config.get("data"):
                return system_config["data"].get(key, default)
        except Exception as e:
            print(f"Warning: Failed to get system setting {key} from MongoDB: {e}")
        
        return default
    
    def get_system_settings(self) -> SystemSettings:
        """Get system settings."""
        config = self.get_config("system_settings")
        if config and config.get("data"):
            # Filter data to only include SystemSettings fields
            system_fields = {k: v for k, v in config["data"].items() 
                           if k in SystemSettings.__dataclass_fields__}
            return SystemSettings(**system_fields)
        return SystemSettings()
    
    def get_contextual_settings(self) -> ContextualSettings:
        """Get contextual settings from any contextual integration (no longer uses old configs collection)."""
        try:
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # Get the first active contextual integration (no hardcoded names)
                integration = integrations_collection.find_one({
                    "type": "contextual",
                    "active": True
                })
                
                if integration and integration.get("config"):
                    config = integration["config"]
                    # Map integration config to ContextualSettings fields
                    contextual_fields = {
                        "enabled": config.get("enable_contextual_search", True),
                        "context_window_size": config.get("context_window_size", 5),
                        "similarity_threshold": config.get("similarity_threshold", 0.7),
                        "max_context_length": config.get("max_context_length", 2000),
                        "enable_contextual_search": config.get("enable_contextual_search", True),
                        "context_generation_timeout": config.get("context_generation_timeout", 300),
                        "max_contexts_per_document": config.get("max_contexts_per_document", 10),
                        "enable_reranking": config.get("enable_reranking", False),
                        "reranking_method": config.get("reranking_method", "embedding"),
                        "reranking_top_k": config.get("reranking_top_k", 10),
                        "parallel_threads": config.get("parallel_threads", 5),
                        "context_generation_model": config.get("context_generation_model", "gpt-4.1-mini"),
                        "llm_provider": config.get("llm_provider", "openai")
                    }
                    return ContextualSettings(**contextual_fields)
        except Exception as e:
            print(f"Warning: Failed to get contextual settings from integration: {e}")
        
        return ContextualSettings()
    
    def get_database_settings(self) -> List[DatabaseSettings]:
        """Get database settings from all active SQL integrations (no longer uses old configs collection)."""
        database_settings = []
        
        try:
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # Get all active SQL integrations (no hardcoded names)
                integrations = integrations_collection.find({
                    "type": "sql",
                    "active": True
                })
                
                for integration in integrations:
                    if integration.get("config"):
                        config = integration["config"]
                        # Map integration config to DatabaseSettings fields
                        database_fields = {
                            "connection_string": integration.get("connection_string", ""),
                            "max_connections": config.get("max_connections", 10),
                            "timeout_seconds": config.get("timeout_seconds", 30),
                            "enable_connection_pooling": config.get("enable_connection_pooling", True),
                            "max_pool_size": config.get("max_pool_size", 50),
                            "min_pool_size": config.get("min_pool_size", 5),
                            "max_idle_time_ms": config.get("max_idle_time_ms", 30000)
                        }
                        database_settings.append(DatabaseSettings(**database_fields))
        except Exception as e:
            print(f"Warning: Failed to get database settings from integrations: {e}")
        
        # Return empty list if no integrations found
        return database_settings
    
    def get_first_database_settings(self) -> Optional[DatabaseSettings]:
        """Get the first database settings for backward compatibility."""
        database_settings = self.get_database_settings()
        return database_settings[0] if database_settings else None
    
    def get_document_tracking_settings(self) -> DocumentTrackingSettings:
        """Get document tracking settings."""
        config = self.get_config("document_tracking_settings")
        if config and config.get("data"):
            return DocumentTrackingSettings(**config["data"])
        return DocumentTrackingSettings()
    
    def get_security_settings(self) -> SecuritySettings:
        """Get security settings."""
        config = self.get_config("security_settings")
        if config and config.get("data"):
            return SecuritySettings(**config["data"])
        return SecuritySettings()
    
    def get_logging_settings(self) -> LoggingSettings:
        """Get logging settings."""
        config = self.get_config("logging_settings")
        if config and config.get("data"):
            return LoggingSettings(**config["data"])
        return LoggingSettings()
    
    def get_api_settings(self) -> APISettings:
        """Get API settings."""
        config = self.get_config("api_settings")
        if config and config.get("data"):
            return APISettings(**config["data"])
        return APISettings()
    
    def get_vector_database_settings(self) -> VectorDatabaseSettings:
        """Get vector database settings from any contextual integration (no longer uses old configs collection)."""
        try:
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # Get the first active contextual integration (no hardcoded names)
                integration = integrations_collection.find_one({
                    "type": "contextual",
                    "active": True
                })
                
                if integration and integration.get("config"):
                    config = integration["config"]
                    
                    # Resolve persist_directory to absolute path
                    persist_directory = self._resolve_path(config.get("chroma_db", "./data/chroma_db_contextual"))
                    
                    # Map integration config to VectorDatabaseSettings fields
                    vector_fields = {
                        "persist_directory": persist_directory,  # Now absolute path
                        "collection_name": config.get("collection_name", "tau_rag_documents"),
                        "embedding_model": config.get("embedding_model", "text-embedding-ada-002"),
                        "enable_metadata_filtering": config.get("enable_metadata_filtering", True),
                        "enable_similarity_search": config.get("enable_similarity_search", True),
                        "max_results": config.get("max_results", 20),
                        "similarity_threshold": config.get("similarity_threshold", 0.7),
                        "enable_hybrid_search": config.get("enable_hybrid_search", True),
                        "bm25_weight": config.get("bm25_weight", 0.3),
                        "vector_weight": config.get("vector_weight", 0.7)
                    }
                    return VectorDatabaseSettings(**vector_fields)
        except Exception as e:
            print(f"Warning: Failed to get vector database settings from integration: {e}")
        
        return VectorDatabaseSettings()
    
    def get_llm_settings(self) -> LLMSettings:
        """Get LLM settings."""
        config = self.get_config("llm_settings")
        if config and config.get("data"):
            return LLMSettings(**config["data"])
        return LLMSettings()
    
    def get_monitoring_settings(self) -> MonitoringSettings:
        """Get monitoring settings."""
        config = self.get_config("monitoring_settings")
        if config and config.get("data"):
            return MonitoringSettings(**config["data"])
        return MonitoringSettings()
    
    def list_all_configs(self) -> List[str]:
        """List all configuration keys."""
        try:
            if self.config_collection is None:
                return []
            
            configs = self.config_collection.find({}, {"config_key": 1})
            return [config["config_key"] for config in configs]
        except Exception as e:
            print(f"Error listing configs: {e}")
            return []
    
    def validate_config(self, config_key: str, config_value: Dict[str, Any]) -> bool:
        """Validate configuration value."""
        # Basic validation - can be extended
        required_fields = ["config_key", "config_type", "data"]
        return all(field in config_value for field in required_fields)
    
    def reset_to_defaults(self) -> bool:
        """Reset configuration to defaults."""
        try:
            if self.config_collection is None:
                return False
            
            # Clear all configs
            self.config_collection.delete_many({})
            
            # Clear cache
            self.cache.clear()
            self.cache_timestamp = None
            
            print("Configuration reset to defaults")
            return True
        except Exception as e:
            print(f"Error resetting configs: {e}")
            return False
    
    def get_api_key(self, key_name: str) -> Optional[str]:
        """
        Get API key from MongoDB or environment fallback.
        This is the ONLY method that should use environment variables.
        All other configuration should come from MongoDB.
        """
        try:
            # Try MongoDB first
            api_keys_config = self.get_config("api_keys")
            if api_keys_config and api_keys_config.get("data", {}).get(key_name):
                stored_key = api_keys_config["data"][key_name]
                if stored_key:  # If key exists in MongoDB
                    return stored_key
            
            # Fallback to environment variable (ONLY for API keys)
            return os.getenv(key_name)
            
        except Exception as e:
            print(f"⚠️  Error retrieving API key {key_name}: {e}")
            return os.getenv(key_name)  # Fallback to environment
    
    def set_api_key(self, key_name: str, key_value: str) -> bool:
        """
        Set API key in MongoDB.
        """
        try:
            api_keys_config = self.get_config("api_keys")
            if not api_keys_config:
                # Create new api_keys config if it doesn't exist
                api_keys_config = {
                    "config_key": "api_keys",
                    "config_type": "security",
                    "data": {},
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                    "version": "1.0",
                    "encrypted": False
                }
            
            # Update the key
            api_keys_config["data"][key_name] = key_value
            api_keys_config["updated_at"] = datetime.utcnow()
            
            return self.update_config("api_keys", api_keys_config)
            
        except Exception as e:
            print(f"Error setting API key {key_name}: {e}")
            return False
    
    def _get_current_timestamp(self):
        """Get current timestamp for database operations."""
        return datetime.utcnow()
    
    # Integration-specific methods (from config.py    
    @property
    def upload_dir(self) -> str:
        """Get the upload directory path derived from data directory"""
        return str(Path(self.data_directory) / "uploads")
    
    @property
    def persist_directory(self) -> str:
        """Get the persist directory path for contextual RAG"""
        # Get from MongoDB configuration
        vector_settings = self.get_vector_database_settings()
        return self._resolve_path(vector_settings.persist_directory)
    
    @property
    def parent_persist_directory(self) -> str:
        """Get the parent persist directory path for contextual RAG"""
        # Get from MongoDB configuration and append _parent
        vector_settings = self.get_vector_database_settings()
        parent_path = vector_settings.persist_directory.replace("chroma_db_contextual", "chroma_db_contextual_parent")
        return self._resolve_path(parent_path)
    
    def _resolve_path(self, path_str: str) -> str:
        """Resolve path relative to project root if it's a relative path"""
        if path_str.startswith('./') or path_str.startswith('../'):
            # Convert relative path to absolute based on project root
            resolved_path = str(self.base_dir / path_str)
            print(f"[RESOLVE] Resolved path: {path_str} -> {resolved_path}")
            return resolved_path
        return path_str
    
    def get_retriever_config(self) -> Dict[str, Any]:
        """Get retriever configuration from MongoDB only."""
        try:
            retriever_config = self.get_config("retriever_config")
            if retriever_config and retriever_config.get("data"):
                return retriever_config["data"]
        except Exception as e:
            print(f"Warning: Failed to get retriever config from MongoDB: {e}")
        
        # Fallback to hardcoded defaults (not environment variables)
        return {
            "chroma": {
                "search_type": "mmr",
                "k": 8,
                # Note: fetch_k removed for ChromaDB 1.0.x compatibility
                "lambda_mult": 0.7
            },
            "bm25": {
                "k": 8
            },
            "parent_doc": {
                "k": 6,
                "parent_chunk_size": 2000,
                "parent_chunk_overlap": 200,
                "child_chunk_size": 400,
                "child_chunk_overlap": 50
            },
            "ensemble_weights": [0.4, 0.3, 0.3]
        }
    
    def get_contextual_integration(self, name: str) -> Dict[str, Any]:
        """Get contextual integration configuration from MongoDB integrations collection or create default."""
        # Try to get from MongoDB integrations collection first
        try:
            # Ensure we're connected to MongoDB
            if not self.client:
                self.connect()
            
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # If name is provided, use it; otherwise get the first contextual integration
                if name:
                    integration = integrations_collection.find_one({
                        "name": name, 
                        "type": "contextual",
                        "active": True
                    })
                else:
                    integration = integrations_collection.find_one({
                        "type": "contextual",
                        "active": True
                    })
                
                if integration:
                    config = integration.get("config", {})
                    
                    # Resolve all paths to absolute paths
                    chroma_db_path = self._resolve_path(config.get("chroma_db", "./data/chroma_db_contextual"))
                    chroma_db_parent_path = self._resolve_path(config.get("chroma_db_parent", "./data/chroma_db_contextual_parent"))
                    bm25_path = self._resolve_path(config.get("bm25_path", "./data/chroma_db_contextual/bm25_contextual_documents.pkl"))
                    
                    # Validate critical paths exist
                    if not self._validate_path_exists(chroma_db_path, "directory"):
                        print(f"Warning: ChromaDB path does not exist: {chroma_db_path}")
                    
                    if not self._validate_path_exists(chroma_db_parent_path, "directory"):
                        print(f"Warning: ChromaDB parent path does not exist: {chroma_db_parent_path}")
                    
                    if not self._validate_path_exists(bm25_path, "file"):
                        print(f"Warning: BM25 file does not exist: {bm25_path}")
                    
                    # Convert MongoDB format to expected format with resolved paths
                    return {
                        "name": integration["name"],
                        "type": "contextual",
                        "connectionString": integration.get("connection_string", ""),
                        "use_contextual_mode": self.contextual_mode_enabled,
                        "tool_description": f"Search through {integration['name']} documents and knowledge base using contextual retrieval. Input is a topic or question to search for relevant information.",
                        "retriever_config": self.get_retriever_config(),
                        "config": {
                            # Use resolved absolute paths
                            "chroma_db": chroma_db_path,
                            "chroma_db_parent": chroma_db_parent_path, 
                            "bm25_path": bm25_path,
                            # Keep other config values as-is
                            "collection_name": config.get("collection_name", "contextual_documents"),
                            "embedding_model": config.get("embedding_model", "text-embedding-ada-002"),
                            "enable_metadata_filtering": config.get("enable_metadata_filtering", True),
                            "enable_similarity_search": config.get("enable_similarity_search", True),
                            "max_results": config.get("max_results", 20),
                            "similarity_threshold": config.get("similarity_threshold", 0.7),
                            "enable_hybrid_search": config.get("enable_hybrid_search", True),
                            "bm25_weight": config.get("bm25_weight", 0.3),
                            "vector_weight": config.get("vector_weight", 0.7),
                            "context_window_size": config.get("context_window_size", 5),
                            "max_context_length": config.get("max_context_length", 2000),
                            "enable_contextual_search": config.get("enable_contextual_search", True),
                            "context_generation_timeout": config.get("context_generation_timeout", 300),
                            "max_contexts_per_document": config.get("max_contexts_per_document", 10),
                            "enable_reranking": config.get("enable_reranking", False),
                            "reranking_method": config.get("reranking_method", "embedding"),
                            "reranking_top_k": config.get("reranking_top_k", 10),
                            "parallel_threads": config.get("parallel_threads", 5),
                            "context_generation_model": config.get("context_generation_model", "gpt-4o-mini"),  # Fixed model name
                            "llm_provider": config.get("llm_provider", "openai"),
                            "anthropic_model": config.get("anthropic_model", "claude-3-7-sonnet-latest"),
                            "openai_model": config.get("openai_model", "gpt-4o"),  # Fixed model name
                            "google_model": config.get("google_model", "gemini-1.5-pro")
                        },
                        # Legacy fields for backward compatibility
                        "chroma_db_contextual": chroma_db_path,
                        "chroma_db_contextual_parent": chroma_db_parent_path,
                        "bm25_contextual": bm25_path
                    }
        except Exception as e:
            print(f"Warning: Failed to get contextual integration from MongoDB: {e}")
        
        # Fallback to default paths
        default_paths = {
            "chroma_db_contextual": self.persist_directory,
            "chroma_db_contextual_parent": self.parent_persist_directory,
            "bm25_contextual": f"{self.persist_directory}/bm25_contextual_documents.pkl"
        }
        
        # Resolve paths
        resolved_paths = {
            key: self._resolve_path(path) for key, path in default_paths.items()
        }
        
        config = {
            "name": name,
            "type": "contextual",
            "connectionString": "",  # Not applicable for contextual
            "use_contextual_mode": self.contextual_mode_enabled,
            "tool_description": f"Search through {name} documents and knowledge base using contextual retrieval. Input is a topic or question to search for relevant information.",
            
            # Environment-based retriever configuration
            "retriever_config": self.get_retriever_config(),
            **resolved_paths
        }
        
        return config
    
    def get_sql_integration(self, name: str, connection_string: str) -> Dict[str, Any]:
        """Get SQL integration configuration from MongoDB integrations collection or create default."""
        # Try to get from MongoDB integrations collection first
        try:
            # Ensure we're connected to MongoDB
            if not self.client:
                self.connect()
            
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # If name is provided, use it; otherwise get the first SQL integration
                if name:
                    integration = integrations_collection.find_one({
                        "name": name, 
                        "type": "sql",
                        "active": True
                    })
                else:
                    integration = integrations_collection.find_one({
                        "type": "sql",
                        "active": True
                    })
                
                if integration:
                    return {
                        "name": integration["name"],
                        "type": "sql",
                        "connectionString": integration.get("connection_string", connection_string),
                        "tool_description": f"Query {integration['name']} SQL database for structured data. Input is a SQL query or natural language question.",
                        "retriever_config": self.get_retriever_config()
                    }
        except Exception as e:
            print(f"Warning: Failed to get SQL integration from MongoDB: {e}")
        
        # Fallback to default
        return {
            "name": name,
            "type": "sql",
            "connectionString": connection_string,
            "tool_description": f"Query {name} SQL database for structured data. Input is a SQL query or natural language question.",
            "retriever_config": self.get_retriever_config()
        }
    
    def get_mcp_integration(self, integration: Dict[str, Any]) -> Dict[str, Any]:
        """Get MCP integration by converting dictionary into mcp_server model and pulling integration name """
        mcp_config: Dict[str, Any] = integration.get("config", {})
        name = integration.get("name", "")
        return {
            "name": name,
            "type": "mcp",
            "connectionString": "",
            "tool_description": f"Interact with {name} MCP server for document retrieval. Input is a query or natural language question.",
            "config": mcp_config
        }
    

    def get_mongo_integration(self, name: str, connection_string: str) -> Dict[str, Any]:
        """Get MongoDB integration configuration from MongoDB integrations collection or create default."""
        # Try to get from MongoDB integrations collection first
        try:
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # If name is provided, use it; otherwise get the first MongoDB integration
                if name:
                    integration = integrations_collection.find_one({
                        "name": name, 
                        "type": "mongodb",
                        "active": True
                    })
                else:
                    integration = integrations_collection.find_one({
                        "type": "mongodb",
                        "active": True
                    })
                
                if integration:
                    return {
                        "name": integration["name"],
                        "type": "mongodb",
                        "connectionString": integration.get("connection_string", connection_string),
                        "tool_description": f"Query {integration['name']} MongoDB database for document data. Input is a query or natural language question.",
                        "retriever_config": self.get_retriever_config()
                    }
        except Exception as e:
            print(f"Warning: Failed to get MongoDB integration from MongoDB: {e}")
        
        # Fallback to default
        return {
            "name": name,
            "type": "mongodb",
            "connectionString": connection_string,
            "tool_description": f"Query {name} MongoDB database for document data. Input is a query or natural language question.",
            "retriever_config": self.get_retriever_config()
        }
    
    def get_all_integrations(self) -> List[Dict[str, Any]]:
        """Get all integrations from MongoDB integrations collection."""
        integrations = []
        
        # Try to get from MongoDB integrations collection first
        try:
            # Ensure we're connected to MongoDB
            if not self.client:
                self.connect()
            
            if self.client:
                db = self.client[self.mongo_database]
                integrations_collection = db.integrations
                
                # Get all active integrations
                mongo_integrations = list(integrations_collection.find({"active": True}))
                
                for integration in mongo_integrations:
                    if integration["type"] == "contextual":
                        integrations.append(self.get_contextual_integration(integration["name"]))
                    elif integration["type"] == "sql":
                        integrations.append(self.get_sql_integration(
                            integration["name"], 
                            integration.get("connection_string", "")
                        ))
                    elif integration["type"] == "mongodb":
                        integrations.append(self.get_mongo_integration(
                            integration["name"], 
                            integration.get("connection_string", "")
                        ))
                    elif integration["type"] == "mcp":
                        integrations.append(self.get_mcp_integration(integration)
                        )

                if integrations:
                    print(f"✅ Loaded {len(integrations)} integrations from MongoDB")
                    return integrations
                    
        except Exception as e:
            print(f"Warning: Failed to get integrations from MongoDB: {e}")
        
        # Fallback to defaults if MongoDB is not available
        print("⚠️  Using fallback integrations (MongoDB not available)")
        
        # Contextual Integration (get first available or create default)
        integrations.append(self.get_contextual_integration(""))
        
        # SQL Integration (get first available or create default)
        # Use absolute path to avoid path resolution issues
        db_path = os.path.abspath(os.path.join(self.base_dir, "data", "db", "test_data.db"))
        integrations.append(self.get_sql_integration(
            name="",
            connection_string=f"sqlite:///{db_path}"
        ))
        
        return integrations
    
    def get_database_configs(self) -> Dict[str, Any]:
        """
        Get available database configurations
        Simple implementation for now - can be expanded later
        """
        return {
            "sql_example": {
                "name": "SQL Database",
                "connection_string": "sqlite:///example.db",
                "database_name": "example",
                "config_type": "sql"
            },
            "mongodb_example": {
                "name": "MongoDB Database", 
                "connection_string": "mongodb://localhost:27017",
                "database_name": "example",
                "config_type": "mongodb"
            }
        }
    
    def get_integration_configs(self) -> Dict[str, Any]:
        """
        Get available integration configurations
        Uses the existing integration system
        """
        integrations = self.get_all_integrations()
        
        # Convert to API format
        result = {}
        for idx, integration in enumerate(integrations):
            result[f"integration_{idx}"] = {
                "name": integration.get("name", f"Integration {idx}"),
                "type": integration.get("type", "unknown"),
                "connection_string": integration.get("connectionString", ""),
                "description": integration.get("tool_description", "")
            }
        
        return result
    
    def validate_environment(self) -> bool:
        """Validate that required API keys are set in environment variables"""
        required_api_keys = [
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY"  # Required for contextual mode
        ]
        
        missing_keys = []
        for key in required_api_keys:
            if not os.getenv(key):
                missing_keys.append(key)
        
        if missing_keys:
            print(f"[WARNING] Warning: Missing API keys in environment variables: {missing_keys}")
            print("Please check your .env file.")
            print("Required for contextual RAG: OPENAI_API_KEY, ANTHROPIC_API_KEY")
            print("Note: Only API keys should be in .env file. All other configuration comes from MongoDB.")
        
        return len(missing_keys) == 0


# Global configuration service instance
_config_service = None


def get_config_service() -> ConfigService:
    """Get the global configuration service instance."""
    global _config_service
    if _config_service is None:
        _config_service = ConfigService()
    return _config_service


def initialize_config_service(connection_string: Optional[str] = None) -> ConfigService:
    """Initialize the configuration service with a custom connection string."""
    global _config_service
    _config_service = ConfigService(connection_string)
    return _config_service


# Convenience functions for backward compatibility
def get_integrations_config() -> List[Dict[str, Any]]:
    """
    Get integrations configuration from MongoDB only
    
    Returns:
        List of integration configurations
    """
    config_service = get_config_service()
    return config_service.get_all_integrations()


def get_database_configs():
    """
    Get available database configurations
    Simple implementation for now - can be expanded later
    """
    config_service = get_config_service()
    return config_service.get_database_configs()


def get_integration_configs():
    """
    Get available integration configurations
    Uses the existing integration system
    """
    config_service = get_config_service()
    return config_service.get_integration_configs()


def validate_environment():
    """Validate that required API keys are set in environment variables"""
    config_service = get_config_service()
    return config_service.validate_environment()


# Validate environment on import
validate_environment() 