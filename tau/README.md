# TAU - Test Automation Unit

TAU (Test Automation Unit) is an intelligent testing platform that leverages LangGraph and advanced RAG (Retrieval Augmented Generation) techniques to provide specialized testing agents for various domains including test enhancement, compliance, performance, security, and integration testing.

## Features

### Frontend (Next.js)
- **Authentication**: Login, registration, and forgot password pages
- **Dashboard**: Main chat interface with real-time agent status monitoring
- **Chat Interface**: Interactive chat with specialized testing agents
- **Agent Status Panel**: Real-time monitoring of agent activity with visual indicators
- **Integrations**: Connect to various data sources (GitHub, Azure DevOps, databases, storage)
- **Indexing**: File upload and processing with contextual RAG indexing
- **Responsive Design**: Mobile-friendly interface with Tailwind CSS

### Backend (LangGraph + FastAPI)
- **Intelligent Agent Routing**: Supervisor agent that routes queries to specialized agents
- **Specialized Agents**:
  - Test Enhancement Agent
  - Test Compliance & Regulatory Agent
  - Test Performance Agent
  - Test Security Agent
  - Test Integration Agent
- **Contextual RAG**: Advanced document indexing with contextual embeddings and custom reranking
- **MongoDB Configuration**: Centralized configuration management with MongoDB
- **API Endpoints**: RESTful API for chat, file upload, and integration management

## Architecture

```
tau/
├── src/                    # Next.js Frontend
│   ├── app/                # App Router pages
│   │   ├── dashboard/      # Main dashboard with chat
│   │   ├── integrations/   # Integration management
│   │   ├── indexing/       # Document upload and indexing
│   │   ├── login/          # Authentication pages
│   │   ├── register/
│   │   └── forgot-password/
│   └── components/         # Reusable components
│       ├── layout/         # Layout components
│       └── chat/           # Chat and agent components
└── backend/                # LangGraph Backend
    ├── src/                # Main application code
    │   ├── agents/         # Specialized testing agents
    │   ├── graph.py        # LangGraph workflow definition
    │   ├── nodes/          # Graph nodes for processing
    │   ├── services/       # Configuration and indexing services
    │   ├── tools/          # RAG tools and retrievers
    │   └── utils/          # Utilities and helpers
    ├── database/           # MongoDB setup and configuration
    │   ├── docker-compose.yml      # Full MongoDB setup with Mongo Express
    │   ├── docker-compose-minimal.yml  # Minimal MongoDB setup
    │   └── presetup.js     # Initial database configuration
    ├── langgraph.json      # LangGraph configuration
    └── pyproject.toml      # Python dependencies
```

## Setup Instructions

### Prerequisites
- **Docker & Docker Compose** (for MongoDB)
- **Node.js 18+** and npm
- **Python 3.9+**
- **API Keys** for:
  - OpenAI (for LLM and embeddings)
  - Anthropic (optional, for alternative LLM)
  - Google (optional, for alternative LLM)

### Option 1: Local Setup (Recommended for Development)

#### Step 1: Clone and Navigate to Project
```bash
# Navigate to the tau directory
cd tau
```

#### Step 2: Set Up MongoDB with Docker

**Option A: Full Setup (with Mongo Express UI)**
```bash
cd backend/database
docker-compose up -d
```

**Option B: Minimal Setup (MongoDB only)**
```bash
cd backend/database
docker-compose -f docker-compose-minimal.yml up -d
```

**Option C: Using Database Management Script**
```bash
cd backend/database
python run_db.py start
```

**Verify MongoDB is running:**
```bash
# Check if MongoDB container is running
docker ps

# Alternative: Use the database management script
cd backend/database
python run_db.py status

# Access MongoDB (if using full setup with Mongo Express)
# Open http://localhost:8081 in your browser
# Username: Value of MONGO_EXPRESS_USERNAME in .env
# Password: Value of MONGO_EXPRESS_PASSWORD in .env
```

#### Step 3: Configure Environment Variables

```bash
cd backend
cp env.example .env
```

Edit `.env` and add your API keys and MongoDB credentials:
```env
# MongoDB Configuration
MONGO_DB_CONFIG=mongodb://user:pass@localhost:27017/tau_rag

# MongoDB Docker Credentials (for docker-compose)
MONGO_ROOT_USERNAME=
MONGO_ROOT_PASSWORD=
MONGO_DATABASE=tau_rag
MONGO_EXPRESS_USERNAME=
MONGO_EXPRESS_PASSWORD=

# Required API Keys
OPENAI_API_KEY=your_openai_api_key_here

# Optional API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here
GOOGLE_API_KEY=your_google_api_key_here
VOYAGE_API_KEY=your_voyage_api_key_here

# Optional: LangSmith for tracing
LANGCHAIN_API_KEY=your_langsmith_api_key_here
```

