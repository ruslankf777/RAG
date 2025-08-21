"""
SQL Query Tool for TAU RAG System
Provides natural language to SQL query functionality
"""

import sqlite3
import os
from pathlib import Path
from typing import Dict, Any, Optional
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from utils.llm_factory import create_llm
from langchain.tools import tool


def validate_integration_sql_database(integration: Dict[str, Any]) -> bool:
    """
    Validate if SQL database integration is accessible
    
    Args:
        integration: Integration configuration dictionary
        
    Returns:
        True if database is accessible, False otherwise
    """
    try:
        connection_string = integration.get("connectionString", "")
        
        # Handle SQLite URIs
        if connection_string.startswith("sqlite:///"):
            db_path = connection_string[10:]  # Remove "sqlite:///"
            
            # Check if file exists
            if not Path(db_path).exists():
                print(f"📂 SQL database not found at: {db_path}")
                return False
                
            # Try to connect and query
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            
            if not tables:
                print(f"⚠️  SQL database has no tables: {db_path}")
                return False
                
            print(f"✅ SQL database validated: {len(tables)} tables found")
            return True
            
        else:
            # For other database types, we'd implement different validation
            print(f"⚠️  Unsupported database type: {connection_string}")
            return False
            
    except Exception as e:
        print(f"❌ SQL database validation failed: {e}")
        return False


def create_integration_sql_tool(integration: Dict[str, Any]) -> Any:
    """
    Create an integration-based SQL retriever tool
    
    Args:
        integration: Integration configuration with connection details
        
    Returns:
        Tool or None if creation fails
    """
    try:
        integration_name = integration.get("name", "Database")
        tool_name = f"query_{integration_name.lower().replace(' ', '_')}"
        tool_description = integration.get("tool_description", 
            f"Query the {integration_name} SQL database for structured data.")
        connection_string = integration.get("connectionString", "")
        
        # Create tool using the integration config
        tool = create_sql_tool(
            database_uri=connection_string
        )
        
        return tool
        
    except Exception as e:
        print(f"❌ Failed to create integration SQL tool: {e}")
        return None


def create_sql_tool(database_uri: str) -> Any:
    """
    Create a SQL tool using LangChain's SQL capabilities
    
    Args:
        database_uri: Database connection URI        
    Returns:
        SQL tool (single tool, not a list)
    """
    try:
        print(f"🔧 Creating SQL tool with URI: {database_uri}")
        
        # Resolve relative paths for SQLite databases
        if database_uri.startswith("sqlite:///"):
            db_path = database_uri[10:]  # Remove "sqlite:///"
            
            # Resolve relative path to absolute path
            if not Path(db_path).is_absolute():
                # Get project root (5 levels up from this file)
                project_root = Path(__file__).parent.parent.parent.parent.parent
                resolved_db_path = project_root / db_path
                resolved_uri = f"sqlite:///{resolved_db_path}"
                print(f"[RESOLVE] SQL DB path: {db_path} -> {resolved_db_path}")
                database_uri = resolved_uri
                db_path = str(resolved_db_path)
            
            if not os.path.exists(db_path):
                print(f"❌ Database file not found: {db_path}")
                return None
            else:
                print(f"✅ Database file found: {db_path}")
        
        # Create database connection
        db = SQLDatabase.from_uri(database_uri)
        
        # Create LLM for SQL generation
        llm = create_llm(model="gpt-3.5-turbo", temperature=0)
        
        # Create SQL toolkit
        toolkit = SQLDatabaseToolkit(db=db, llm=llm)
        
        # Get SQL query tool from toolkit - return the first tool (query tool)
        sql_tools = toolkit.get_tools()
        if sql_tools:
            # Return the first tool (usually the query tool)
            return sql_tools[0]
        else:
            print(f"❌ No SQL tools available from toolkit")
            return None
        
    except Exception as e:
        print(f"❌ Failed to create SQL tool: {e}")
        return None


def create_sql_agent_tool(database_uri: str, tool_name: str = "sql_agent", tool_description: str = "SQL Agent") -> Any:
    """
    Create a complete SQL agent (alternative approach)
    
    Args:
        database_uri: Database connection URI
        tool_name: Name for the agent
        tool_description: Description for the agent
        
    Returns:
        SQL agent tool
    """
    try:
        # Create database connection
        db = SQLDatabase.from_uri(database_uri)
        
        # Create LLM
        llm = create_llm(model="gpt-3.5-turbo", temperature=0)
        
        # Create SQL agent
        agent_executor = create_sql_agent(
            llm=llm,
            db=db,
            agent_type="openai-tools",
            verbose=True
        )
        
        # Wrap agent in a tool
        @tool
        def sql_agent_wrapper(question: str) -> str:
            """Answer questions using SQL database"""
            try:
                result = agent_executor.run(question)
                return result
            except Exception as e:
                return f"Error in SQL agent: {str(e)}"
        
        # Set custom attributes
        sql_agent_wrapper.name = tool_name
        sql_agent_wrapper.description = tool_description
        
        return sql_agent_wrapper
        
    except Exception as e:
        print(f"❌ Failed to create SQL agent: {e}")
        return None 