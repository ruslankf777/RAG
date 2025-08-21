#!/usr/bin/env python3
"""
RAG System Embedding Verification Script

This script comprehensively verifies that documents in the RAG system were properly
embedded and not just indexed. It tests both classic and contextual embedding systems.
"""

import os
import sys
import sqlite3
import pickle
import json
import numpy as np
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import warnings
warnings.filterwarnings("ignore")

# Try to import chromadb, fallback if not available
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    print("Warning: chromadb not available, vector search tests will be skipped")

class EmbeddingVerifier:
    """Comprehensive embedding verification for RAG systems"""
    
    def __init__(self):
        self.base_path = Path("./data")
        self.classic_db_path = self.base_path / "chroma_db"
        self.contextual_db_path = self.base_path / "chroma_db_contextual"
        
        # Initialize results structure
        self.verification_results = {
            "classic": {
                "db_exists": False,
                "file_sizes": {},
                "vector_count": 0,
                "embedding_dimensions": 0,
                "sample_embeddings": [],
                "bm25_docs_count": 0,
                "db_integrity": False,
                "vector_search_test": False,
                "similarity_test": False
            },
            "contextual": {
                "db_exists": False,
                "file_sizes": {},
                "vector_count": 0,
                "embedding_dimensions": 0,
                "sample_embeddings": [],
                "bm25_docs_count": 0,
                "contextual_docs_count": 0,
                "db_integrity": False,
                "vector_search_test": False,
                "similarity_test": False
            }
        }
    
    def verify_file_sizes(self, db_path: Path, db_type: str) -> Dict[str, int]:
        """Verify database file sizes indicate actual data"""
        print(f"\nChecking file sizes for {db_type} database...")
        
        file_sizes = {}
        
        if not db_path.exists():
            print(f"ERROR: Database path does not exist: {db_path}")
            return file_sizes
        
        # Check main database files
        for file_path in db_path.rglob("*"):
            if file_path.is_file():
                size = file_path.stat().st_size
                relative_path = file_path.relative_to(db_path)
                file_sizes[str(relative_path)] = size
                
                # Analyze important files
                if file_path.name == "data_level0.bin":
                    if size > 50_000_000:  # > 50MB suggests embeddings
                        print(f"GOOD: Vector index file is substantial: {size:,} bytes")
                    else:
                        print(f"WARNING: Vector index file is small: {size:,} bytes")
                        
                elif file_path.name == "chroma.sqlite3":
                    if size > 1_000_000:  # > 1MB suggests metadata
                        print(f"GOOD: SQLite database is substantial: {size:,} bytes")
                    else:
                        print(f"WARNING: SQLite database is small: {size:,} bytes")
                        
                elif file_path.name.endswith(".pkl"):
                    print(f"INFO: Pickle file {file_path.name}: {size:,} bytes")
        
        self.verification_results[db_type]["file_sizes"] = file_sizes
        self.verification_results[db_type]["db_exists"] = True
        return file_sizes
    
    def verify_sqlite_metadata(self, db_path: Path, db_type: str) -> Tuple[int, int]:
        """Verify SQLite database contains embedding metadata"""
        print(f"\n🔍 Checking SQLite metadata for {db_type} database...")
        
        sqlite_path = db_path / "chroma.sqlite3"
        if not sqlite_path.exists():
            print(f"❌ SQLite database not found: {sqlite_path}")
            return 0, 0
        
        try:
            conn = sqlite3.connect(str(sqlite_path))
            cursor = conn.cursor()
            
            # Get table names
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            print(f"📋 Found tables: {[table[0] for table in tables]}")
            
            # Check embeddings table
            vector_count = 0
            embedding_dimensions = 0
            
            for table_name, in tables:
                if 'embedding' in table_name.lower():
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    print(f"📊 {table_name}: {count} records")
                    vector_count = max(vector_count, count)
                    
                    # Try to get embedding dimensions
                    cursor.execute(f"SELECT embedding FROM {table_name} LIMIT 1")
                    row = cursor.fetchone()
                    if row and row[0]:
                        try:
                            # Embedding might be stored as JSON or blob
                            if isinstance(row[0], str):
                                embedding = json.loads(row[0])
                            else:
                                embedding = pickle.loads(row[0])
                            embedding_dimensions = len(embedding)
                            print(f"📐 Embedding dimensions: {embedding_dimensions}")
                        except:
                            print("⚠️  Could not parse embedding format")
            
            conn.close()
            
            self.verification_results[db_type]["vector_count"] = vector_count
            self.verification_results[db_type]["embedding_dimensions"] = embedding_dimensions
            
            if vector_count > 0:
                print(f"✅ Found {vector_count} embeddings")
                self.verification_results[db_type]["db_integrity"] = True
            else:
                print("❌ No embeddings found in database")
            
            return vector_count, embedding_dimensions
            
        except Exception as e:
            print(f"❌ Error checking SQLite database: {e}")
            return 0, 0
    
    def verify_bm25_files(self, db_path: Path, db_type: str) -> int:
        """Verify BM25 pickle files contain document data"""
        print(f"\n🔍 Checking BM25 files for {db_type} database...")
        
        bm25_count = 0
        
        # Check standard BM25 files
        bm25_docs_path = db_path / "bm25_documents.pkl"
        bm25_meta_path = db_path / "bm25_metadata.json"
        
        if bm25_docs_path.exists():
            try:
                with open(bm25_docs_path, 'rb') as f:
                    bm25_data = pickle.load(f)
                
                if isinstance(bm25_data, dict):
                    texts = bm25_data.get('texts', [])
                    metadatas = bm25_data.get('metadatas', [])
                    bm25_count = len(texts)
                    print(f"✅ BM25 documents: {bm25_count} texts, {len(metadatas)} metadata entries")
                    
                    # Show sample text
                    if texts:
                        sample_text = texts[0][:100] + "..." if len(texts[0]) > 100 else texts[0]
                        print(f"📝 Sample text: {sample_text}")
                else:
                    print(f"⚠️  Unexpected BM25 data format: {type(bm25_data)}")
                    
            except Exception as e:
                print(f"❌ Error loading BM25 documents: {e}")
        else:
            print(f"⚠️  BM25 documents file not found: {bm25_docs_path}")
        
        if bm25_meta_path.exists():
            try:
                with open(bm25_meta_path, 'r') as f:
                    meta_data = json.load(f)
                print(f"📋 BM25 metadata: {meta_data}")
            except Exception as e:
                print(f"❌ Error loading BM25 metadata: {e}")
        
        self.verification_results[db_type]["bm25_docs_count"] = bm25_count
        return bm25_count
    
    def verify_contextual_files(self, db_path: Path) -> int:
        """Verify contextual-specific files"""
        print(f"\n🔍 Checking contextual-specific files...")
        
        contextual_count = 0
        
        # Check contextual BM25 files
        contextual_bm25_path = db_path / "bm25_contextual_documents.pkl"
        contextual_chunks_path = db_path / "contextual_chunks.pkl"
        
        if contextual_bm25_path.exists():
            try:
                with open(contextual_bm25_path, 'rb') as f:
                    contextual_data = pickle.load(f)
                
                if isinstance(contextual_data, dict):
                    texts = contextual_data.get('texts', [])
                    contextual_count = len(texts)
                    print(f"✅ Contextual BM25 documents: {contextual_count} texts")
                    
                    # Show sample contextual text
                    if texts:
                        sample_text = texts[0][:150] + "..." if len(texts[0]) > 150 else texts[0]
                        print(f"📝 Sample contextual text: {sample_text}")
                        
            except Exception as e:
                print(f"❌ Error loading contextual BM25: {e}")
        
        if contextual_chunks_path.exists():
            try:
                with open(contextual_chunks_path, 'rb') as f:
                    chunks_data = pickle.load(f)
                print(f"✅ Contextual chunks file: {len(chunks_data) if hasattr(chunks_data, '__len__') else 'present'}")
            except Exception as e:
                print(f"❌ Error loading contextual chunks: {e}")
        
        self.verification_results["contextual"]["contextual_docs_count"] = contextual_count
        return contextual_count
    
    def test_chroma_vector_search(self, db_path: Path, db_type: str) -> bool:
        """Test actual vector search functionality"""
        print(f"\n🔍 Testing vector search for {db_type} database...")
        
        try:
            # Initialize Chroma client
            chroma_client = chromadb.PersistentClient(
                path=str(db_path),
                settings=Settings(anonymized_telemetry=False)
            )
            
            # Get collections
            collections = chroma_client.list_collections()
            print(f"📚 Found collections: {[c.name for c in collections]}")
            
            if not collections:
                print("❌ No collections found")
                return False
            
            # Test with first collection
            collection = collections[0]
            print(f"🔍 Testing collection: {collection.name}")
            
            # Get collection info
            count = collection.count()
            print(f"📊 Collection count: {count}")
            
            if count == 0:
                print("❌ Collection is empty")
                return False
            
            # Test query
            results = collection.query(
                query_texts=["What is a database?"],
                n_results=min(5, count)
            )
            
            if results and 'documents' in results and results['documents']:
                print(f"✅ Vector search successful: {len(results['documents'][0])} results")
                
                # Show sample results
                for i, doc in enumerate(results['documents'][0][:2]):
                    distance = results['distances'][0][i] if 'distances' in results else 'N/A'
                    doc_preview = doc[:100] + "..." if len(doc) > 100 else doc
                    print(f"📄 Result {i+1} (distance: {distance}): {doc_preview}")
                
                # Store sample embeddings if available
                if 'embeddings' in results and results['embeddings']:
                    self.verification_results[db_type]["sample_embeddings"] = results['embeddings'][0][:2]
                
                self.verification_results[db_type]["vector_search_test"] = True
                return True
            else:
                print("❌ Vector search returned no results")
                return False
                
        except Exception as e:
            print(f"❌ Vector search test failed: {e}")
            return False
    
    def test_embedding_similarity(self, db_type: str) -> bool:
        """Test if embeddings show expected similarity patterns"""
        print(f"\n🔍 Testing embedding similarity for {db_type}...")
        
        sample_embeddings = self.verification_results[db_type]["sample_embeddings"]
        
        if len(sample_embeddings) < 2:
            print("⚠️  Not enough sample embeddings for similarity test")
            return False
        
        try:
            # Convert to numpy arrays
            emb1 = np.array(sample_embeddings[0])
            emb2 = np.array(sample_embeddings[1])
            
            # Calculate cosine similarity
            dot_product = np.dot(emb1, emb2)
            norm1 = np.linalg.norm(emb1)
            norm2 = np.linalg.norm(emb2)
            similarity = dot_product / (norm1 * norm2)
            
            print(f"📊 Embedding dimensions: {len(emb1)}")
            print(f"📊 Cosine similarity between samples: {similarity:.4f}")
            
            # Check if embeddings are reasonable
            if len(emb1) > 100 and -1 <= similarity <= 1:
                print("✅ Embeddings show expected properties")
                self.verification_results[db_type]["similarity_test"] = True
                return True
            else:
                print("⚠️  Embeddings may not be properly formatted")
                return False
                
        except Exception as e:
            print(f"❌ Similarity test failed: {e}")
            return False
    
    def generate_report(self) -> str:
        """Generate comprehensive verification report"""
        print("\n" + "="*60)
        print("🏁 EMBEDDING VERIFICATION REPORT")
        print("="*60)
        
        report_lines = [
            "RAG System Embedding Verification Report",
            "="*50,
            f"Generated: {os.path.basename(os.getcwd())}",
            ""
        ]
        
        for db_type in ["classic", "contextual"]:
            results = self.verification_results[db_type]
            
            report_lines.extend([
                f"{db_type.upper()} DATABASE VERIFICATION:",
                "-" * 40
            ])
            
            # Database existence
            if results["db_exists"]:
                report_lines.append("✅ Database files exist")
            else:
                report_lines.append("❌ Database files missing")
                continue
            
            # File sizes
            data_level0_size = 0
            sqlite_size = 0
            for file_path, size in results["file_sizes"].items():
                if "data_level0.bin" in file_path:
                    data_level0_size = size
                elif "chroma.sqlite3" in file_path:
                    sqlite_size = size
            
            report_lines.extend([
                f"📁 Vector index size: {data_level0_size:,} bytes ({data_level0_size/1024/1024:.1f} MB)",
                f"📁 SQLite database size: {sqlite_size:,} bytes ({sqlite_size/1024/1024:.1f} MB)"
            ])
            
            # Vector data
            report_lines.extend([
                f"📊 Vector count: {results['vector_count']}",
                f"📊 Embedding dimensions: {results['embedding_dimensions']}",
                f"📊 BM25 documents: {results['bm25_docs_count']}"
            ])
            
            if db_type == "contextual":
                report_lines.append(f"📊 Contextual documents: {results['contextual_docs_count']}")
            
            # Test results
            report_lines.extend([
                f"🧪 Database integrity: {'✅ PASS' if results['db_integrity'] else '❌ FAIL'}",
                f"🧪 Vector search test: {'✅ PASS' if results['vector_search_test'] else '❌ FAIL'}",
                f"🧪 Similarity test: {'✅ PASS' if results['similarity_test'] else '❌ FAIL'}",
                ""
            ])
        
        # Overall assessment
        classic_healthy = all([
            self.verification_results["classic"]["db_exists"],
            self.verification_results["classic"]["vector_count"] > 0,
            self.verification_results["classic"]["vector_search_test"]
        ])
        
        contextual_healthy = all([
            self.verification_results["contextual"]["db_exists"],
            self.verification_results["contextual"]["vector_count"] > 0,
            self.verification_results["contextual"]["vector_search_test"]
        ])
        
        report_lines.extend([
            "OVERALL ASSESSMENT:",
            "-" * 20,
            f"Classic database: {'✅ HEALTHY' if classic_healthy else '❌ NEEDS ATTENTION'}",
            f"Contextual database: {'✅ HEALTHY' if contextual_healthy else '❌ NEEDS ATTENTION'}",
            ""
        ])
        
        if classic_healthy and contextual_healthy:
            report_lines.extend([
                "🎉 CONCLUSION: Both databases contain properly embedded documents",
                "   Vector search is working correctly in both systems."
            ])
        elif classic_healthy or contextual_healthy:
            report_lines.extend([
                "⚠️  CONCLUSION: Partial success - one database is healthy",
                "   Consider re-indexing the failed database."
            ])
        else:
            report_lines.extend([
                "❌ CONCLUSION: Embedding verification failed",
                "   Documents may not be properly embedded. Re-indexing recommended."
            ])
        
        report = "\n".join(report_lines)
        
        # Print to console
        print(report)
        
        # Save to file
        report_path = Path("embedding_verification_report.txt")
        with open(report_path, 'w') as f:
            f.write(report)
        print(f"\n📄 Report saved to: {report_path.absolute()}")
        
        return report
    
    def run_verification(self):
        """Run complete embedding verification"""
        print("Starting RAG System Embedding Verification")
        print(f"Base directory: {self.base_path.absolute()}")
        
        # Verify classic database
        if self.classic_db_path.exists():
            print(f"\n{'='*60}")
            print("🔍 VERIFYING CLASSIC DATABASE")
            print(f"{'='*60}")
            
            self.verify_file_sizes(self.classic_db_path, "classic")
            self.verify_sqlite_metadata(self.classic_db_path, "classic")
            self.verify_bm25_files(self.classic_db_path, "classic")
            self.test_chroma_vector_search(self.classic_db_path, "classic")
            self.test_embedding_similarity("classic")
        else:
            print(f"\n⚠️  Classic database not found: {self.classic_db_path}")
        
        # Verify contextual database
        if self.contextual_db_path.exists():
            print(f"\n{'='*60}")
            print("🔍 VERIFYING CONTEXTUAL DATABASE")
            print(f"{'='*60}")
            
            self.verify_file_sizes(self.contextual_db_path, "contextual")
            self.verify_sqlite_metadata(self.contextual_db_path, "contextual")
            self.verify_bm25_files(self.contextual_db_path, "contextual")
            self.verify_contextual_files(self.contextual_db_path)
            self.test_chroma_vector_search(self.contextual_db_path, "contextual")
            self.test_embedding_similarity("contextual")
        else:
            print(f"\n⚠️  Contextual database not found: {self.contextual_db_path}")
        
        # Generate final report
        self.generate_report()


def main():
    """Main verification function"""
    print("RAG System Embedding Verification Tool")
    print("="*50)
    
    # Check if we're in the right directory
    if not Path("./data").exists():
        print("❌ Error: No 'data' directory found.")
        print("   Please run this script from the RAG project root directory.")
        sys.exit(1)
    
    # Run verification
    verifier = EmbeddingVerifier()
    verifier.run_verification()


if __name__ == "__main__":
    main()