#### Step 4: Set Up Python Backend

```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .

# Verify setup
python verify_setup.py

# Run back end:
uvicorn api.main:app --reload --port 8001 


```

#### Step 5: Start LangGraph Backend

```bash
# Make sure you're in the backend directory with venv activated
langgraph dev
```

The LangGraph backend will be available at `http://localhost:8123`

#### Step 6: Set Up Frontend

```bash
# Open a new terminal and navigate to tau directory
cd tau

# Install dependencies
npm install

# Start the development server
npm run dev
```

The frontend will be available at `http://localhost:3000`

### Option 2: Quick Start Script

Create a `start.sh` (Linux/Mac) or `start.bat` (Windows) script:

**start.sh:**
```bash
#!/bin/bash
echo "🚀 Starting TAU Application..."

# Start MongoDB
echo "📊 Starting MongoDB..."
cd backend/database
docker-compose -f docker-compose-minimal.yml up -d
cd ../..

# Wait for MongoDB to be ready
echo "⏳ Waiting for MongoDB to be ready..."
sleep 10

# Start Backend
echo "🔧 Starting LangGraph Backend..."
cd backend
source venv/bin/activate
langgraph dev &
cd ..

# Wait for backend to be ready
echo "⏳ Waiting for backend to be ready..."
sleep 5

# Start Frontend
echo "🎨 Starting Frontend..."
npm run dev
```

**start.bat:**
```batch
@echo off
echo 🚀 Starting TAU Application...

REM Start MongoDB
echo 📊 Starting MongoDB...
cd backend\database
docker-compose -f docker-compose-minimal.yml up -d
cd ..\..

REM Wait for MongoDB to be ready
echo ⏳ Waiting for MongoDB to be ready...
timeout /t 10 /nobreak

REM Start Backend
echo 🔧 Starting LangGraph Backend...
cd backend
call venv\Scripts\activate
start "LangGraph Backend" langgraph dev
cd ..

REM Wait for backend to be ready
echo ⏳ Waiting for backend to be ready...
timeout /t 5 /nobreak

REM Start Frontend
echo 🎨 Starting Frontend...
npm run dev
```

### Verification Steps

#### 1. Check MongoDB Connection
```bash
cd backend
python verify_setup.py
```

Expected output:
```
🔍 Verifying MongoDB connection...
✅ MongoDB connection successful
🔍 Verifying configuration...
✅ System settings loaded
✅ Contextual settings loaded
✅ Integrations loaded
✅ Retriever configuration loaded
```

#### 2. Check Backend Health
```bash
# Test LangGraph endpoint
curl http://localhost:8123/health
```

#### 3. Check Frontend
- Open `http://localhost:3000` in your browser
- You should see the TAU login page

### Accessing the Application

1. **Frontend**: `http://localhost:3000`
   - Demo credentials: `demo@tau.com` / `demo123`

2. **MongoDB Express** (if using full setup): `http://localhost:8081`
   - Username: Value of `MONGO_EXPRESS_USERNAME` in .env
   - Password: Value of `MONGO_EXPRESS_PASSWORD` in .env

3. **LangGraph Backend**: `http://localhost:8123`

4. **API Documentation**: `http://localhost:8123/docs`

## Usage

### Getting Started

1. **Access the application**: Open `http://localhost:3000` in your browser
2. **Login**: Use the demo credentials:
   - Email: `demo@tau.com`
   - Password: `demo123`
3. **Start chatting**: Ask questions about testing strategies, compliance, or any testing-related topics

### Agent Types

- **Test Enhancement Agent**: Handles test improvement, optimization, and enhancement tasks
- **Test Compliance & Regulatory Agent**: Manages compliance, regulatory, and audit-related testing
- **Test Performance Agent**: Focuses on performance testing, load testing, and scalability
- **Test Security Agent**: Handles security testing, vulnerability assessment, and penetration testing
- **Test Integration Agent**: Manages integration testing, API testing, and system integration

### Features Overview

#### Chat Interface
- Real-time chat with intelligent agent routing
- Message history and session management
- Agent response with source attribution

#### Agent Status Panel
- Real-time agent activity monitoring
- Visual status indicators (green/yellow/red)
- Agent specialization information

#### Integrations
- Connect to GitHub repositories
- Azure DevOps integration
- Database connections (SQL/NoSQL)
- Azure Blob Storage
- SFTP servers

