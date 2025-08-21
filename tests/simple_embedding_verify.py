#!/usr/bin/env python3
"""
Simple RAG System Embedding Verification Script
Verifies that documents were properly embedded and not just indexed.
"""

import os
import sys
import sqlite3
import pickle
import json
import numpy as np
from pathlib import Path

def check_file_sizes(db_path):
    """Check database file sizes"""
    print(f"\nChecking files in: {db_path}")
    
    if not db_path.exists():
        print(f"ERROR: Path does not exist: {db_path}")
        return False
    
    large_files_found = False
    
    for file_path in db_path.rglob("*"):
        if file_path.is_file():
            size = file_path.stat().st_size
            relative_path = file_path.relative_to(db_path)
            
            if file_path.name == "data_level0.bin":
                size_mb = size / (1024 * 1024)
                print(f"Vector index file: {size:,} bytes ({size_mb:.1f} MB)")
                if size > 50_000_000:  # > 50MB suggests embeddings
                    print("  -> GOOD: Substantial size indicates embeddings present")
                    large_files_found = True
                else:
                    print("  -> WARNING: Small size, may not contain embeddings")
                    
            elif file_path.name == "chroma.sqlite3":
                size_mb = size / (1024 * 1024)
                print(f"SQLite database: {size:,} bytes ({size_mb:.1f} MB)")
                if size > 1_000_000:
                    print("  -> GOOD: Substantial metadata")
                else:
                    print("  -> WARNING: Small metadata")
                    
            elif file_path.name.endswith(".pkl"):
                size_kb = size / 1024
                print(f"Pickle file {file_path.name}: {size:,} bytes ({size_kb:.1f} KB)")
    
    return large_files_found

def check_sqlite_contents(db_path):
    """Check SQLite database contents"""
    print(f"\nChecking SQLite contents...")
    
    sqlite_path = db_path / "chroma.sqlite3"
    if not sqlite_path.exists():
        print("ERROR: SQLite database not found")
        return 0
    
    try:
        conn = sqlite3.connect(str(sqlite_path))
        cursor = conn.cursor()
        
        # Get table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"Found tables: {[table[0] for table in tables]}")
        
        # Check for embeddings
        total_embeddings = 0
        for table_name, in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"{table_name}: {count} records")
            if 'embedding' in table_name.lower():
                total_embeddings += count
        
        conn.close()
        
        if total_embeddings > 0:
            print(f"GOOD: Found {total_embeddings} embeddings in database")
        else:
            print("WARNING: No embeddings found in database")
            
        return total_embeddings
        
    except Exception as e:
        print(f"ERROR: Could not read SQLite database: {e}")
        return 0

def check_bm25_files(db_path):
    """Check BM25 pickle files"""
    print(f"\nChecking BM25 files...")
    
    bm25_docs_path = db_path / "bm25_documents.pkl"
    
    if not bm25_docs_path.exists():
        print("WARNING: BM25 documents file not found")
        return 0
    
    try:
        with open(bm25_docs_path, 'rb') as f:
            bm25_data = pickle.load(f)
        
        if isinstance(bm25_data, dict):
            texts = bm25_data.get('texts', [])
            metadatas = bm25_data.get('metadatas', [])
            print(f"BM25 documents: {len(texts)} texts, {len(metadatas)} metadata entries")
            
            if texts:
                sample_text = texts[0][:100] + "..." if len(texts[0]) > 100 else texts[0]
                print(f"Sample text: {sample_text}")
                return len(texts)
        else:
            print(f"WARNING: Unexpected BM25 data format: {type(bm25_data)}")
            return 0
            
    except Exception as e:
        print(f"ERROR: Could not load BM25 documents: {e}")
        return 0

