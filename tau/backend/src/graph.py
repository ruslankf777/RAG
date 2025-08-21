"""
Main Graph Definition for TAU RAG System
Combines the supervisor subgraph with evaluation nodes to create the complete workflow
"""

from langgraph.graph import StateGraph, START, END

from state import GraphState
from nodes.supervisor_nodes import create_supervisor_subgraph
from nodes.evaluation_nodes import (
    answer_grading_node,
    evaluation_router,
    query_transformation_node,
    finalize_node,
    escalate_node,
    save_to_file
)
from nodes.tool_builder_nodes import tool_builder_node, integration_status_node


# Create supervisor function (returns a function that processes state)
supervisor_function = create_supervisor_subgraph()

# Create main graph builder
builder = StateGraph(GraphState)

# Add nodes
builder.add_node("tool_builder", tool_builder_node)  # First: Build available tools
builder.add_node("integration_status", integration_status_node)  # Optional: Status logging
builder.add_node("assistants", supervisor_function)  # Supervisor with state-based tools
# builder.add_node("next_node", next_node)

builder.add_node("answer_grader", answer_grading_node)
builder.add_node("query_transformer", query_transformation_node)
builder.add_node("finalize", finalize_node)
builder.add_node("escalate", escalate_node)
builder.add_node("save_to_file", save_to_file)

# Add edges - Tool builder comes first, builds tools, then supervisor uses them
builder.add_edge(START, "tool_builder")
builder.add_edge("tool_builder", "integration_status")  # Optional status check
builder.add_edge("integration_status", "assistants")
builder.add_edge("assistants", "answer_grader")
builder.add_conditional_edges(
    "answer_grader",
    evaluation_router,
    {
        "finalize": "finalize",
        "transform_query": "query_transformer",
        "escalate": "escalate"
    }
)
builder.add_edge("finalize", "save_to_file")
builder.add_edge("query_transformer", "assistants")  # Query transformer loops back to assistants
builder.add_edge("save_to_file", END)
builder.add_edge("escalate", END)

# builder.add_edge("assistants", END)

# Compile the graph
graph = builder.compile()
