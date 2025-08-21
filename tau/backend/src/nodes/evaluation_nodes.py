"""
Evaluation Nodes for TAU RAG System
Contains nodes for answer quality evaluation, query transformation, and result handling
"""

import os
import logging
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

from langchain_core.messages import SystemMessage, AIMessage, HumanMessage

from state import GraphState
from utils.llm_factory import create_llm
from utils.normalizer import normalize_generation

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnswerEvaluation(BaseModel):
    """Structured evaluation result for answer grading."""
    classification: Literal["useful", "not_useful", "not_supported"]
    confidence_score: float = Field(description="Confidence in evaluation (0-1)")
    reasoning: str = Field(description="Explanation of the evaluation")


def create_answer_grader():
    """Creates an LLM-based answer grader with structured output."""
    llm = create_llm(temperature=0)
    return llm.with_structured_output(AnswerEvaluation)


def answer_grading_node(state: GraphState):
    """Evaluates generated answers for quality and groundedness."""
    print("---EVALUATING ANSWER QUALITY---")
    
    # Try multiple sources for the generation
    generation = ""
    
    # First, try the generation field
    if state.get("generation"):
        generation = state["generation"]
        print("✅ Found generation in 'generation' field")
    
    # If not found, check the last message
    elif state.get("messages") and len(state["messages"]) > 0:
        # Get Message from sub-agent
        for msg in reversed(state["messages"]):
            if hasattr(msg, "name") and msg.name is not None and "agent" in msg.name.lower() and hasattr(msg, 'content') and msg.content:
                # Skip handoff messages and messages with tool calls
                is_handoff_back = False
                has_tool_calls = False
                
                # Check for handoff back metadata
                if hasattr(msg, 'response_metadata') and msg.response_metadata:
                    is_handoff_back = msg.response_metadata.get("__is_handoff_back", False)
                
                # Check for tool calls
                if hasattr(msg, 'tool_calls') and msg.tool_calls:
                    has_tool_calls = len(msg.tool_calls) > 0
                
                # Skip if this is a handoff or has tool calls
                if is_handoff_back or has_tool_calls:
                    print(f"⏭️ Skipping handoff/tool call message from {msg.name}")
                    continue
                
                print("✅ Found generation in agent message")
                generation = msg.content
                break

        if not generation:
            last_message = state["messages"][-1]
            if hasattr(last_message, 'content') and last_message.content:
                generation = last_message.content
                print("✅ Found generation in last message")
        state["generation"] = generation
    
    # flatten the generation if it is a list
    generation = normalize_generation(generation)

    logger.info(f"GENERATION to evaluate: {generation[:200]}...")  # Log first 200 chars for brevity
    
    # Get other required fields
    question = state.get("question", "")
    current_question = state.get("current_question", question)
    
    if not generation:
        print("❌ No generation to evaluate")
        return {
            "evaluation_result": "not_useful",
            "confidence_score": 0.0,
            "evaluation_reasoning": "No answer provided to evaluate",
            "generation": generation
        }
    
    print(f"📝 Evaluating generation: {generation[:200]}...")
    
    grader = create_answer_grader()
    
    evaluation_prompt = f"""
    You are an expert in evaluating answers for relevance and usefulness.

    ### Instructions:
    Carefully assess the provided answer in the context of the original question and any supporting information. Your goal is to determine if the answer is useful, not useful, or not supported, based solely on how well it addresses the question and whether its claims are substantiated.

    Classify the answer as one of the following:
    - useful: Directly answers the question with actionable and relevant information.
    - not_useful: Fails to answer the question, is off-topic, incomplete, or lacks actionable insight.
    - not_supported: Includes claims that cannot be verified with the provided context or materials.

    Provide a brief explanation (2-3 sentences) justifying your classification.

    ---

    Context:
    - Original Question: {question}
    - Current Question: {current_question}
    - Answer to Evaluate: {generation}

    Evaluate if the answer:
    - Directly addresses the question.
    - Provides practical and relevant insights.
    - Is supported by the given context or documentation.

    Respond only with "useful", "not_useful", or "not_supported" and your justification.
    """
    
    try:
        evaluation: AnswerEvaluation = grader.invoke(evaluation_prompt)
        print(f"Evaluation: {evaluation.classification} (confidence: {evaluation.confidence_score})")
        print(f"Reasoning: {evaluation.reasoning}")
        
        return {
            "evaluation_result": evaluation.classification,
            "confidence_score": evaluation.confidence_score,
            "evaluation_reasoning": evaluation.reasoning,
            "generation": generation,
        }
    except Exception as e:
        print(f"Evaluation failed: {e}")
        return {
            "evaluation_result": "not_useful",
            "confidence_score": 0.0,
            "evaluation_reasoning": f"Evaluation failed: {str(e)}",
            "generation": generation
        }


def evaluation_router(state: GraphState) -> Literal["finalize", "transform_query", "escalate"]:
    """Routes workflow based on answer evaluation results."""
    evaluation = state.get("evaluation_result", "not_useful")
    confidence = state.get("confidence_score", 0.0)
    retry_count = state.get("retry_count", 0)
    
    print(f"🔀 Router Decision Point:")
    print(f"   - Evaluation: {evaluation}")
    print(f"   - Confidence: {confidence}")
    print(f"   - Retry Count: {retry_count}")
    print(f"   - Max Retries: 2")
    
    if evaluation == "useful" and confidence > 0.7:
        print("✅ DECISION: Answer is useful, finalizing")
        return "finalize"
    elif evaluation == "not_supported" or retry_count >= 1:
        print("⚠️ DECISION: Answer not supported or max retries reached, escalating")
        return "escalate"
    else:
        print("🔄 DECISION: Need to transform query and retry")
        return "transform_query"


