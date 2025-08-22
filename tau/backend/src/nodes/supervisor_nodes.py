"""
Supervisor Nodes for TAU RAG System
Contains the supervisor subgraph creation and state initialization
"""

from typing import Dict, Any, List
from langchain_core.messages import HumanMessage
from langgraph_supervisor import create_supervisor

from state import GraphState
from utils.llm_factory import create_llm
from nodes.tool_builder_nodes import recreate_tools_from_configs
from agents.qa_agents import (
    create_requirements_analysis_agent,
    create_test_coverage_agent,
    create_test_data_validation_agent,
    create_risk_based_testing_agent,
    create_compliance_testing_agent,
    create_test_enhancement_agent,
    create_impact_analysis_agent,
    create_test_planning_agent,
    create_test_generation_agent
)
from agents.qase_agent import create_qase_agent


def create_supervisor_subgraph():
    """
    Create the supervisor subgraph that gets tool configurations from state
    Returns a function that takes state and creates supervisor with recreated tools
    """
    
    def supervisor_with_state_tools(state: GraphState) -> GraphState:
        """Create supervisor with tools recreated from state configurations and process the question"""
        
        # Get tool configurations from state (created by tool_builder_node)
        tool_configs = state.get("available_tool_configs", [])
        print("In SUPERVISOR NODE")
        print(f"🤖 Found {len(tool_configs)} tool configurations in state")
        
        # Recreate tools from configurations
        # Exclude mcp tools
        no_mcp_tools_config = [configs for configs in tool_configs if configs.get("type") != "mcp"]
        tools = recreate_tools_from_configs(no_mcp_tools_config)
        print(f"🤖 Successfully recreated {len(tools)} tools from configurations")
        
        if tools:
            for i, tool in enumerate(tools, 1):
                # Validate tool structure
                if hasattr(tool, 'name') and hasattr(tool, 'description'):
                    tool_name = tool.name
                    tool_desc = tool.description[:50] + "..." if tool.description else "No description"
                    print(f"   {i}. ✅ {tool_name}: {tool_desc}")
                else:
                    print(f"   {i}. ❌ Invalid tool structure: {type(tool)}")
        else:
            print("   ❌ No tools available")
        

        # Create LLM using factory
        llm = create_llm(temperature=0)
        # TODO: check tools and create agents only if tools are available. Fill tools array first and then pass it to supervisor
        # Create all 9 agents with available tools
        req_analysis_agent = create_requirements_analysis_agent(llm, tools)
        test_coverage_agent = create_test_coverage_agent(llm, tools)
        test_data_validation_agent = create_test_data_validation_agent(llm, tools)
        risk_agent = create_risk_based_testing_agent(llm, tools)
        compliance_agent = create_compliance_testing_agent(llm, tools)
        test_enhancement_agent = create_test_enhancement_agent(llm, tools)
        impact_analysis_agent = create_impact_analysis_agent(llm, tools)
        test_planning_agent = create_test_planning_agent(llm, tools)
        test_generation_agent = create_test_generation_agent(llm, tools)
        
        # Custom agents
        import asyncio
        # TODO: not async method need to review
        qase_agent = asyncio.run(create_qase_agent(llm, tool_configs))


        # Create supervisor with all agents - simplified parameters to avoid compatibility issues
        supervisor = create_supervisor(
            model=llm,
            agents=[
                test_planning_agent, risk_agent, compliance_agent, test_enhancement_agent,
                impact_analysis_agent, test_data_validation_agent,
                req_analysis_agent, 
                test_coverage_agent, test_generation_agent,
                qase_agent
            ],
            prompt=(
                "You are a supervisor managing several testing agents:\n"
                "1. Requirements Analysis & Traceability - requirements mapping, traceability matrices\n"
                "2. Test Coverage Gap Analysis - identifying untested areas, coverage metrics\n"
                "3. Test Data Validation & Selection - test data quality, data selection strategies\n"
                "4. Risk-Based Testing Prioritization - risk assessment, priority ranking\n"
                "5. Compliance & Regulatory Testing - regulatory requirements, compliance checks\n"
                "6. Test Case Enhancement & Optimization - improving existing test cases\n"
                "7. Cross-Module Impact Analysis - analyzing changes across system modules\n"
                "8. Test Planning & Strategy - overall test strategy and planning\n"
                "9. Test Case Generation - creating new test cases from requirements with JSON output\n\n"
                "10. QASE Agent - custom agent that interacts with the QASE API for test management\n"
                "IMPORTANT INSTRUCTIONS:\n"
                "- Assign work to one agent at a time, do not call agents in parallel\n"
                "- Do not do any work yourself - delegate to the appropriate agent\n"
                "- Use the 'current_question' field as it may be refined from the original 'question'\n"
                "- Route to the most appropriate agent based on the question type\n"
                "- The agent's response will be automatically evaluated for quality\n"
                "- Always return full answer from testing agents. Never skip or trim it\n"
                f"- Available tools for general agents: {len(tools)} tools"
            )
        )
        
        # Execute the supervisor with the current state
        result = supervisor.compile(name="QA Assistants")
        
        print("✅ Supervisor execution completed")
        return result
    
    return supervisor_with_state_tools