#### Document Indexing
- Upload multiple file formats (txt, csv, xlsx, json, md)
- **Contextual RAG processing** with enhanced retrieval
- Progress tracking and status monitoring
- Multi-index system with contextual embeddings and BM25
- Custom reranking (embedding-based, LLM-based, hybrid)

## Development

### Adding New Agents

1. **Create agent class** in `backend/src/agents/qa_agents.py`:
   ```python
   def create_new_test_agent(llm=None, tools=None):
       """Create New Test Agent"""
       if llm is None:
           llm = create_llm(temperature=0)
       
       system_prompt = "Your agent's system prompt..."
       
       return create_react_agent(
           llm, tools, 
           prompt=system_prompt, 
           name="New_Test_Agent",
           state_schema=GraphState
       )
   ```

2. **Update agent routing** in `backend/src/nodes/supervisor_nodes.py`
3. **Add to frontend agent display names** in `src/components/chat/AgentStatus.tsx`

### Customizing the UI

- **Styling**: Modify Tailwind classes in components
- **Colors**: Update the color scheme in `tailwind.config.ts`
- **Layout**: Modify components in `src/components/layout/`

### API Integration

The frontend communicates with the backend via REST API:
- `POST /chat` - Send chat messages
- `GET /agents/status` - Get agent status
- `POST /files/upload` - Upload files for indexing
- `GET /integrations/available` - Get available integrations

## Troubleshooting

### Common Issues

#### MongoDB Connection Failed
```bash
# Check if MongoDB container is running
docker ps

# Check MongoDB logs
docker logs tau_mongodb

# Restart MongoDB
docker-compose -f backend/database/docker-compose-minimal.yml restart
```

#### Backend Not Starting
```bash
# Check if virtual environment is activated
source backend/venv/bin/activate  # Linux/Mac
# or
backend\venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -e .

# Check environment variables
python verify_setup.py
```

#### Frontend Not Loading
```bash
# Check if Node.js is installed
node --version

# Clear npm cache
npm cache clean --force

# Reinstall dependencies
rm -rf node_modules package-lock.json
npm install
```

### Logs and Debugging

#### Backend Logs
```bash
# LangGraph logs are displayed in the terminal where you ran `langgraph dev`
# For more verbose logging, set DEBUG=true in .env
```

#### MongoDB Logs
```bash
docker logs tau_mongodb
```

#### Frontend Logs
```bash
# Check browser console for frontend errors
# Check terminal where you ran `npm run dev` for build errors
```

## Deployment

### Frontend Deployment
```bash
npm run build
npm start
```

### Backend Deployment
```bash
# For production, use a proper ASGI server
pip install uvicorn[standard]
uvicorn src.graph:app --host 0.0.0.0 --port 8000
```

### Environment Variables for Production
- Set `DEBUG=false`
- Configure proper MongoDB connection string
- Set up authentication and authorization
- Configure CORS for your domain

## Local Testing & Development

### RAG System Testing

Navigate to the parent directory for RAG testing:
```bash
cd ..  # Go to RAG directory (parent of tau/)
```

#### Environment Validation
```bash
# Check if environment is ready for contextual RAG
python run_indexing.py --validate-env
```

#### Contextual RAG Indexing
```bash
# Basic contextual indexing
python run_indexing.py --mode contextual

# With custom configuration
python run_indexing.py --mode contextual \
  --data ./my_documents \
  --persist ./my_contextual_indices \
  --enable-reranking \
  --rerank-method hybrid \
  --parallel-threads 10
```

### Available Test Commands

```bash
# View all options
python run_indexing.py --help

# Quick environment check
python run_indexing.py --validate-env

# Test with sample data
mkdir test_data
echo "This is a test document about machine learning." > test_data/sample.txt
python run_indexing.py --mode contextual --data ./test_data --enable-reranking --rerank-method hybrid
```

### Performance Testing

**Expected Improvements with Contextual RAG:**
- Pass@5: 80.92% → 86.37% (+5.45%)
- Pass@10: 87.15% → 92.81% (+5.66%) → 94.79% with reranking
- Pass@20: 90.06% → 93.78% (+3.72%) → 96.30% with reranking

### Contextual RAG Details

For comprehensive information about the contextual RAG implementation, including:
- Architecture details
- Custom reranking methods (embedding, LLM, hybrid)
- Configuration options
- Performance optimization
- Migration from classic RAG
- Troubleshooting guide

**📖 See: [Contextual RAG Implementation Guide](./CONTEXTUAL_RAG_GUIDE.md)**

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes following the existing code style
4. Test your changes using the commands above
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation and examples

---

**TAU - Intelligent Testing Solutions for Modern Development**
