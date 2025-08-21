"""
Graph State Definitions for TAU RAG System
Contains state schemas for the advanced QA Test Assistant system
"""

import operator
from typing import List, Dict, Any, Annotated
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph import MessagesState


# Custom reducer that preserves existing values when new value is empty
def preserve_existing(existing, new):
    """Only update if new value is substantial, otherwise keep existing"""
    if new is None or (isinstance(new, str) and not new.strip()):
        return existing if existing is not None else new
    return new

# Custom reducer for strings that replaces rather than concatenates
def replace_string(existing, new):
    """Replace string value instead of concatenating"""
    return new if new is not None else existing


class GraphState(MessagesState):
    """
    Compatible state schema for create_supervisor with evaluation fields.

    Attributes:
        question: Original question
        current_question: Current refined question
        generation: LLM generation/response
        remaining_steps: Required by create_supervisor for step tracking
        evaluation_result: Result of answer evaluation
        confidence_score: Confidence in the evaluation
        evaluation_reasoning: Explanation of evaluation
        retry_count: Number of retry attempts
        query_transformation_history: History of query transformations
        available_tool_configs: Available tool configurations created by tool builder
    """
    question: str
    current_question: str
    generation: str  # Use replace_string to avoid concatenation
    
    # REQUIRED by create_supervisor
    remaining_steps: int

    evaluation_result: Annotated[str, replace_string]
    evaluation_reasoning: Annotated[str, replace_string]
    
    # Numeric fields - use preserve_existing to avoid None issues
    confidence_score: Annotated[float, preserve_existing]
    retry_count: Annotated[int, preserve_existing]
    query_transformation_history: Annotated[List[str], operator.add]
    
    # Tool configurations (serializable) instead of Tool objects
    available_tool_configs: List[Dict[str, Any]]  # Tool configs for recreation


class SqlState(TypedDict):
    """State for SQL query processing"""
    question: str
    query: str
    result: str
    answer: str

