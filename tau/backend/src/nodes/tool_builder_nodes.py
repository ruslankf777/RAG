"""
Tool Builder Nodes for LangGraph
Handles tool creation and management based on configuration
"""

import logging
from typing import Dict, Any, List
from langchain.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient


from services.config_service import get_config_service
from state import GraphState

logger = logging.getLogger(__name__)


def tool_builder_node(state: GraphState) -> GraphState:
    """
    Node that builds tool configurations from available integrations.
    Stores the configurations in state for later use by the supervisor.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated state with tool configurations
    """
    try:
        config_service = get_config_service()
        integrations = config_service.get_all_integrations()
        
        # Filter active integrations
        active_integrations = [
            integration for integration in integrations 
            if integration.get("active", True)
        ]
        
        # Store configurations in state
        state["available_tool_configs"] = active_integrations
        
        logger.info(f"Tool builder node: Found {len(active_integrations)} active integrations")
        print(f"🔧 Tool Builder: Configured {len(active_integrations)} active integrations")

        # Validate and set initial question from first human message
        messages = state.get("messages", [])
        if len(messages) >= 1 and messages[-1].type == "human":
            initial_question = messages[-1].content
            state["question"] = initial_question
            state["current_question"] = initial_question
            state["generation"] = ""
            print(f"📝 Initial question set: {initial_question}")
        
        return state
        
    except Exception as e:
        logger.error(f"Error in tool_builder_node: {e}")
        state["available_tool_configs"] = []
        return state


def integration_status_node(state: GraphState) -> GraphState:
    """
    Node that logs the status of available integrations.
    
    Args:
        state: Current graph state
        
    Returns:
        Unchanged state
    """
    try:
        tool_configs = state.get("available_tool_configs", [])
        
        print(f"📊 Integration Status: {len(tool_configs)} integrations available")
        
        for i, config in enumerate(tool_configs, 1):
            integration_name = config.get("name", "Unknown")
            integration_type = config.get("type", "Unknown")
            status = "✅ Active" if config.get("active", True) else "❌ Inactive"
            print(f"   {i}. {integration_name} ({integration_type}) - {status}")
        
        return state
        
    except Exception as e:
        logger.error(f"Error in integration_status_node: {e}")
        return state


def recreate_tools_from_configs(configs: List[Dict[str, Any]] = None) -> List[BaseTool]:
    """
    Recreate tools based on provided configurations or current configuration.
    
    Args:
        configs: List of integration configurations. If None, uses current config.
    
    Returns:
        List of configured tools
    """
    try:
        if configs is None:
            config_service = get_config_service()
            configs = config_service.get_all_integrations()
        
        tools = []
        for integration in configs:
            if integration.get("active", True):
                tool_result = create_tool_from_integration(integration)
                if tool_result:
                    # Handle case where tool creation returns a list
                    if isinstance(tool_result, list):
                        # Filter out any invalid items from the list
                        valid_tools = [tool for tool in tool_result if tool is not None and hasattr(tool, 'name')]
                        tools.extend(valid_tools)
                    else:
                        # Validate single tool
                        if tool_result is not None and hasattr(tool_result, 'name'):
                            tools.append(tool_result)
                        else:
                            logger.warning(f"Invalid tool returned for integration {integration.get('name', 'Unknown')}")
        
        logger.info(f"Created {len(tools)} valid tools from configuration")
        return tools
        
    except Exception as e:
        logger.error(f"Error recreating tools from configs: {e}")
        return []


def create_tool_from_integration(integration: Dict[str, Any]) -> BaseTool:
    """
    Create a tool from integration configuration.
    
    Args:
        integration: Integration configuration dictionary
        
    Returns:
        BaseTool instance or None if creation fails
    """
    try:
        integration_type = integration.get("type")
        integration_name = integration.get("name", "Unknown")
        
        if integration_type == "contextual":
            return create_contextual_tool(integration)
        elif integration_type == "sql":
            return create_sql_tool(integration)
        elif integration_type == "mongodb":
            return create_mongodb_tool(integration)
        elif integration_type == "mcp":
            return create_mcp_tool(integration)
        else:
            logger.warning(f"Unknown integration type: {integration_type}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating tool for integration {integration.get('name', 'Unknown')}: {e}")
        return None

# Global mcp  client variable - will be initialized lazily
_client = None
async def create_mcp_tool(integration: Dict[str, Any]) -> BaseTool:
    global _client
    mcp_config = integration.get("config", {})
    if _client is None:
        _client = MultiServerMCPClient(mcp_config)
    tool = await _client.get_tools()
    return tool

def create_contextual_tool(integration: Dict[str, Any]) -> BaseTool:
    """Create a contextual RAG tool."""
    from tools.contextual_vector_retriever import create_contextual_integration_vector_tool
    
    try:
        # Use the correct function to create the tool
        tool = create_contextual_integration_vector_tool(integration)
        
        if tool:
            return tool
        else:
            logger.error(f"Failed to create contextual tool for {integration.get('name', 'Unknown')}")
            return None
        
    except Exception as e:
        logger.error(f"Error creating contextual tool: {e}")
        return None


def create_sql_tool(integration: Dict[str, Any]) -> BaseTool:
    """Create a SQL database tool."""
    from tools.sql_retriever import create_integration_sql_tool
    
    try:
        # Use the correct function to create the tool
        tool = create_integration_sql_tool(integration)
        
        if tool:
            return tool
        else:
            logger.error(f"Failed to create SQL tool for {integration.get('name', 'Unknown')}")
            return None
        
    except Exception as e:
        logger.error(f"Error creating SQL tool: {e}")
        return None


def create_mongodb_tool(integration: Dict[str, Any]) -> BaseTool:
    """Create a MongoDB tool."""
    from tools.mongo_retriever import MongoRetriever
    
    try:
        retriever = MongoRetriever(
            connection_string=integration.get("connectionString"),
            retriever_config=integration.get("config", {})
        )
        
        # Create a simple tool wrapper
        class MongoTool(BaseTool):
            name = f"{integration.get('name', 'MongoDB')}_query"
            description = integration.get("tool_description", "Query MongoDB database")
            
            def _run(self, query: str) -> str:
                try:
                    results = retriever.get_relevant_documents(query)
                    return "\n\n".join([doc.page_content for doc in results])
                except Exception as e:
                    return f"Error querying MongoDB: {e}"
        
        return MongoTool()
        
    except Exception as e:
        logger.error(f"Error creating MongoDB tool: {e}")
        return None