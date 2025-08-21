"""
Pytest configuration and fixtures for API integration tests
"""

import os
import tempfile
import shutil
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient

# Add paths for imports
import sys
sys.path.append(str(Path(__file__).parent.parent.parent / "src"))  # backend/src
sys.path.append(str(Path(__file__).parent.parent))  # backend/api

# Import the routers directly using absolute imports
try:
    from routes.indexing import router as indexing_router
    from routes.database import router as database_router
except ImportError:
    # Fallback for test environment
    import importlib.util
    spec = importlib.util.spec_from_file_location("indexing", Path(__file__).parent.parent / "routes" / "indexing.py")
    indexing_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(indexing_module)
    indexing_router = indexing_module.router
    
    spec = importlib.util.spec_from_file_location("database", Path(__file__).parent.parent / "routes" / "database.py")
    database_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(database_module)
    database_router = database_module.router

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Create test app
app = FastAPI(
    title="TAU Indexing API Test",
    description="Test API for document indexing and database operations",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Include routers
app.include_router(indexing_router)
app.include_router(database_router)

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "TAU Indexing API", "version": "1.0.0"}

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "TAU Indexing API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

@pytest.fixture
def client() -> TestClient:
    """FastAPI test client"""
    return TestClient(app)

@pytest.fixture
def test_data_dir() -> Generator[Path, None, None]:
    """Create temporary directory with test data files"""
    temp_dir = Path(tempfile.mkdtemp(prefix="tau_test_"))
    
    # Create test files
    test_files = {
        "test_document.txt": "This is a test document about machine learning and AI technologies.",
        "test_data.csv": "name,description\nTest,Sample test data for indexing",
        "test_markdown.md": "# Test Document\n\nThis is markdown content for testing indexing.",
        "test_json.json": '{"title": "Test JSON", "content": "JSON document for testing"}',
    }
    
    for filename, content in test_files.items():
        (temp_dir / filename).write_text(content, encoding='utf-8')
    
    yield temp_dir
    
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture
def test_persist_dir() -> Generator[Path, None, None]:
    """Create temporary directory for test indices"""
    temp_dir = Path(tempfile.mkdtemp(prefix="tau_test_indices_"))
    yield temp_dir
    
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)

@pytest.fixture(autouse=True)
def setup_test_env(monkeypatch, test_persist_dir):
    """Set up test environment variables"""
    # Use test directories
    monkeypatch.setenv("TEST_MODE", "true")
    monkeypatch.setenv("PERSIST_DIRECTORY", str(test_persist_dir))
    
    # Mock API keys if not set
    if not os.getenv("OPENAI_API_KEY"):
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    if not os.getenv("ANTHROPIC_API_KEY"):
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

@pytest.fixture
def sample_database_config():
    """Sample database configuration for testing"""
    return {
        "name": "Test Database",
        "connection_string": "sqlite:///test.db",
        "database_name": "testdb",
        "config_type": "sql"
    }

@pytest.fixture
def sample_files(test_data_dir):
    """Generate sample files for upload testing"""
    files = []
    for file_path in test_data_dir.glob("*"):
        if file_path.is_file():
            files.append(("files", (file_path.name, file_path.read_bytes(), "text/plain")))
    return files