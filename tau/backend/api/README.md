# TAU Indexing API

Production-ready FastAPI server for document indexing and database operations.

## Architecture

```
tau/backend/api/
├── main.py              # FastAPI application
├── models/              # Pydantic models
│   ├── indexing.py      # Indexing operation models
│   └── database.py      # Database connection models
└── routes/              # API endpoints
    ├── indexing.py      # File upload & indexing
    └── database.py      # Database connections
```

## Features

### Document Indexing
- **File Upload**: Support for .txt, .md, .pdf, .docx, .csv, .json, .xlsx
- **Contextual RAG**: Advanced indexing with 6-7% accuracy improvement
- **Background Processing**: Async indexing with progress tracking
- **Reranking**: Embedding, LLM, or hybrid reranking methods

### Database Operations
- **Connection Testing**: Validate SQL and MongoDB connections
- **Configuration Management**: Save and retrieve database configs

## Quick Start

### 1. Install Dependencies
```bash
cd tau/backend
pip install -e ../../  # Install from pyproject.toml
```

### 2. Environment Setup
```bash
cp env.example .env
# Add your API keys to .env
```

### 3. Start the Server
```bash
python -m api.main
# or
uvicorn api.main:app --reload --port 8001
```

The API will be available at `http://localhost:8001`

### 4. View Documentation
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## Testing

### Run Tests
```bash
# From the api directory
cd tau/backend/api

# Check dependencies
python tests/run_tests.py --check-deps

# Run basic tests
python tests/run_tests.py --basic

# Run all tests
python tests/run_tests.py --all

# Or use pytest directly
pytest tests/ -v
```

### Test Structure
```
api/tests/
├── conftest.py              # Test fixtures and setup
├── test_api_integration.py  # Main API endpoint tests
├── test_database_operations.py  # Database persistence tests
├── test_cleanup_utils.py    # Cleanup utilities tests
├── run_tests.py            # Convenient test runner
└── pytest.ini             # Test configuration
```

## API Endpoints

### Health Check
```http
GET /health
```

### File Upload & Indexing
```http
POST /indexing/upload
Content-Type: multipart/form-data

files: [file1.pdf, file2.txt]
mode: "contextual" (optional)
enable_reranking: true (optional)
rerank_method: "hybrid" (optional)
```

### Check Operation Status
```http
GET /indexing/status/{operation_id}
```

### Database Connection Test
```http
POST /database/test
Content-Type: application/json

{
  "name": "My Database",
  "connection_string": "postgresql://user:pass@localhost/db",
  "database_name": "mydb",
  "config_type": "sql"
}
```

## Usage Examples

### Upload Files
```python
import requests

files = [
    ('files', open('document1.pdf', 'rb')),
    ('files', open('document2.txt', 'rb'))
]

response = requests.post(
    'http://localhost:8001/indexing/upload',
    files=files,
    data={
        'mode': 'contextual',
        'enable_reranking': True,
        'rerank_method': 'hybrid'
    }
)

operation_id = response.json()['operation_id']
```

### Check Status
```python
status = requests.get(f'http://localhost:8001/indexing/status/{operation_id}')
print(status.json())
```

### Test Database
```python
config = {
    "name": "Production DB",
    "connection_string": "postgresql://user:pass@localhost/db",
    "database_name": "production",
    "config_type": "sql"
}

result = requests.post('http://localhost:8001/database/test', json=config)
print(result.json())
```

## Configuration

### Supported File Types
- Text: `.txt`, `.md`
- Documents: `.pdf`, `.docx`, `.doc`
- Data: `.csv`, `.json`, `.xlsx`

### Indexing Modes
- **Classic**: Standard vector retrieval
- **Contextual**: Enhanced with contextual embeddings (+6-7% accuracy)

### Reranking Methods
- **Embedding**: Fast, embedding-based reranking
- **LLM**: More accurate, LLM-based reranking
- **Hybrid**: Balanced approach (recommended)

## Integration with Next.js

### API Client Example
```typescript
// lib/api-client.ts
const API_BASE = 'http://localhost:8001';

export async function uploadFiles(files: File[], options = {}) {
  const formData = new FormData();
  files.forEach(file => formData.append('files', file));
  
  Object.entries(options).forEach(([key, value]) => {
    formData.append(key, String(value));
  });

  const response = await fetch(`${API_BASE}/indexing/upload`, {
    method: 'POST',
    body: formData,
  });
  
  return response.json();
}

export async function getOperationStatus(operationId: string) {
  const response = await fetch(`${API_BASE}/indexing/status/${operationId}`);
  return response.json();
}
```

## Development

### Project Structure
The API follows clean architecture principles:
- **Models**: Data validation and serialization
- **Routes**: HTTP endpoint handlers
- **Services**: Business logic (reuses existing `src/services/`)

### Adding New Endpoints
1. Create model in `models/`
2. Add route handler in `routes/`
3. Include router in `main.py`

### Error Handling
All endpoints include proper error handling with:
- Input validation (Pydantic)
- HTTP status codes
- Detailed error messages
- Global exception handling

## Production Deployment

### Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml .
RUN pip install -e .

COPY tau/backend/api/ ./api/
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

### Environment Variables
```env
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
VOYAGE_AI_API_KEY=your_key_here
CONTEXTUAL_MODE_ENABLED=true
```

## Testing

### Manual Testing
Use the interactive docs at `/docs` to test all endpoints.

### Integration Testing
The API integrates with existing TAU services:
- `src/services/indexing_service.py` for indexing operations
- `src/tools/config.py` for database configurations

This ensures consistency with the LangGraph backend while providing a clean REST API for the frontend.