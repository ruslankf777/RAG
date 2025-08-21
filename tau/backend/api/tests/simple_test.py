"""
Simple test for API endpoints
"""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import sys

# Add the src directory to Python path
backend_src = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(backend_src))

from services.config_service import get_config_service
from api.main import app

client = TestClient(app)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"


def test_database_configs():
    """Test database configs endpoint"""
    response = client.get("/database/configs")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)


def test_integration_configs():
    """Test integration configs endpoint"""
    response = client.get("/database/integrations")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)


def test_indexing_status():
    """Test indexing status endpoint"""
    response = client.get("/indexing/status")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "document_count" in data


def test_indexing_config():
    """Test indexing config endpoint"""
    response = client.get("/indexing/config")
    assert response.status_code == 200
    data = response.json()
    assert "system_settings" in data
    assert "contextual_settings" in data
    assert "paths" in data


def test_config_service():
    """Test ConfigService functionality"""
    config_service = get_config_service()
    
    # Test basic functionality
    assert config_service is not None
    
    # Test getting system settings
    system_settings = config_service.get_system_settings()
    assert system_settings is not None
    assert hasattr(system_settings, 'supported_file_types')
    
    # Test getting contextual settings
    contextual_settings = config_service.get_contextual_settings()
    assert contextual_settings is not None
    assert hasattr(contextual_settings, 'enabled')
    
    # Test getting integrations
    integrations = config_service.get_all_integrations()
    assert isinstance(integrations, list)
    
    # Test path resolution
    persist_dir = config_service.persist_directory
    assert persist_dir is not None
    assert "chroma_db_contextual" in persist_dir


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"]) 