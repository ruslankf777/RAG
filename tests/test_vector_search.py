#!/usr/bin/env python3
"""
Vector Search Test Script
Tests actual vector search functionality to verify embeddings work correctly.
"""

import os
import sys
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

# Try to import required packages
try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    print("WARNING: chromadb not available")
    CHROMADB_AVAILABLE = False

try:
    from langchain_chroma import Chroma
    from langchain_openai import OpenAIEmbeddings
    LANGCHAIN_AVAILABLE = True
except ImportError:
    print("WARNING: langchain packages not available")
    LANGCHAIN_AVAILABLE = False

def test_chromadb_direct(db_path):
    """Test ChromaDB directly"""
    print(f"\nTesting ChromaDB directly at: {db_path}")
    
    if not CHROMADB_AVAILABLE:
        print("SKIP: chromadb not available")
        return False
    
    try:
        # Initialize Chroma client
        client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get collections
        collections = client.list_collections()
        print(f"Found collections: {[c.name for c in collections]}")
        
        if not collections:
            print("ERROR: No collections found")
            return False
        
        # Test with first collection
        collection = collections[0]
        print(f"Testing collection: {collection.name}")
        
        # Get collection info
        count = collection.count()
        print(f"Document count: {count}")
        
        if count == 0:
            print("ERROR: Collection is empty")
            return False
        
        # Test query
        test_queries = [
            "patient management",
            "financial operations",
            "appointment scheduling",
            "database design"
        ]
        
        print("Testing vector search queries:")
        for query in test_queries[:2]:  # Test first 2 queries
            try:
                results = collection.query(
                    query_texts=[query],
                    n_results=min(3, count)
                )
                
                if results and 'documents' in results and results['documents']:
                    print(f"\nQuery: '{query}'")
                    print(f"Results found: {len(results['documents'][0])}")
                    
                    for i, doc in enumerate(results['documents'][0]):
                        distance = results['distances'][0][i] if 'distances' in results else 'N/A'
                        doc_preview = doc[:100] + "..." if len(doc) > 100 else doc
                        print(f"  {i+1}. (distance: {distance:.4f if distance != 'N/A' else distance}) {doc_preview}")
                else:
                    print(f"Query '{query}': No results")
                    
            except Exception as e:
                print(f"Query '{query}' failed: {e}")
                return False
        
        print("GOOD: ChromaDB direct access working")
        return True
        
    except Exception as e:
        print(f"ERROR: ChromaDB test failed: {e}")
        return False

def test_langchain_chroma(db_path, db_name):
    """Test Chroma through LangChain"""
    print(f"\nTesting {db_name} via LangChain at: {db_path}")
    
    if not LANGCHAIN_AVAILABLE:
        print("SKIP: LangChain packages not available")
        return False
    
    # Check if OpenAI API key is available
    if not os.getenv("OPENAI_API_KEY"):
        print("SKIP: No OPENAI_API_KEY found for embeddings")
        return False
    
    try:
        # Initialize embeddings
        embeddings = OpenAIEmbeddings()
        
        # Load vectorstore
        vectorstore = Chroma(
            collection_name="documents",
            embedding_function=embeddings,
            persist_directory=str(db_path)
        )
        
        # Test similarity search
        test_queries = [
            "patient appointment scheduling",
            "financial reporting and revenue",
        ]
        
        print("Testing LangChain similarity search:")
        for query in test_queries:
            try:
                docs = vectorstore.similarity_search(query, k=3)
                print(f"\nQuery: '{query}'")
                print(f"Results: {len(docs)} documents")
                
                for i, doc in enumerate(docs):
                    content_preview = doc.page_content[:100] + "..." if len(doc.page_content) > 100 else doc.page_content
                    print(f"  {i+1}. {content_preview}")
                    if hasattr(doc, 'metadata') and doc.metadata:
                        print(f"     Metadata: {doc.metadata}")
                
            except Exception as e:
                print(f"Query '{query}' failed: {e}")
                return False
        
        print("GOOD: LangChain Chroma access working")
        return True
        
    except Exception as e:
        print(f"ERROR: LangChain test failed: {e}")
        return False

def test_vector_database(db_path, db_name):
    """Test vector database functionality"""
    print(f"\n{'='*60}")
    print(f"TESTING {db_name.upper()} VECTOR SEARCH")
    print(f"{'='*60}")
    
    if not db_path.exists():
        print(f"ERROR: Database not found: {db_path}")
        return False
    
    # Test ChromaDB directly
    chromadb_works = test_chromadb_direct(db_path)
    
    # Test LangChain integration
    langchain_works = test_langchain_chroma(db_path, db_name)
    
    # Assessment
    print(f"\n{db_name.upper()} VECTOR SEARCH ASSESSMENT:")
    print("-" * 40)
    
    if chromadb_works:
        print("ChromaDB direct access: WORKING")
    else:
        print("ChromaDB direct access: FAILED")
    
    if langchain_works:
        print("LangChain integration: WORKING")
    elif not LANGCHAIN_AVAILABLE:
        print("LangChain integration: SKIPPED (not available)")
    elif not os.getenv("OPENAI_API_KEY"):
        print("LangChain integration: SKIPPED (no API key)")
    else:
        print("LangChain integration: FAILED")
    
    overall_working = chromadb_works or langchain_works
    
    if overall_working:
        print("RESULT: VECTOR SEARCH WORKING")
    else:
        print("RESULT: VECTOR SEARCH FAILED")
    
    return overall_working

def main():
    """Main test function"""
    print("RAG System Vector Search Test")
    print("=" * 40)
    
    # Check if we're in the right directory
    if not Path("./data").exists():
        print("ERROR: No 'data' directory found.")
        print("Please run this script from the RAG project root directory.")
        sys.exit(1)
    
    base_path = Path("./data")
    classic_db_path = base_path / "chroma_db"
    contextual_db_path = base_path / "chroma_db_contextual"
    
    # Test databases
    classic_working = test_vector_database(classic_db_path, "classic")
    contextual_working = test_vector_database(contextual_db_path, "contextual")
    
    # Final report
    print(f"\n{'='*60}")
    print("VECTOR SEARCH TEST RESULTS")
    print(f"{'='*60}")
    
    print(f"Classic database vector search: {'WORKING' if classic_working else 'FAILED'}")
    print(f"Contextual database vector search: {'WORKING' if contextual_working else 'FAILED'}")
    
    if classic_working and contextual_working:
        print("\nCONCLUSION: Vector search is working in both databases")
        print("Embeddings are properly stored and accessible.")
    elif classic_working or contextual_working:
        print("\nCONCLUSION: Vector search working in one database")
        print("One database may need re-indexing.")
    else:
        print("\nCONCLUSION: Vector search failed in both databases")
        print("Check embedding generation and storage process.")
    
    # Save report
    report_path = Path("vector_search_test_report.txt")
    with open(report_path, 'w') as f:
        f.write("RAG System Vector Search Test Report\n")
        f.write("=" * 40 + "\n\n")
        f.write(f"Classic database: {'WORKING' if classic_working else 'FAILED'}\n")
        f.write(f"Contextual database: {'WORKING' if contextual_working else 'FAILED'}\n")
    
    print(f"\nTest report saved to: {report_path.absolute()}")

if __name__ == "__main__":
    main()