# MongoDB Configuration Setup Guide

This guide explains how to set up your TAU RAG application with MongoDB-based configuration management.

## Why Use MongoDB for Configuration?

### Benefits of MongoDB Configuration:
- ✅ **Dynamic configuration** - Change settings without restart
- ✅ **User-specific settings** - Different configs per user/organization  
- ✅ **Validation and schema** - Ensure data integrity
- ✅ **Audit trail** - Track all configuration changes
- ✅ **Backup and recovery** - Proper database backup strategies
- ✅ **Scalability** - Handle multiple environments/tenants
- ✅ **Secure API key storage** - Store sensitive data in database
- ✅ **Unified configuration** - Single source of truth for all settings

### Problems with `.env` Files:
- ❌ No version control for configuration changes
- ❌ No validation - typos and invalid values aren't caught
- ❌ No runtime updates - requires restart to change settings
- ❌ No user-specific configs - all users share same settings
- ❌ Security risks - API keys in plain text files
- ❌ No audit trail - can't see who changed what when
- ❌ Scattered configuration - multiple files and approaches

## Setup Process

### Phase 1: Setup MongoDB

1. **Set MongoDB Connection String**:
```bash
# Add to your .env file
MONGO_DB_CONFIG=mongodb://localhost:27017/tau_rag
```

2. **Start MongoDB**:
```bash
cd tau/backend/database
docker-compose up -d mongodb
```

3. **Verify MongoDB is running**:
```bash
docker ps | grep mongodb
```

4. **Check presetup.js execution**:
```bash
# Check MongoDB logs to see if presetup.js ran
docker logs tau_mongodb | grep "TAU RAG database initialization"
```

### Phase 2: Verify Setup

1. **Run the verification script**:
```bash
cd tau/backend
python verify_setup.py
```

2. **Set API keys in environment variables**:
```bash
# Create or update your .env file
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
```

### Phase 3: Use in Your Application

1. **Replace environment variable usage**:
```python
# Old way (environment variables)
import os
api_key = os.getenv("OPENAI_API_KEY")

# New way (MongoDB for config, env for API keys)
from services.config_service import get_config_service
config = get_config_service()
api_key = config.get_api_key("openai_api_key")  # Gets from env or MongoDB
```

2. **Update configuration access**:
```python
# Old way
contextual_enabled = os.getenv("CONTEXTUAL_MODE_ENABLED", "false").lower() == "true"

# New way (MongoDB only)
contextual_settings = config.get_contextual_settings()
contextual_enabled = contextual_settings.enabled
```

## How presetup.js Works

### Database Initialization Flow:

1. **MongoDB Startup** → `presetup.js` runs automatically
2. **presetup.js** → Creates collections, indexes, and comprehensive configuration
3. **Application** → Uses MongoDB configuration with environment variable fallback for API keys only

### What presetup.js Does:
- ✅ Creates required collections (`configs`, `document_registry`, etc.)
- ✅ Sets up database indexes for performance
- ✅ Inserts comprehensive configuration data
- ✅ Tracks setup status
- ✅ Ensures database schema consistency

### What You Get:
- ✅ Complete system configuration in MongoDB
- ✅ Integration configurations ready to use
- ✅ Retriever settings optimized for RAG
- ✅ Contextual settings for enhanced retrieval
- ✅ API key storage (empty, ready to be set)
- ✅ Environment variable fallback for API keys only

## Configuration Structure

### MongoDB Collections

The setup creates the following configuration documents:

#### 1. Setup Status (`setup_status`)
```json
{
  "config_key": "setup_status",
  "config_type": "system",
  "data": {
    "initialized": true,
    "presetup_completed": true,
    "configuration_ready": true,
    "presetup_timestamp": "2024-01-01T00:00:00Z",
    "note": "Configuration loaded directly from presetup.js - no migration needed"
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0"
}
```

#### 2. System Settings (`system_settings`)
```json
{
  "config_key": "system_settings",
  "config_type": "system",
  "data": {
    "max_file_size_mb": 50,
    "supported_file_types": [
      ".txt", ".csv", ".md", ".markdown", ".rst"
      // ".pdf", ".docx"  // TODO: Add support for these file types
    ],
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "data_directory": "../../data",
    "host": "0.0.0.0",
    "port": 8000,
    "debug": false,
    "upload_dir": "./output"
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0"
}
```

#### 3. API Keys (`api_keys`) - Ready for Storage
```json
{
  "config_key": "api_keys",
  "config_type": "security",
  "data": {
    "openai_api_key": "",
    "anthropic_api_key": "",
    "google_api_key": "",
    "voyage_api_key": "",
    "cohere_api_key": "",
    "github_token": "",
    "langchain_api_key": ""
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0",
  "encrypted": false
}
```

