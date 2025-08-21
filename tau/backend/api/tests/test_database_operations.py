"""
Integration tests specifically for database operations and persistence
"""

import time
import sqlite3
from pathlib import Path

import pytest


class TestDatabasePersistence:
    """Test that indexing operations actually persist data correctly"""
    
    def test_indexing_creates_chroma_database(self, client, sample_files, test_persist_dir):
        """Test that indexing creates ChromaDB files"""
        # Start indexing operation
        response = client.post(
            "/indexing/upload",
            files=sample_files,
            data={"mode": "contextual", "force": True}
        )
        
        operation_id = response.json()["operation_id"]
        
        # Wait for completion
        self._wait_for_completion(client, operation_id)
        
        # Check for ChromaDB files
        chroma_files = list(test_persist_dir.glob("**/chroma.sqlite3"))
        assert len(chroma_files) > 0, "No ChromaDB files created"
        
        # Verify database is not empty
        for db_file in chroma_files:
            self._verify_chroma_database_content(db_file)
    
    def test_bm25_index_creation(self, client, sample_files, test_persist_dir):
        """Test that BM25 index files are created"""
        response = client.post(
            "/indexing/upload",
            files=sample_files,
            data={"mode": "contextual", "force": True}
        )
        
        operation_id = response.json()["operation_id"]
        self._wait_for_completion(client, operation_id)
        
        # Check for BM25 files
        bm25_files = list(test_persist_dir.glob("**/bm25_*.pkl"))
        assert len(bm25_files) > 0, "No BM25 index files created"
        
        # Verify BM25 files are not empty
        for bm25_file in bm25_files:
            assert bm25_file.stat().st_size > 0, f"BM25 file {bm25_file} is empty"
    
    def test_contextual_vs_classic_database_differences(self, client, sample_files, test_persist_dir):
        """Test that contextual and classic modes create different database structures"""
        # Test classic mode
        classic_response = client.post(
            "/indexing/upload",
            files=sample_files,
            data={"mode": "classic", "force": True}
        )
        classic_operation_id = classic_response.json()["operation_id"]
        self._wait_for_completion(client, classic_operation_id)
        
        # Capture classic files
        classic_files = set(test_persist_dir.glob("**/*"))
        
        # Clean up for contextual test
        import shutil
        shutil.rmtree(test_persist_dir, ignore_errors=True)
        test_persist_dir.mkdir(exist_ok=True)
        
        # Test contextual mode
        contextual_response = client.post(
            "/indexing/upload",
            files=sample_files,
            data={"mode": "contextual", "force": True}
        )
        contextual_operation_id = contextual_response.json()["operation_id"]
        self._wait_for_completion(client, contextual_operation_id)
        
        # Capture contextual files
        contextual_files = set(test_persist_dir.glob("**/*"))
        
        # Verify different structures
        # Contextual mode should have additional files for contextual indexing
        assert len(contextual_files) > 0, "No files created for contextual mode"
        
        # Look for contextual-specific patterns
        contextual_patterns = list(test_persist_dir.glob("**/*contextual*"))
        assert len(contextual_patterns) > 0, "No contextual-specific files found"
    
    def test_reranking_configuration_persistence(self, client, sample_files):
        """Test different reranking configurations"""
        rerank_methods = ["embedding", "llm", "hybrid"]
        
        for method in rerank_methods:
            response = client.post(
                "/indexing/upload",
                files=sample_files,
                data={
                    "mode": "contextual",
                    "enable_reranking": True,
                    "rerank_method": method,
                    "force": True
                }
            )
            
            operation_id = response.json()["operation_id"]
            self._wait_for_completion(client, operation_id)
            
            # Verify operation completed successfully
            status = client.get(f"/indexing/status/{operation_id}").json()
            assert status["status"] == "completed", f"Reranking method {method} failed"
    
    def _wait_for_completion(self, client, operation_id, timeout=30):
        """Wait for operation to complete"""
        for _ in range(timeout):
            status_response = client.get(f"/indexing/status/{operation_id}")
            status_data = status_response.json()
            
            if status_data["status"] == "completed":
                return status_data
            elif status_data["status"] == "failed":
                pytest.fail(f"Operation failed: {status_data.get('error_message')}")
            
            time.sleep(1)
        
        pytest.fail(f"Operation {operation_id} timed out")
    
    def _verify_chroma_database_content(self, db_file: Path):
        """Verify ChromaDB contains expected data"""
        try:
            conn = sqlite3.connect(str(db_file))
            cursor = conn.cursor()
            
            # Check for standard ChromaDB tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            expected_tables = ["collections", "embeddings"]  # Basic ChromaDB structure
            for table in expected_tables:
                if table in tables:
                    # Check table has data
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    assert count > 0, f"Table {table} is empty"
                    break
            else:
                # If standard tables not found, just verify database is not empty
                cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
                table_count = cursor.fetchone()[0]
                assert table_count > 0, "Database has no tables"
            
            conn.close()
            
        except sqlite3.Error as e:
            pytest.fail(f"Failed to verify database {db_file}: {e}")