def check_contextual_files(db_path):
    """Check contextual-specific files"""
    print(f"\nChecking contextual files...")
    
    contextual_bm25_path = db_path / "bm25_contextual_documents.pkl"
    contextual_chunks_path = db_path / "contextual_chunks.pkl"
    
    contextual_count = 0
    
    if contextual_bm25_path.exists():
        try:
            with open(contextual_bm25_path, 'rb') as f:
                contextual_data = pickle.load(f)
            
            if isinstance(contextual_data, dict):
                texts = contextual_data.get('texts', [])
                contextual_count = len(texts)
                print(f"Contextual BM25 documents: {contextual_count} texts")
                
                if texts:
                    sample_text = texts[0][:150] + "..." if len(texts[0]) > 150 else texts[0]
                    print(f"Sample contextual text: {sample_text}")
                    
        except Exception as e:
            print(f"ERROR: Could not load contextual BM25: {e}")
    else:
        print("No contextual BM25 file found")
    
    if contextual_chunks_path.exists():
        try:
            with open(contextual_chunks_path, 'rb') as f:
                chunks_data = pickle.load(f)
            print(f"Contextual chunks file found with data")
        except Exception as e:
            print(f"ERROR: Could not load contextual chunks: {e}")
    else:
        print("No contextual chunks file found")
    
    return contextual_count

def verify_database(db_path, db_name):
    """Verify a single database"""
    print(f"\n{'='*60}")
    print(f"VERIFYING {db_name.upper()} DATABASE")
    print(f"{'='*60}")
    
    if not db_path.exists():
        print(f"ERROR: {db_name} database not found at: {db_path}")
        return False
    
    # Check file sizes
    has_large_files = check_file_sizes(db_path)
    
    # Check SQLite contents
    embedding_count = check_sqlite_contents(db_path)
    
    # Check BM25 files
    bm25_count = check_bm25_files(db_path)
    
    # Check contextual files if it's the contextual database
    contextual_count = 0
    if "contextual" in db_name.lower():
        contextual_count = check_contextual_files(db_path)
    
    # Assessment
    print(f"\n{db_name.upper()} DATABASE ASSESSMENT:")
    print("-" * 40)
    
    if has_large_files and embedding_count > 0:
        print("RESULT: HEALTHY - Database contains embeddings")
        healthy = True
    elif embedding_count > 0:
        print("RESULT: PARTIAL - Has embeddings but small vector files")
        healthy = True
    else:
        print("RESULT: UNHEALTHY - No embeddings found")
        healthy = False
    
    print(f"Embedding count: {embedding_count}")
    print(f"BM25 document count: {bm25_count}")
    if contextual_count > 0:
        print(f"Contextual document count: {contextual_count}")
    
    return healthy

def main():
    """Main verification function"""
    print("RAG System Embedding Verification Tool")
    print("=" * 50)
    
    # Check if we're in the right directory
    if not Path("./data").exists():
        print("ERROR: No 'data' directory found.")
        print("Please run this script from the RAG project root directory.")
        sys.exit(1)
    
    base_path = Path("./data")
    classic_db_path = base_path / "chroma_db"
    contextual_db_path = base_path / "chroma_db_contextual"
    
    # Verify databases
    classic_healthy = verify_database(classic_db_path, "classic")
    contextual_healthy = verify_database(contextual_db_path, "contextual")
    
    # Final report
    print(f"\n{'='*60}")
    print("FINAL REPORT")
    print(f"{'='*60}")
    
    print(f"Classic database: {'HEALTHY' if classic_healthy else 'NEEDS ATTENTION'}")
    print(f"Contextual database: {'HEALTHY' if contextual_healthy else 'NEEDS ATTENTION'}")
    
    if classic_healthy and contextual_healthy:
        print("\nCONCLUSION: Both databases contain properly embedded documents")
        print("Vector search should work correctly in both systems.")
    elif classic_healthy or contextual_healthy:
        print("\nCONCLUSION: Partial success - one database is healthy")
        print("Consider re-indexing the failed database.")
    else:
        print("\nCONCLUSION: Embedding verification failed")
        print("Documents may not be properly embedded. Re-indexing recommended.")
    
    # Save simple report
    report_path = Path("simple_verification_report.txt")
    with open(report_path, 'w') as f:
        f.write("RAG System Embedding Verification Report\n")
        f.write("=" * 50 + "\n\n")
        f.write(f"Classic database: {'HEALTHY' if classic_healthy else 'NEEDS ATTENTION'}\n")
        f.write(f"Contextual database: {'HEALTHY' if contextual_healthy else 'NEEDS ATTENTION'}\n")
    
    print(f"\nReport saved to: {report_path.absolute()}")

if __name__ == "__main__":
    main()