def query_transformation_node(state: GraphState):
    """Transforms queries when answers are inadequate."""
    print("---TRANSFORMING QUERY FOR IMPROVEMENT---")
    
    question = state.get("question", "")
    current_question = state.get("current_question", question)
    evaluation_reasoning = state.get("evaluation_reasoning", "")
    retry_count = state.get("retry_count", 0)
    transformation_history = state.get("query_transformation_history", [])
    
    print(f"🔄 Transform Attempt: {retry_count + 1}")
    print(f"📝 Current Question: {current_question}")
    print(f"❌ Issue: {evaluation_reasoning}")
    
    if retry_count >= 1:
        print("⚠️ Maximum retry attempts reached, escalating")
        return {
            "current_question": current_question,
            "retry_count": retry_count + 1,
            "query_transformation_history": transformation_history + [f"MAX RETRIES REACHED at attempt {retry_count + 1}"]
        }
    
    # Transform the query based on the evaluation feedback
    llm = create_llm(temperature=0.3)
    
    transformation_prompt = f"""
    The current testing question received a poor evaluation. Transform it to improve the answer quality.
    
    Original Question: {question}
    Current Question: {current_question}
    Issue Found: {evaluation_reasoning}
    Attempt: {retry_count + 1}
    
    Transformation Guidelines:
    1. Make the question more specific and actionable
    2. Add context if the question was too broad
    3. Focus on concrete testing deliverables if the question was vague
    4. Include specific testing domains if unclear (e.g., functional, performance, security)
    5. Request specific examples or test case IDs if applicable
    
    Provide a transformed question that will likely yield a more useful, specific testing answer.
    Return only the transformed question, no additional text.
    """
    
    try:
        new_question = llm.invoke(transformation_prompt).content.strip()
        print(f"✨ Transformed question (attempt {retry_count + 1}): {new_question}")
        
        new_transformation_history = transformation_history + [f"Attempt {retry_count + 1}: {new_question}"]
        
        return {
            "current_question": new_question,
            "retry_count": retry_count + 1,
            "query_transformation_history": new_transformation_history,
            "messages": [HumanMessage(content=new_question)]
        }
    except Exception as e:
        print(f"❌ Query transformation failed: {e}")
        return {
            "current_question": current_question,
            "retry_count": retry_count + 1,
            "query_transformation_history": transformation_history + [f"FAILED Attempt {retry_count + 1}: Transformation error"]
        }


def finalize_node(state: GraphState):
    """Final node that packages the successful result."""
    print("---FINALIZING SUCCESSFUL RESULT---")
    
    generation = state.get("generation", "")
    evaluation_result = state.get("evaluation_result", "")
    confidence_score = state.get("confidence_score", 0.0)
    retry_count = state.get("retry_count", 0)
    transformation_history = state.get("query_transformation_history", [])
    
    # Create a final summary message
    summary_parts = [
        f"✅ Successfully completed with quality rating: {evaluation_result}",
        f"Confidence: {confidence_score:.2f}",
    ]
    
    if retry_count > 0:
        summary_parts.append(f"Achieved after {retry_count} refinement(s)")
    
    if transformation_history:
        summary_parts.append(f"Query transformations applied: {len(transformation_history)}")
    
    final_message = {
        "role": "assistant", 
        "content": " | ".join(summary_parts)
    }
    
    return {
        "messages": [final_message],
        "generation": generation + f"\n\n[Quality Verified: {evaluation_result.upper()}, Confidence: {confidence_score:.2f}]"
    }


def escalate_node(state: GraphState):
    """Handles escalation when answer quality is consistently poor."""
    print("---ESCALATING DUE TO POOR ANSWER QUALITY---")
    
    retry_count = state.get("retry_count", 0)
    evaluation_reasoning = state.get("evaluation_reasoning", "")
    transformation_history = state.get("query_transformation_history", [])
    question = state.get("question", "")
    
    escalation_details = [
        f"⚠️ Unable to provide satisfactory answer after {retry_count} attempts",
        f"Final issue: {evaluation_reasoning}",
        f"Original question: {question}"
    ]
    
    if transformation_history:
        escalation_details.append(f"Attempted transformations: {len(transformation_history)}")
    
    escalation_message = AIMessage(content="\n".join(escalation_details) + "\n\n🔍 Manual review and alternative approach recommended.")
    
    return {
        "messages": [escalation_message],
        "generation": "ESCALATED: Quality standards not met despite multiple attempts"
    }


def save_to_file(state: GraphState):
    """Save generated response to file"""
    print("---SAVING GENERATED DATA---")
    
    generation = state.get("generation", "")
    question = state.get("question", "")
    evaluation_result = state.get("evaluation_result", "")
    confidence_score = state.get("confidence_score", 0.0)
    
    if generation and "ESCALATED" not in generation:
        # Create timestamp and date folder name
        now = datetime.now()
        timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
        date_folder = now.strftime("%Y%m%d")
        
        # Get path to project root (RAG folder) from current location
        # Current: tau/backend/src/nodes/evaluation_nodes.py
        # Target: RAG/output/YYYYMMDD/
        project_root = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")
        project_root = os.path.abspath(project_root)
        
        # Create output directory structure
        output_dir = os.path.join(project_root, "output", date_folder)
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"data_{timestamp}.txt"
        filepath = os.path.join(output_dir, filename)
        
        content = f"""Question: {question}
Evaluation: {evaluation_result} (Confidence: {confidence_score:.2f})
Timestamp: {timestamp}

Response:
{generation}
"""
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"💾 Successfully saved to {filepath}")
        except Exception as e:
            print(f"❌ Failed to save file: {e}")
    else:
        print("📝 Skipping file save for escalated or empty responses")
    
    return {
        "generation": generation  # Pass through unchanged
    } 