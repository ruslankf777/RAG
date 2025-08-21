"""
Utilities for cleaning up test data and validation
"""

import os
import shutil
from pathlib import Path
from typing import List

import pytest

def cleanup_test_directories(base_paths: List[Path]):
    """Clean up test directories and their contents"""
    for path in base_paths:
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)

def cleanup_chroma_databases(data_dir: Path):
    """Clean up ChromaDB test databases"""
    chroma_patterns = [
        "chroma_db*",
        "*.sqlite3",
        "*.bin",
        "*.pkl",
        "*.json"
    ]
    
    for pattern in chroma_patterns:
        for file_path in data_dir.glob(f"**/{pattern}"):
            try:
                if file_path.is_file():
                    file_path.unlink()
                elif file_path.is_dir():
                    shutil.rmtree(file_path, ignore_errors=True)
            except (OSError, PermissionError):
                pass  # Ignore cleanup errors

def validate_database_cleanup(persist_dir: Path):
    """Validate that test databases are properly cleaned up"""
    database_files = list(persist_dir.glob("**/*.sqlite3"))
    vector_files = list(persist_dir.glob("**/*.bin"))
    
    assert len(database_files) == 0, f"Database files not cleaned up: {database_files}"
    assert len(vector_files) == 0, f"Vector files not cleaned up: {vector_files}"

class TestDataCleanup:
    """Test the cleanup utilities themselves"""
    
    def test_cleanup_test_directories(self, tmp_path):
        """Test directory cleanup utility"""
        # Create test directories
        test_dirs = [
            tmp_path / "test1",
            tmp_path / "test2" / "nested",
            tmp_path / "test3"
        ]
        
        for test_dir in test_dirs:
            test_dir.mkdir(parents=True, exist_ok=True)
            (test_dir / "test_file.txt").write_text("test content")
        
        # Cleanup
        cleanup_test_directories([tmp_path / "test1", tmp_path / "test2", tmp_path / "test3"])
        
        # Verify cleanup
        for test_dir in test_dirs:
            if "nested" not in str(test_dir):  # Only check top-level dirs
                assert not test_dir.exists(), f"Directory {test_dir} was not cleaned up"
    
    def test_cleanup_chroma_databases(self, tmp_path):
        """Test ChromaDB cleanup utility"""
        # Create mock database files
        db_files = [
            tmp_path / "chroma.sqlite3",
            tmp_path / "data.bin",
            tmp_path / "metadata.pkl",
            tmp_path / "config.json",
            tmp_path / "chroma_db" / "collection.bin"
        ]
        
        for db_file in db_files:
            db_file.parent.mkdir(parents=True, exist_ok=True)
            if db_file.suffix == "":  # Directory
                db_file.mkdir(exist_ok=True)
            else:  # File
                db_file.write_text("mock data")
        
        # Cleanup
        cleanup_chroma_databases(tmp_path)
        
        # Verify cleanup
        for db_file in db_files:
            assert not db_file.exists(), f"Database file {db_file} was not cleaned up"

@pytest.fixture(autouse=True)
def auto_cleanup_after_tests(request, test_persist_dir):
    """Automatically clean up after each test"""
    yield  # Run the test
    
    # Cleanup after test completion
    try:
        cleanup_chroma_databases(test_persist_dir)
        
        # Clean up any temporary directories created during testing
        temp_patterns = ["tau_test_*", "*_test_indices_*"]
        for pattern in temp_patterns:
            for temp_path in Path("/tmp").glob(pattern):
                if temp_path.is_dir():
                    shutil.rmtree(temp_path, ignore_errors=True)
                    
    except Exception as e:
        # Don't fail tests due to cleanup issues, but log them
        print(f"Cleanup warning: {e}")

def ensure_clean_test_environment():
    """Ensure test environment is clean before running tests"""
    # Check for existing test files that might interfere
    test_patterns = [
        Path.cwd() / "data" / "chroma_db_*",
        Path.cwd() / "data" / "test_*",
        Path("/tmp") / "tau_test_*"
    ]
    
    for pattern in test_patterns:
        parent = pattern.parent
        if parent.exists():
            for path in parent.glob(pattern.name):
                if path.is_dir():
                    shutil.rmtree(path, ignore_errors=True)
                elif path.is_file():
                    path.unlink(missing_ok=True)

# Test environment validation
def test_environment_isolation():
    """Ensure tests run in isolated environment"""
    # Check that we're not using production data directories
    current_dir = Path.cwd()
    
    # Ensure we're not accidentally using production persistence directories
    production_indicators = [
        "production",
        "prod",
        ".env.production"
    ]
    
    for indicator in production_indicators:
        assert indicator not in str(current_dir).lower(), \
            f"Test running in production-like environment: {current_dir}"
    
    # Ensure test environment variables are set
    assert os.getenv("TEST_MODE") == "true", "TEST_MODE environment variable not set"