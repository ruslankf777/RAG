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
            logger.info(f"Creating MCP tool for integration: {integration_name}")
            # For MCP tools, we need to handle the async nature differently
            # Return a placeholder or handle async creation elsewhere
            logger.warning(f"MCP tool creation requires async handling for: {integration_name}")
            return None  # Skip MCP tools for now in sync context
        else:
            logger.warning(f"Unknown integration type: {integration_type}")
            return None
            
    except Exception as e:
        logger.error(f"Error creating tool for integration {integration.get('name', 'Unknown')}: {e}")
        return None

# Global MCP client variable - will be initialized lazily
_mcp_client = None

async def create_mcp_tool(integration: Dict[str, Any]) -> List[BaseTool]:
    """Create MCP tools from integration configuration."""
    import asyncio
    global _mcp_client
    
    # Convert integration config to MCP client format
    # The integration config has the server config in 'config' field
    # MCP client expects: {"server_name": {"command": ..., "args": ..., etc}}
    server_config = integration.get("config", {})
    integration_name = integration.get("name", "mcp-server")
    
    # Create MCP client config in the expected format
    mcp_config = {
        integration_name: server_config
    }
    
    def _create_client_and_get_tools_sync():
        """Synchronous function to create client and get tools."""
        global _mcp_client
        if _mcp_client is None:
            _mcp_client = MultiServerMCPClient(mcp_config)
        # Since get_tools() might also have blocking calls, we need to handle this carefully
        # For now, return the client to be used in async context
        return _mcp_client
    
    # Run the entire MCP client creation in a separate thread to avoid all blocking calls
    try:
        # TODO: check if await should be here
        client = await asyncio.to_thread(_create_client_and_get_tools_sync)
        # Now call get_tools() which should be async
        # TODO: check if await should be here
        tools = await client.get_tools()
        return tools
    except Exception as e:
        logger.error(f"Error in MCP tool creation: {e}")
        return []


async def recreate_tools_from_configs_async(configs: List[Dict[str, Any]] = None) -> List[BaseTool]:
    """
    Async version of recreate_tools_from_configs for handling MCP tools.
    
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
                integration_type = integration.get("type")
                integration_name = integration.get("name", "Unknown")
                
                try:
                    if integration_type == "contextual":
                        tool_result = create_contextual_tool(integration)
                    elif integration_type == "sql":
                        tool_result = create_sql_tool(integration)
                    elif integration_type == "mongodb":
                        tool_result = create_mongodb_tool(integration)
                    elif integration_type == "mcp":
                        logger.info(f"Creating MCP tool for integration: {integration_name}")
                        tool_result = await create_mcp_tool(integration)
                    else:
                        logger.warning(f"Unknown integration type: {integration_type}")
                        tool_result = None
                    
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
                                logger.warning(f"Invalid tool returned for integration {integration_name}")
                                
                except Exception as e:
                    logger.error(f"Error creating tool for integration {integration_name}: {e}")
        
        logger.info(f"Created {len(tools)} valid tools from configuration")
        return tools
        
    except Exception as e:
        logger.error(f"Error recreating tools from configs: {e}")
        return []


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