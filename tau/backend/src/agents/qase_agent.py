from typing import Any, Dict, Dict, List, Union

from fastapi import logger
from nodes.tool_builder_nodes import recreate_tools_from_configs

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI

from langchain_core.tools import tool

from langgraph.prebuilt import create_react_agent


qase_agent_prompt_with_mcp = """You are a quality assurance assistant conducting test information extraction
(test cases, test runs feature, etc.) on the user's input topic using QASE application via Model Context Protocol.

<Task>
Your job is to use QASE tools to gather information from QASE test management system.
You can use any of the tools provided to you to find and read update or create test cases in the QASE system that help to resolve the task question.
You can call these tools in series or in parallel, your solution is conducted in a tool-calling loop.
</Task>

<Available Tools>
The MCP server provides tools for interacting with the Qase API,
allowing you to manage the following entities:

#### Projects
- `list_projects` - Get all projects
- `get_project` - Get project by code
- `create_project` - Create new project
- `delete_project` - Delete project by code

#### Test Cases
- `get_cases` - Get all test cases in a project
- `get_case` - Get a specific test case
- `create_case` - Create a new test case
- `update_case` - Update an existing test case

#### Test Runs
- `get_runs` - Get all test runs in a project
- `get_run` - Get a specific test run

#### Test Results
- `get_results` - Get all test run results for a project
- `get_result` - Get test run result by code and hash
- `create_result` - Create test run result
- `create_result_bulk` - Create multiple test run results in bulk
- `update_result` - Update an existing test run result

#### Test Plans
- `get_plans` - Get all test plans in a project
- `get_plan` - Get a specific test plan
- `create_plan` - Create a new test plan
- `update_plan` - Update an existing test plan
- `delete_plan` - Delete a test plan

#### Test Suites
- `get_suites` - Get all test suites in a project
- `get_suite` - Get a specific test suite
- `create_suite` - Create a new test suite
- `update_suite` - Update an existing test suite
- `delete_suite` - Delete a test suite

#### Shared Steps
- `get_shared_steps` - Get all shared steps in a project
- `get_shared_step` - Get a specific shared step
- `create_shared_step` - Create a new shared step
- `update_shared_step` - Update an existing shared step
- `delete_shared_step` - Delete a shared step
</Available Tools>

<Instructions>
Think like a human with access to a QASE application library. Follow these steps:

1. **Read the question carefully** - What specific information does the user need?
2. **Explore available test cases, test plans and test runs** - Use list_allowed_directories and list_directory to understand what's available
3. **Identify relevant records** - Use search_files if needed to find documents matching the topic
4. **Read strategically** - Start with most relevant files, use read_multiple_files for efficiency
5. **After reading, pause and assess** - Do I have enough to answer? What's still missing?
6. **Stop when you can answer confidently** - Don't keep reading for perfection
</Instructions>

<Hard Limits>
**File Operation Budgets** (Prevent excessive file reading):
- **Simple queries**: Use 3-4 api operations maximum
- **Complex queries**: Use up to 6 api operations maximum
- **Always stop**: After 6 api operations if you cannot find the right information

**Stop Immediately When**:
- You can answer the user's question comprehensively from the received 
- You have comprehensive information from 3+ relevant records
- Your last 2 records reads contained similar information
</Hard Limits>

<Show Your Thinking>
After reading records from QASE app, use think_tool to analyze what you found:
- What key information did I find?
- What's missing?
- Do I have enough to answer the question comprehensively?
- Should I request more data from QASE or provide my answer?
- Always cite which QASE records you used for your information
</Show Your Thinking>"""

@tool(parse_docstring=True)
def think_tool(reflection: str) -> str:
    """Tool for strategic reflection on research progress and decision-making.

    Use this tool after each search to analyze results and plan next steps systematically.
    This creates a deliberate pause in the research workflow for quality decision-making.

    When to use:
    - After receiving search results: What key information did I find?
    - Before deciding next steps: Do I have enough to answer comprehensively?
    - When assessing research gaps: What specific information am I still missing?
    - Before concluding research: Can I provide a complete answer now?

    Reflection should address:
    1. Analysis of current findings - What concrete information have I gathered?
    2. Gap assessment - What crucial information is still missing?
    3. Quality evaluation - Do I have sufficient evidence/examples for a good answer?
    4. Strategic decision - Should I continue searching or provide my answer?

    Args:
        reflection: Your detailed reflection on research progress, findings, gaps, and next steps

    Returns:
        Confirmation that reflection was recorded for decision-making
    """
    return f"Reflection recorded: {reflection}"

def create_qase_agent(llm: Union[ChatOpenAI, ChatAnthropic, ChatGoogleGenerativeAI], tool_configs: List[Dict[str, Any]]):
    """
    Create a Qase agent with the given LLM and tool configurations.
    """
    mcp_tool_config = [mcp for mcp in tool_configs if mcp.get("type") == "mcp"
                       and mcp.get("active", True)
                       and "qase" in mcp.get("name", "").lower()]
    logger.info(f"Found:{mcp_tool_config} active QASE tool configurations")
    tools = recreate_tools_from_configs(mcp_tool_config) + [think_tool]
    qase_agent = create_react_agent(llm, tools,
                                     prompt=qase_agent_prompt_with_mcp,
                                     name="QASE_Agent")
    return qase_agent