class TestMigrationOperations:
    """Test migration from classic to contextual RAG"""
    
    def test_migration_preserves_data(self, client, sample_files, test_persist_dir):
        """Test that migration preserves existing data"""
        # First, create classic index
        response = client.post(
            "/indexing/upload",
            files=sample_files,
            data={"mode": "classic", "force": True}
        )
        
        classic_operation_id = response.json()["operation_id"]
        self._wait_for_completion(client, classic_operation_id)
        
        # Capture file count before migration
        files_before = list(test_persist_dir.glob("**/*"))
        files_before_count = len([f for f in files_before if f.is_file()])
        
        # Perform migration
        migration_response = client.post(
            "/indexing/migrate",
            data={"force": True}
        )
        
        migration_operation_id = migration_response.json()["operation_id"]
        self._wait_for_completion(client, migration_operation_id)
        
        # Verify migration result
        files_after = list(test_persist_dir.glob("**/*"))
        files_after_count = len([f for f in files_after if f.is_file()])
        
        # Should have additional files after migration (contextual files)
        assert files_after_count >= files_before_count, "Migration lost files"
        
        # Look for contextual migration indicators
        contextual_files = list(test_persist_dir.glob("**/*contextual*"))
        assert len(contextual_files) > 0, "No contextual files created during migration"
    
    def _wait_for_completion(self, client, operation_id, timeout=60):
        """Wait for operation to complete (longer timeout for migration)"""
        for _ in range(timeout):
            status_response = client.get(f"/indexing/status/{operation_id}")
            if status_response.status_code != 200:
                time.sleep(1)
                continue
                
            status_data = status_response.json()
            
            if status_data["status"] == "completed":
                return status_data
            elif status_data["status"] == "failed":
                pytest.fail(f"Operation failed: {status_data.get('error_message')}")
            
            time.sleep(1)
        
        pytest.fail(f"Operation {operation_id} timed out")


class TestConcurrentDatabaseOperations:
    """Test concurrent database operations"""
    
    def test_concurrent_indexing_operations(self, client, sample_files):
        """Test multiple concurrent indexing operations don't corrupt data"""
        operation_ids = []
        
        # Start multiple operations with different configurations
        configs = [
            {"mode": "classic", "force": True},
            {"mode": "contextual", "enable_reranking": False, "force": True},
            {"mode": "contextual", "enable_reranking": True, "rerank_method": "embedding", "force": True}
        ]
        
        for config in configs:
            response = client.post("/indexing/upload", files=sample_files, data=config)
            assert response.status_code == 200
            operation_ids.append(response.json()["operation_id"])
        
        # Wait for all operations to complete
        completed_operations = []
        for operation_id in operation_ids:
            for _ in range(60):  # 60 second timeout
                status_response = client.get(f"/indexing/status/{operation_id}")
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    if status_data["status"] in ["completed", "failed"]:
                        completed_operations.append((operation_id, status_data))
                        break
                time.sleep(1)
        
        # Verify all operations completed
        assert len(completed_operations) == len(operation_ids), "Some operations didn't complete"
        
        # Verify no operations failed
        failed_operations = [op for op_id, op in completed_operations if op["status"] == "failed"]
        assert len(failed_operations) == 0, f"Operations failed: {failed_operations}"


class TestDatabaseConfigValidation:
    """Test database configuration validation"""
    
    def test_sql_connection_string_validation(self, client):
        """Test SQL connection string format validation"""
        test_cases = [
            {
                "config": {
                    "name": "Valid SQLite",
                    "connection_string": "sqlite:///test.db",
                    "database_name": "test",
                    "config_type": "sql"
                },
                "should_pass": True
            },
            {
                "config": {
                    "name": "Valid PostgreSQL",
                    "connection_string": "postgresql://user:pass@localhost:5432/db",
                    "database_name": "test",
                    "config_type": "sql"
                },
                "should_pass": True
            },
            {
                "config": {
                    "name": "Invalid SQL",
                    "connection_string": "not-a-valid-connection-string",
                    "database_name": "test",
                    "config_type": "sql"
                },
                "should_pass": False
            }
        ]
        
        for case in test_cases:
            response = client.post("/database/test", json=case["config"])
            
            if case["should_pass"]:
                assert response.status_code == 200, f"Valid config rejected: {case['config']}"
                assert response.json()["status"] == "success"
            else:
                assert response.status_code == 400, f"Invalid config accepted: {case['config']}"
    
    def test_mongodb_connection_string_validation(self, client):
        """Test MongoDB connection string format validation"""
        test_cases = [
            {
                "config": {
                    "name": "Valid MongoDB",
                    "connection_string": "mongodb://localhost:27017",
                    "database_name": "test",
                    "config_type": "mongodb"
                },
                "should_pass": True
            },
            {
                "config": {
                    "name": "Valid MongoDB SRV",
                    "connection_string": "mongodb+srv://user:pass@cluster.mongodb.net",
                    "database_name": "test",
                    "config_type": "mongodb"
                },
                "should_pass": True
            },
            {
                "config": {
                    "name": "Invalid MongoDB",
                    "connection_string": "not-mongodb://invalid",
                    "database_name": "test",
                    "config_type": "mongodb"
                },
                "should_pass": False
            }
        ]
        
        for case in test_cases:
            response = client.post("/database/test", json=case["config"])
            
            if case["should_pass"]:
                assert response.status_code == 200, f"Valid MongoDB config rejected: {case['config']}"
                assert response.json()["status"] == "success"
            else:
                assert response.status_code == 400, f"Invalid MongoDB config accepted: {case['config']}"