#### 4. Integrations (`integrations`)
```json
{
  "config_key": "integrations",
  "config_type": "integrations",
  "data": {
    "integrations": [
      {
        "name": "DocumentSet",
        "type": "contextual",
        "connection_string": "",
        "config": {
          "chroma_db": "./data/chroma_db_contextual",
          "chroma_db_parent": "./data/chroma_db_contextual_parent",
          "bm25_path": "./data/chroma_db_contextual/bm25_contextual_documents.pkl"
        },
        "active": true
      },
      {
        "name": "TestData",
        "type": "sql",
        "connection_string": "sqlite:///./data/db/test_data.db",
        "config": {},
        "active": true
      }
    ]
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0"
}
```

#### 5. Retriever Configuration (`retriever_config`)
```json
{
  "config_key": "retriever_config",
  "config_type": "retrieval",
  "data": {
    "chroma": {
      "search_type": "mmr",
      "k": 8,
      // "fetch_k": 20,  // REMOVED: Not supported in ChromaDB 1.0.x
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
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0"
}
```

#### 6. Contextual Settings (`contextual_settings`)
```json
{
  "config_key": "contextual_settings",
  "config_type": "contextual",
  "data": {
    "enabled": true,
    "enable_reranking": false,
    "reranking_method": "embedding",
    "reranking_top_k": 10,
    "parallel_threads": 5,
                    "context_generation_model": "gpt-4o",
    "llm_provider": "anthropic",
    "anthropic_model": "claude-3-5-sonnet-20241022",
    "openai_model": "gpt-4o",
    "google_model": "gemini-1.5-pro"
  },
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "version": "1.0"
}
```

## Usage Examples

### Getting API Keys
```python
from services.config_service import get_config_service

config = get_config_service()
openai_key = config.get_api_key("openai_api_key")
anthropic_key = config.get_api_key("anthropic_api_key")
```

### Setting API Keys
```python
config = get_config_service()
config.set_api_key("openai_api_key", "your-actual-key")
config.set_api_key("anthropic_api_key", "your-actual-key")
```

### Getting System Settings
```python
system_settings = config.get_system_settings()
max_file_size = system_settings.max_file_size_mb
supported_types = system_settings.supported_file_types
```

### Getting Retriever Configuration
```python
retriever_config = config.get_retriever_config()
chroma_k = retriever_config["chroma"]["k"]
ensemble_weights = retriever_config["ensemble_weights"]
```

### Getting Integrations
```python
integrations = config.get_all_integrations()
for integration in integrations:
    if integration.get("active", True):
        print(f"Active integration: {integration['name']} ({integration['type']})")
```

### Getting Contextual Integration
```python
contextual_integration = config.get_contextual_integration("DocumentSet")
chroma_path = contextual_integration["chroma_db_contextual"]
```

### Getting SQL Integration
```python
sql_integration = config.get_sql_integration("TestData", "sqlite:///./data/db/test_data.db")
connection_string = sql_integration["connectionString"]
```

### Checking Setup Status
```python
setup_status = config.get_config("setup_status")
if setup_status and setup_status["data"]["configuration_ready"]:
    print("✅ Configuration is ready")
else:
    print("⚠️  Configuration not ready")
```

### Path Resolution
```python
# Get resolved paths for vector databases
persist_dir = config.persist_directory
parent_persist_dir = config.parent_persist_directory
print(f"Chroma DB: {persist_dir}")
print(f"Parent DB: {parent_persist_dir}")
```

## Environment Variables

### Required Environment Variables

1. **MongoDB Connection String** (Required):
```bash
# Set in your .env file
MONGO_DB_CONFIG=mongodb://localhost:27017/tau_rag
```

2. **API Keys** (Required):
```bash
# Set in your environment or .env file
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
export GOOGLE_API_KEY="your-google-key"
```

### Environment Variables NOT Used

The following environment variables are **no longer used** and should be removed from your `.env` file:
- `LLM_PROVIDER` - Now configured in MongoDB
- `ANTHROPIC_MODEL` - Now configured in MongoDB  
- `OPENAI_MODEL` - Now configured in MongoDB
- `GOOGLE_MODEL` - Now configured in MongoDB

### API Key Management

### Option 1: Environment Variables (Recommended for Production)
```bash
# Set in your environment or .env file
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
```

### Option 2: MongoDB Storage
```python
from services.config_service import get_config_service
config = get_config_service()

# Set API keys in MongoDB
config.set_api_key("openai_api_key", "your-openai-key")
config.set_api_key("anthropic_api_key", "your-anthropic-key")
```

### Priority Order:
1. **MongoDB** (if set via `set_api_key()`)
2. **Environment Variables** (fallback)

