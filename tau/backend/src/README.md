# TAU RAG - Advanced QA Test Assistant

A sophisticated testing intelligence system built with LangGraph and LangChain, featuring 8 specialized testing agents with quality evaluation and automated routing.

## Directory Structure

```
tau_rag/
├── __init__.py                 # Package initialization
├── agent.py                    # Backward compatibility redirect
├── graph.py                    # Main graph combining all components
├── state.py                    # State schemas and management
├── server.py                   # FastAPI server
├── agents/
│   ├── __init__.py            # Agent package exports  
│   └── qa_agents.py           # 8 specialized QA testing agents
├── nodes/
│   ├── __init__.py            # Node package exports
│   ├── evaluation_nodes.py    # Answer grading and evaluation logic
│   └── supervisor_nodes.py    # Supervisor subgraph and routing
└── README.md                  # This file
```

## Core Components

### State Management (`state.py`)
- **GraphState**: Main state schema compatible with supervisor pattern
- **SqlState**: SQL query processing state
- Custom reducers for state field management
- Agent routing constants

### QA Agents (`agents/qa_agents.py`)
8 specialized testing agents created with `create_react_agent`:

1. **Requirements Analysis Agent**: Analyzes requirements for testability
2. **Test Coverage Agent**: Evaluates and recommends test coverage
3. **Test Data Validation Agent**: Validates test data quality and completeness
4. **Risk-Based Testing Agent**: Identifies high-risk areas for focused testing
5. **Compliance Testing Agent**: Ensures regulatory and standard compliance
6. **Test Enhancement Agent**: Improves existing test strategies
7. **Impact Analysis Agent**: Analyzes change impact on testing
8. **Test Planning Agent**: Creates comprehensive test plans

### Evaluation System (`nodes/evaluation_nodes.py`)
- **Answer Grading**: Quality assessment using LLM evaluation
- **Evaluation Routing**: Decides whether to accept, retry, or escalate
- **Query Transformation**: Refines questions for better results
- **Finalization**: Prepares final responses
- **Escalation**: Handles complex cases requiring human intervention
- **File Saving**: Logs conversations and results

### Supervisor System (`nodes/supervisor_nodes.py`)
- **Supervisor Subgraph**: Routes questions to appropriate agents
- **State Initialization**: Prepares state for agent processing

### Main Workflow (`graph.py`)
Combines supervisor subgraph with evaluation nodes for complete QA workflow:
1. Question routing to specialized agents
2. Agent processing with ReAct pattern
3. Answer quality evaluation
4. Retry/refinement logic
5. Final response preparation

## Usage

### Running the System

```python
from tau_rag.graph import graph

# Process a testing question
result = graph.invoke({
    "messages": [HumanMessage(content="How do I test API authentication?")],
    "question": "How do I test API authentication?",
    "current_question": "How do I test API authentication?",
    "remaining_steps": 1,
    "retry_count": 0,
    "query_transformation_history": []
})
```

### LangGraph Server
Start the server to access via API:
```bash
langgraph up
```

### Configuration
The system is configured in `langgraph.json`:
- Graph endpoint: `qa_test_assistant`
- Dependencies and environment settings

## Development Guidelines

### Adding New Agents
1. Create agent factory function in `qa_agents.py`
2. Add agent name to `AVAILABLE_AGENTS` in `state.py`
3. Update supervisor configuration if needed

### State Management
- Use `GraphState` for main workflow
- Add custom reducers for complex state fields
- Maintain compatibility with supervisor pattern

### Evaluation Logic
- Implement quality checks in `evaluation_nodes.py`
- Use confidence thresholds for retry decisions
- Log evaluation results for improvement

## Features
- **Intelligent Routing**: Automatic question classification and agent selection
- **Quality Evaluation**: Built-in answer quality assessment
- **Retry Logic**: Automatic question refinement and re-processing
- **Conversation Logging**: Complete interaction history and file saving
- **Scalable Architecture**: Easy to add new agents and evaluation criteria

## Dependencies
- LangGraph: Graph-based workflow orchestration
- LangChain: LLM integration and agent framework
- FastAPI: Web server for API access
- Pydantic: Data validation and settings management

# TAU RAG Backend

This backend provides a sophisticated RAG (Retrieval-Augmented Generation) system with multi-provider LLM support.

## LLM Configuration

The system now supports multiple LLM providers through a factory pattern:

### Supported Providers
- **Anthropic Claude** (default) - Latest models with excellent reasoning
- **OpenAI GPT** - Industry-leading language models
- **Google Gemini** - Google's advanced AI models

### Configuration

Set up your API keys in `.env` file:

```bash
# API Keys (set at least one)
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
GOOGLE_API_KEY=your_google_api_key_here

# Optional: Specify preferred provider (defaults to anthropic)
LLM_PROVIDER=anthropic  # or openai, google

# Optional: Override default models
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
OPENAI_MODEL=gpt-4o
GOOGLE_MODEL=gemini-1.5-pro
```

### Default Models
- **Anthropic**: `claude-3-5-sonnet-20241022`
- **OpenAI**: `gpt-4o`
- **Google**: `gemini-1.5-pro`

### Provider Selection Logic
1. If `LLM_PROVIDER` is set, uses that provider (if API key is available)
2. Otherwise, uses the first available provider in this order:
   - Anthropic (default priority)
   - OpenAI
   - Google Gemini

### Usage in Code

The factory automatically handles provider selection:

```python
from llm_factory import create_llm

# Use default provider and model
llm = create_llm(temperature=0)

# Specify a provider
llm = create_llm(provider="openai", temperature=0)

# Override model
llm = create_llm(model="gpt-4-turbo", temperature=0)

# Get current provider info
from llm_factory import get_current_provider_info
info = get_current_provider_info()
print(f"Using: {info['provider']} with model {info['model']}")
```

### Dependencies

Ensure you have the required packages installed:

```bash
pip install langchain-openai langchain-anthropic langchain-google-genai python-dotenv
```

## Architecture

The system uses LangGraph for orchestrating complex multi-agent workflows with the following components:

- **QA Agents**: 9 specialized testing agents for different aspects of QA
- **Supervisor Node**: Orchestrates agent interactions
- **Tool Builder**: Creates and manages retrieval tools
- **Evaluation**: Quality assessment and answer grading

All agents now automatically use the configured LLM provider through the factory pattern. 