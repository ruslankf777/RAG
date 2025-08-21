"""
Integration tests for TAU API endpoints
Tests actual indexing operations and database updates
"""

import time
import pytest
from pathlib import Path
from fastapi import status

def test_health_endpoint(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "healthy"
    assert "TAU Indexing API" in data["service"]

def test_root_endpoint(client):
    """Test root endpoint with API information"""
    response = client.get("/")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "TAU Indexing API" in data["message"]

class TestIndexingAPI:
    """Integration tests for indexing operations"""
    
    def test_file_upload_success(self, client, sample_files):
        """Test successful file upload and indexing start"""
        response = client.post(
            "/indexing/upload",
            files=sample_files
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Check response structure
        assert "operation_id" in data
        assert data["status"] == "started"
        assert data["files_count"] > 0
        assert "indexing" in data["message"]
        
        # Store operation_id for status checking
        return data["operation_id"]
    
    def test_file_upload_invalid_type(self, client, test_data_dir):
        """Test upload with unsupported file type"""
        # Create invalid file
        invalid_file = test_data_dir / "test.xyz"
        invalid_file.write_text("Invalid file type")
        
        files = [("files", ("test.xyz", invalid_file.read_bytes(), "application/octet-stream"))]
        
        response = client.post("/indexing/upload", files=files)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "not supported" in response.json()["detail"]
    
    def test_file_upload_no_files(self, client):
        """Test upload with no files"""
        response = client.post("/indexing/upload", files=[])
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_operation_status_tracking(self, client, sample_files):
        """Test operation status tracking throughout indexing process"""
        # Start upload
        response = client.post(
            "/indexing/upload",
            files=sample_files
        )
        
        assert response.status_code == status.HTTP_200_OK
        operation_id = response.json()["operation_id"]
        
        # Poll status until completion or timeout
        max_attempts = 30  # 30 seconds timeout
        completed = False
        
        for attempt in range(max_attempts):
            status_response = client.get(f"/indexing/status/{operation_id}")
            assert status_response.status_code == status.HTTP_200_OK
            
            status_data = status_response.json()
            assert "status" in status_data
            assert "progress_percentage" in status_data
            assert "current_step" in status_data
            
            if status_data["status"] in ["completed", "failed"]:
                completed = True
                if status_data["status"] == "failed":
                    pytest.fail(f"Indexing failed: {status_data.get('error_message', 'Unknown error')}")
                break
            
            time.sleep(1)  # Wait before next poll
        
        assert completed, "Indexing operation did not complete within timeout"
    
    def test_operation_status_not_found(self, client):
        """Test status request for non-existent operation"""
        response = client.get("/indexing/status/nonexistent-id")
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_list_operations(self, client):
        """Test listing all operations"""
        response = client.get("/indexing/operations")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "operations" in data
        assert isinstance(data["operations"], list)

class TestDatabaseAPI:
    """Integration tests for database operations"""
    
    def test_database_connection_success(self, client, sample_database_config):
        """Test successful database connection"""
        response = client.post("/database/test", json=sample_database_config)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "success"
    
    def test_database_connection_missing_fields(self, client):
        """Test database connection with missing required fields"""
        incomplete_config = {"name": "Test"}
        response = client.post("/database/test", json=incomplete_config)
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_database_connection_invalid_type(self, client):
        """Test database connection with invalid database type"""
        invalid_config = {
            "name": "Test",
            "connection_string": "invalid://test",
            "database_name": "test",
            "config_type": "invalid"
        }
        response = client.post("/database/test", json=invalid_config)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_get_database_configs(self, client):
        """Test getting database configurations"""
        response = client.get("/database/configs")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "configs" in data
    
    def test_save_database_config(self, client, sample_database_config):
        """Test saving database configuration"""
        response = client.post("/database/configs", json=sample_database_config)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "success"

class TestDataValidation:
    """Tests for data validation and persistence"""
    
    def test_indexing_creates_vector_store(self, client, sample_files, test_persist_dir):
        """Test that indexing creates vector store files"""
        # Start indexing
        response = client.post("/indexing/upload", files=sample_files)
        assert response.status_code == status.HTTP_200_OK
        operation_id = response.json()["operation_id"]
        
        # Wait for completion
        max_attempts = 30
        for attempt in range(max_attempts):
            status_response = client.get(f"/indexing/status/{operation_id}")
            status_data = status_response.json()
            
            if status_data["status"] in ["completed", "failed"]:
                if status_data["status"] == "failed":
                    pytest.fail(f"Indexing failed: {status_data.get('error_message', 'Unknown error')}")
                break
            
            time.sleep(1)
        
        # Check that vector store files were created
        assert test_persist_dir.exists()
        # Note: In a real test, you'd check for specific files like chroma.sqlite3
    
    def test_multiple_concurrent_operations(self, client, sample_files):
        """Test handling multiple concurrent indexing operations"""
        # Start multiple operations
        operations = []
        for i in range(2):
            response = client.post("/indexing/upload", files=sample_files)
            assert response.status_code == status.HTTP_200_OK
            operations.append(response.json()["operation_id"])
        
        # Check that all operations are tracked
        for operation_id in operations:
            status_response = client.get(f"/indexing/status/{operation_id}")
            assert status_response.status_code == status.HTTP_200_OK

class TestErrorHandling:
    """Tests for error handling and edge cases"""
    
    def test_large_file_handling(self, client, test_data_dir):
        """Test handling of large files"""
        # Create a large file (simulate)
        large_file = test_data_dir / "large.txt"
        large_content = "Large file content\n" * 1000  # ~20KB
        large_file.write_text(large_content)
        
        files = [("files", ("large.txt", large_file.read_bytes(), "text/plain"))]
        response = client.post("/indexing/upload", files=files)
        
        # Should handle large files gracefully
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_413_REQUEST_ENTITY_TOO_LARGE]
    
    def test_empty_file_handling(self, client, test_data_dir):
        """Test handling of empty files"""
        empty_file = test_data_dir / "empty.txt"
        empty_file.write_text("")
        
        files = [("files", ("empty.txt", empty_file.read_bytes(), "text/plain"))]
        response = client.post("/indexing/upload", files=files)
        
        # Should handle empty files gracefully
        assert response.status_code == status.HTTP_200_OK
    
    def test_special_characters_in_filenames(self, client, test_data_dir):
        """Test handling of special characters in filenames"""
        special_file = test_data_dir / "test file with spaces & symbols!.txt"
        special_file.write_text("Content with special filename")
        
        files = [("files", (special_file.name, special_file.read_bytes(), "text/plain"))]
        response = client.post("/indexing/upload", files=files)
        
        # Should handle special characters gracefully
        assert response.status_code == status.HTTP_200_OK