### Important Note:
**Only MongoDB connection string and API keys should be in environment variables.** All other configuration comes from MongoDB. This ensures:
- ✅ Clean separation of concerns
- ✅ Secure API key management
- ✅ Dynamic configuration updates
- ✅ No sensitive data in code
- ✅ Single source of truth for all LLM configuration

## Backward Compatibility

The system maintains full backward compatibility:

1. **Environment Variable Fallback**: If MongoDB is unavailable, the system falls back to environment variables for API keys only
2. **API Key Priority**: MongoDB keys take precedence over environment variables
3. **Gradual Migration**: You can use both during transition
4. **Unified Interface**: Single ConfigService replaces multiple configuration files

### Fallback Example
```python
# This will try MongoDB first, then fall back to environment variables
api_key = config.get_api_key("openai_api_key")
# If MongoDB fails, it will use: os.getenv("OPENAI_API_KEY")
```

## Security Considerations

### Production Security
- ✅ API keys can be stored in MongoDB or environment variables
- ✅ MongoDB authentication enabled
- ✅ Network access restricted
- ✅ Regular backups configured
- ✅ Audit logging enabled

### Best Practices
1. **Use Environment Variables** for API keys in production
2. **Set up MongoDB authentication** properly
3. **Implement regular backups** of MongoDB data
4. **Monitor configuration changes** through audit logs
5. **Keep only API keys in .env files** - everything else in MongoDB

## Troubleshooting

### Common Issues

1. **MongoDB Connection Failed**
   ```bash
   # Check if MONGO_DB_CONFIG is set
   echo $MONGO_DB_CONFIG
   
   # Check if MongoDB is running
   docker ps | grep mongodb
   
   # Start MongoDB if needed
   docker-compose up -d mongodb
   ```

2. **Presetup Not Run**
   ```bash
   # Check MongoDB logs for presetup execution
   docker logs tau_mongodb | grep "TAU RAG database initialization"
   
   # Restart MongoDB to trigger presetup
   docker-compose restart mongodb
   ```

3. **Configuration Not Found**
   ```python
   # Check if setup was successful
   config_service = get_config_service()
   configs = config_service.list_all_configs()
   print(f"Available configs: {configs}")
   
   # Check setup status
   setup_status = config_service.get_config("setup_status")
   print(f"Setup status: {setup_status}")
   ```

4. **API Keys Not Working**
   ```bash
   # Check environment variables
   echo $OPENAI_API_KEY
   echo $ANTHROPIC_API_KEY
   
   # Or check .env file
   cat .env | grep API_KEY
   ```

### Setup Verification
```bash
# Run the verification script
python verify_setup.py

# Check MongoDB collections
docker exec -it tau_mongodb mongosh -u admin -p tau_password_2024 tau_rag
> db.configs.find().pretty()

# Check setup status
> db.configs.findOne({"config_key": "setup_status"})
```

### Database Schema Verification
```bash
# Check collections exist
docker exec -it tau_mongodb mongosh -u admin -p tau_password_2024 tau_rag
> show collections

# Check indexes
> db.configs.getIndexes()
> db.document_registry.getIndexes()
```

## Next Steps

After successful setup:

1. **Set API Keys**: Use environment variables or MongoDB storage
2. **Test Configuration**: Run `python verify_setup.py`
3. **Start Application**: Your app is ready to use MongoDB configuration
4. **Monitor Performance**: Watch MongoDB performance and configuration changes
5. **Backup Strategy**: Implement regular MongoDB backups
6. **Documentation**: Update team documentation with new configuration approach

## Support

If you encounter issues during setup:

1. Check the troubleshooting section above
2. Run the verification script: `python verify_setup.py`
3. Review MongoDB logs: `docker logs tau_mongodb`
4. Check application logs for configuration errors
5. Verify presetup.js execution in MongoDB logs

The setup is designed to be simple and reliable. Once MongoDB is running, everything else happens automatically!

## File Type Support

### Currently Supported:
- ✅ `.txt` - Text files
- ✅ `.csv` - CSV data files
- ✅ `.md` - Markdown files
- ✅ `.markdown` - Markdown files
- ✅ `.rst` - reStructuredText files

### Planned Support:
- 🔄 `.pdf` - PDF documents (TODO)
- 🔄 `.docx` - Word documents (TODO)

These file types are commented out in the configuration until proper support is implemented.

## Unified Configuration Benefits

### Before (Multiple Files):
- ❌ `config_service.py` - MongoDB configuration
- ❌ `config.py` - Integration configuration
- ❌ `.env` - Environment variables
- ❌ Scattered configuration logic

### After (Single ConfigService):
- ✅ `config_service.py` - Unified configuration management
- ✅ MongoDB - All configuration data
- ✅ `.env` - API keys only
- ✅ Single source of truth
- ✅ Consistent interface
- ✅ Better maintainability 