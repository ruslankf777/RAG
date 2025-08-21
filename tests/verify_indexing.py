#!/usr/bin/env python3
"""
Indexing Verification Script
Checks if the indexed database contains documents and can perform test retrievals.
"""

import sys
from pathlib import Path

# Add the tau backend to path
sys.path.append(str(Path(__file__).parent.parent / "tau" / "backend" / "src"))

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from tools.contextual_document_store import ContextualEnsembleDocumentManager
import pickle
import json


def verify_chroma_database(persist_directory: str = "./data/chroma_db_contextual"):
    """Verify Chroma database contains documents."""
    print(f"Verifying Chroma database: {persist_directory}")
    
    try:
        # Load Chroma database
        embeddings = OpenAIEmbeddings()
        vectorstore = Chroma(
            collection_name="documents",
            embedding_function=embeddings,
            persist_directory=persist_directory
        )
        
        # Get collection info
        collection = vectorstore._collection
        count = collection.count()
        
        print(f"OK - Chroma database loaded successfully")
        print(f"Document count: {count}")
        
        if count > 0:
            # Test retrieval
            print(f"Testing retrieval...")
            results = vectorstore.similarity_search("test query", k=3)
            print(f"OK - Retrieval test successful - found {len(results)} results")
            
            # Show sample document
            if results:
                sample_doc = results[0]
                print(f"Sample Sample document:")
                print(f"   Content preview: {sample_doc.page_content[:100]}...")
                print(f"   Metadata: {sample_doc.metadata}")
        else:
            print(f"ERROR - No documents found in Chroma database")
            
        return count > 0
        
    except Exception as e:
        print(f"ERROR - Failed to verify Chroma database: {e}")
        return False


def verify_bm25_documents(persist_directory: str = "./data/chroma_db_contextual"):
    """Verify BM25 documents exist and are loadable."""
    print(f"\nVerifying BM25 documents: {persist_directory}")
    
    try:
        # Check contextual BM25 first
        contextual_bm25_path = Path(persist_directory) / "bm25_contextual_documents.pkl"
        contextual_metadata_path = Path(persist_directory) / "bm25_contextual_metadata.json"
        
        if contextual_bm25_path.exists():
            print(f"OK - Contextual BM25 documents found")
            
            # Load and verify
            with open(contextual_bm25_path, 'rb') as f:
                bm25_data = pickle.load(f)
            
            print(f"📊 Contextual BM25 document count: {len(bm25_data.get('texts', []))}")
            
            # Load metadata
            if contextual_metadata_path.exists():
                with open(contextual_metadata_path, 'r') as f:
                    metadata = json.load(f)
                print(f"📋 Metadata: {metadata}")
            
            return True
        else:
            print(f"ERROR - Contextual BM25 documents not found")
            return False
            
    except Exception as e:
        print(f"ERROR - Failed to verify BM25 documents: {e}")
        return False


def verify_parent_database(persist_directory: str = "./data/chroma_db_contextual"):
    """Verify parent document database."""
    print(f"\nVerifying parent document database: {persist_directory}_parent")
    
    try:
        parent_persist_dir = f"{persist_directory}_parent"
        
        if Path(parent_persist_dir).exists():
            embeddings = OpenAIEmbeddings()
            parent_vectorstore = Chroma(
                collection_name="parent_documents",
                embedding_function=embeddings,
                persist_directory=parent_persist_dir
            )
            
            collection = parent_vectorstore._collection
            count = collection.count()
            
            print(f"OK - Parent database loaded successfully")
            print(f"📊 Parent document count: {count}")
            
            return count > 0
        else:
            print(f"ERROR - Parent database directory not found")
            return False
            
    except Exception as e:
        print(f"ERROR - Failed to verify parent database: {e}")
        return False


def verify_contextual_chunks(persist_directory: str = "./data/chroma_db_contextual"):
    """Verify contextual chunks exist."""
    print(f"\nVerifying contextual chunks: {persist_directory}")
    
    try:
        chunks_path = Path(persist_directory) / "contextual_chunks.pkl"
        
        if chunks_path.exists():
            with open(chunks_path, 'rb') as f:
                chunks = pickle.load(f)
            
            print(f"OK - Contextual chunks found")
            print(f"📊 Chunk count: {len(chunks)}")
            
            # Show sample chunk
            if chunks:
                sample_chunk = chunks[0]
                print(f"Sample Sample chunk keys: {list(sample_chunk.keys())}")
                if 'metadata' in sample_chunk:
                    print(f"   Has context: {sample_chunk['metadata'].get('has_context', False)}")
            
            return True
        else:
            print(f"ERROR - Contextual chunks not found")
            return False
            
    except Exception as e:
        print(f"ERROR - Failed to verify contextual chunks: {e}")
        return False


def main():
    """Main verification function."""
    print("RAG Indexing Verification")
    print("=" * 40)
    
    # Default paths
    persist_directory = "./data/chroma_db_contextual"
    
    # Check if directory exists
    if not Path(persist_directory).exists():
        print(f"ERROR - Persist directory not found: {persist_directory}")
        print(f"   Run indexing first: python run_indexing.py")
        return 1
    
    # Run all verifications
    chroma_ok = verify_chroma_database(persist_directory)
    bm25_ok = verify_bm25_documents(persist_directory)
    parent_ok = verify_parent_database(persist_directory)
    chunks_ok = verify_contextual_chunks(persist_directory)
    
    # Summary
    print(f"\n📊 Verification Summary:")
    print(f"   Chroma Database: {'OK -' if chroma_ok else 'ERROR -'}")
    print(f"   BM25 Documents: {'OK -' if bm25_ok else 'ERROR -'}")
    print(f"   Parent Database: {'OK -' if parent_ok else 'ERROR -'}")
    print(f"   Contextual Chunks: {'OK -' if chunks_ok else 'ERROR -'}")
    
    if chroma_ok and bm25_ok:
        print(f"\n🎉 Indexing verification successful!")
        print(f"   Your RAG system is ready for use.")
        return 0
    else:
        print(f"\n⚠️  Indexing verification failed!")
        print(f"   Some components are missing. Re-run indexing: python run_indexing.py")
        return 1


if __name__ == "__main__":
    exit(main()) 