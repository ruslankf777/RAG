# TAU RAG Tools

This package provides various retrieval tools for the TAU RAG system agents. The tools are designed to work with existing instances of vector stores, SQL databases, and MongoDB collections.

## Overview

The tools package contains three main types of retrievers:

1. **Contextual Vector Store Multi-Retriever** (`contextual_vector_retriever.py`) - Enhanced ensemble retriever with contextual enhancement
2. **SQL Database Retriever** (`sql_retriever.py`) - SQL database query tools using LangChain's SQLDatabaseToolkit
3. **MongoDB Retriever** (`mongo_retriever.py`) - MongoDB tools (placeholder for future implementation)

## Quick Start

```python
from tau_rag.tools import get_contextual_vector_retriever_tool, get_sql_retriever_tools

# Get contextual vector retriever tool
vector_tool = get_contextual_vector_retriever_tool(
    persist_directory="./chroma_db_contextual",
    collection_name="my_documents"
)

# Get SQL retriever tools
from langchain_community.utilities import SQLDatabase
db = SQLDatabase.from_uri("sqlite:///./my_database.db", include_tables=["patients", "appointments"])
sql_tools = get_sql_retriever_tools(db=db)

# Use in agent
tools = [vector_tool] + sql_tools
```

## Contextual Vector Store Multi-Retriever

Creates enhanced ensemble retrievers that combine multiple retrieval strategies with contextual enhancement:

- **Chroma Vector Store**: Semantic similarity search with embeddings
- **BM25 Retriever**: Keyword-based search for exact matches
- **ParentDocument Retriever**: Maintains context by storing parent-child document relationships
- **Contextual Enhancement**: AI-generated context for improved retrieval

### Usage

```python
from tau_rag.tools.contextual_vector_retriever import get_contextual_vector_retriever_tool

# Basic usage
tool = get_contextual_vector_retriever_tool()

# Custom configuration
tool = get_contextual_vector_retriever_tool(
    persist_directory="./custom_chroma_db_contextual",
    collection_name="custom_docs",
    tool_name="custom_search",
    tool_description="Custom search tool for specific documents"
)
```

### Configuration Options

- `persist_directory`: Path to ChromaDB persist directory (default: "./chroma_db_contextual")
- `collection_name`: Name of the Chroma collection (default: "tau_documents")
- `tool_name`: Name for the retriever tool (default: "search_requirements_and_test_cases")
- `tool_description`: Description for the tool (optional)

## SQL Database Retriever

Creates SQL database tools for querying structured data:

- **QuerySQLDatabaseTool**: Execute SQL queries
- **InfoSQLDatabaseTool**: Get table schema information
- **ListSQLDatabaseTool**: List available tables
- **QuerySQLCheckerTool**: Validate SQL queries

### Usage

```python
from tau_rag.tools.sql_retriever import get_sql_retriever_tools
from langchain_community.utilities import SQLDatabase
from langchain_openai import ChatOpenAI

# Create database instance (your existing pattern)
db = SQLDatabase.from_uri(
    "sqlite:///./test_data.db", 
    include_tables=["patients", "appointments", "test_cases_metadata"]
)

# Create LLM
llm = ChatOpenAI(model="gpt-4o", temperature=0)

# Get SQL tools - simple!
tools = get_sql_retriever_tools(db=db, llm=llm)

# Or let it use default LLM
tools = get_sql_retriever_tools(db=db)
```

### Configuration Options

- `db`: Existing SQLDatabase instance (required)
- `llm`: LLM instance (optional, defaults to gpt-4o)

## MongoDB Retriever (Placeholder)

MongoDB tools are currently placeholders for future implementation. They will support:

- Document retrieval from MongoDB collections
- Vector search using MongoDB Atlas Vector Search
- Aggregation pipeline queries

```python
from tau_rag.tools.mongo_retriever import get_mongo_retriever_tools

# Will be implemented in future versions
tools = get_mongo_retriever_tools(
    connection_string="mongodb://localhost:27017/",
    database_name="tau_rag",
    collection_names=["documents", "metadata"]
)
```

## Configuration Management

Use the configuration system for easy environment-specific setups:

```python
from services.config_service import get_config_service

# Get unified configuration service
config_service = get_config_service()

# Get configuration for specific environment
config = config_service.get_all_integrations()  # Gets all integration configurations

# Get specific integration
contextual_integration = config_service.get_contextual_integration("DocumentSet")
sql_integration = config_service.get_sql_integration("TestData", "sqlite:///path/to/database.db")

# Use configuration
vector_tool = get_contextual_vector_retriever_tool(**config["vector"])
sql_tools = get_sql_retriever_tools(**config["sql"])
```

### Environment Variables

Override default configuration with environment variables:

```bash
# Vector store configuration
export CHROMA_PERSIST_DIRECTORY="/path/to/chroma"
export VECTOR_COLLECTION_NAME="my_collection"

# SQL configuration
export SQL_DATABASE_URI="sqlite:///path/to/database.db"
export SQL_INCLUDE_TABLES="table1,table2,table3"
export SQL_LLM_MODEL="gpt-4o-mini"

# MongoDB configuration
export MONGODB_CONNECTION_STRING="mongodb://localhost:27017/"
export MONGODB_DATABASE_NAME="my_database"
```

## Integration with Agents

The tools are designed to work seamlessly with LangGraph agents:

```python
from tau_rag.nodes.supervisor_nodes import get_default_tools

# Get all default tools
tools = get_default_tools()

# Use with agent
agent = create_my_agent(llm=llm, tools=tools)
```

## Error Handling

All tool creation functions include error handling and fallbacks:

- Vector tools fall back to simpler retrievers if ensemble creation fails
- SQL tools fall back to in-memory databases if connection fails
- MongoDB tools return empty lists with warnings (placeholder implementation)

## Future Enhancements

Planned improvements:

1. **MongoDB Integration**: Full MongoDB Atlas Vector Search support
2. **Elasticsearch Integration**: Advanced text search capabilities
3. **Custom Tool Creation**: Framework for adding custom retriever tools
4. **Performance Optimization**: Caching and connection pooling
5. **Monitoring**: Tool usage metrics and performance monitoring

## Examples

See the `examples/` directory for complete usage examples:

- `contextual_vector_retriever_example.py`: Contextual vector store setup and usage
- `sql_retriever_example.py`: SQL database integration
- `ensemble_tools_example.py`: Using multiple tools together 