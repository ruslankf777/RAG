"""
Document Management API Routes
Handles document listing, searching, and removal operations
"""

from fastapi import APIRouter, HTTPException, Query
from typing import List, Dict, Any, Optional
from datetime import datetime

from services.document_registry_service import get_document_registry_service
from services.document_removal_service import get_document_removal_service
from services.config_service import get_config_service

router = APIRouter(prefix="/api/documents", tags=["document-management"])


@router.get("/")
async def list_documents(
    status: Optional[str] = Query(None, description="Filter by document status"),
    file_type: Optional[str] = Query(None, description="Filter by file type"),
    limit: int = Query(100, description="Maximum number of documents to return"),
    offset: int = Query(0, description="Number of documents to skip")
) -> Dict[str, Any]:
    """
    List documents with optional filtering
    """
    try:
        registry_service = get_document_registry_service()
        
        # Build filters
        filters = {}
        if status:
            filters['status'] = status
        if file_type:
            filters['file_type'] = file_type
        
        # Get documents
        documents = registry_service.list_documents(filters)
        
        # Apply pagination
        total_count = len(documents)
        paginated_docs = documents[offset:offset + limit]
        
        return {
            "success": True,
            "data": {
                "documents": paginated_docs,
                "pagination": {
                    "total": total_count,
                    "limit": limit,
                    "offset": offset,
                    "has_more": offset + limit < total_count
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")


@router.get("/vector-status")
async def get_vector_database_status() -> Dict[str, Any]:
    """
    Get vector database (ChromaDB and BM25) status
    """
    try:
        config_service = get_config_service()
        vector_settings = config_service.get_vector_database_settings()
        
        # Check ChromaDB
        chroma_status = _check_chromadb(config_service.persist_directory)
        
        # Check BM25
        bm25_status = _check_bm25(config_service.persist_directory)
        
        status = {
            'chromadb': chroma_status,
            'bm25': bm25_status,
            'both_available': chroma_status['available'] and bm25_status['available'],
            'config': {
                'persist_directory': vector_settings.persist_directory,
                'collection_name': vector_settings.collection_name,
                'embedding_model': vector_settings.embedding_model,
                'enable_hybrid_search': vector_settings.enable_hybrid_search,
                'bm25_weight': vector_settings.bm25_weight,
                'vector_weight': vector_settings.vector_weight
            }
        }
        
        return {
            "success": True,
            "data": status
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting vector database status: {str(e)}")


@router.get("/stats/overview")
async def get_document_stats() -> Dict[str, Any]:
    """
    Get document statistics
    """
    try:
        registry_service = get_document_registry_service()
        
        stats = registry_service.get_document_stats()
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting document stats: {str(e)}")


@router.get("/{doc_id}")
async def get_document(doc_id: str) -> Dict[str, Any]:
    """
    Get document details by ID
    """
    try:
        registry_service = get_document_registry_service()
        
        document = registry_service.get_document_by_id(doc_id)
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Get chunks for this document
        chunks = registry_service.get_document_chunks(doc_id)
        
        return {
            "success": True,
            "data": {
                "document": document,
                "chunks": chunks,
                "chunk_count": len(chunks)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting document: {str(e)}")


def _check_chromadb(persist_directory: str) -> Dict[str, Any]:
    """Check if ChromaDB is available"""
    try:
        from pathlib import Path
        
        if not persist_directory:
            return {
                'available': False,
                'error': 'No persist directory configured',
                'path': None,
                'document_count': 0
            }
        
        chroma_path = Path(persist_directory)
        
        if not chroma_path.exists():
            return {
                'available': False,
                'error': 'ChromaDB directory does not exist',
                'path': str(chroma_path),
                'document_count': 0
            }
        
        # Check if ChromaDB files exist
        sqlite_file = chroma_path / 'chroma.sqlite3'
        if not sqlite_file.exists():
            return {
                'available': False,
                'error': 'ChromaDB database file not found',
                'path': str(chroma_path),
                'document_count': 0
            }
        
        # Check if ChromaDB can be connected (without creating embeddings)
        try:
            import chromadb
            from chromadb.config import Settings
            
            # Try to connect to existing ChromaDB
            client = chromadb.PersistentClient(
                path=str(chroma_path),
                settings=Settings(anonymized_telemetry=False)
            )
            
            # List collections to check if any exist
            collections = client.list_collections()
            
            # Count documents across all collections
            total_count = 0
            for collection in collections:
                try:
                    count = collection.count()
                    total_count += count
                except Exception:
                    # If we can't count a collection, continue with others
                    continue
            
            return {
                'available': True,
                'path': str(chroma_path),
                'document_count': total_count,
                'error': None
            }
            
        except Exception as e:
            return {
                'available': False,
                'error': f'ChromaDB load error: {str(e)}',
                'path': str(chroma_path),
                'document_count': 0
            }
            
    except Exception as e:
        return {
            'available': False,
            'error': str(e),
            'path': persist_directory,
            'document_count': 0
        }


def _check_bm25(persist_directory: str) -> Dict[str, Any]:
    """Check if BM25 index is available"""
    try:
        from pathlib import Path
        import pickle
        
        if not persist_directory:
            return {
                'available': False,
                'error': 'No persist directory configured',
                'path': None,
                'document_count': 0
            }
        
        bm25_path = Path(persist_directory)
        
        # Check for BM25 files
        bm25_files = [
            bm25_path / 'bm25_documents.pkl',
            bm25_path / 'bm25_contextual_documents.pkl'
        ]
        
        available_files = [f for f in bm25_files if f.exists()]
        
        if not available_files:
            return {
                'available': False,
                'error': 'No BM25 index files found',
                'path': str(bm25_path),
                'document_count': 0
            }
        
        # Try to load BM25 to get document count
        try:
            # Try contextual BM25 first, then fallback to regular
            bm25_file = bm25_path / 'bm25_contextual_documents.pkl'
            if not bm25_file.exists():
                bm25_file = bm25_path / 'bm25_documents.pkl'
            
            with open(bm25_file, 'rb') as f:
                bm25_data = pickle.load(f)
            
            document_count = len(bm25_data.get('texts', []))
            
            return {
                'available': True,
                'path': str(bm25_file),
                'document_count': document_count,
                'error': None
            }
            
        except Exception as e:
            return {
                'available': False,
                'error': f'BM25 load error: {str(e)}',
                'path': str(bm25_path),
                'document_count': 0
            }
            
    except Exception as e:
        return {
            'available': False,
            'error': str(e),
            'path': persist_directory,
            'document_count': 0
        }


@router.delete("/{doc_id}")
async def remove_document(
    doc_id: str,
    hard_delete: bool = Query(True, description="Permanently delete document")
) -> Dict[str, Any]:
    """
    Remove a document from the system
    """
    try:
        removal_service = get_document_removal_service()
        
        result = removal_service.remove_document(doc_id, hard_delete)
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result['message'])
        
        return {
            "success": True,
            "message": result['message'],
            "data": {
                "doc_id": doc_id,
                "removal_type": result['removal_type'],
                "filename": result['filename'],
                "timestamp": result['timestamp']
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error removing document: {str(e)}")


@router.delete("/batch/remove")
async def remove_multiple_documents(
    doc_ids: List[str],
    hard_delete: bool = Query(True, description="Permanently delete documents")
) -> Dict[str, Any]:
    """
    Remove multiple documents from the system
    """
    try:
        if not doc_ids:
            raise HTTPException(status_code=400, detail="No document IDs provided")
        
        removal_service = get_document_removal_service()
        
        result = removal_service.remove_multiple_documents(doc_ids, hard_delete)
        
        return {
            "success": result['success'],
            "message": result['message'],
            "data": {
                "total_requested": result['total_requested'],
                "success_count": result['success_count'],
                "failed_count": result['failed_count'],
                "results": result['results']
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error removing documents: {str(e)}")


@router.post("/cleanup/deleted")
async def cleanup_deleted_documents(
    older_than_days: int = Query(30, description="Remove documents deleted more than N days ago")
) -> Dict[str, Any]:
    """
    Clean up soft-deleted documents older than specified days
    """
    try:
        removal_service = get_document_removal_service()
        
        result = removal_service.cleanup_deleted_documents(older_than_days)
        
        return {
            "success": result['success'],
            "message": result['message'],
            "data": {
                "cleaned_count": result['cleaned_count'],
                "failed_count": result.get('failed_count', 0),
                "older_than_days": older_than_days
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error cleaning up documents: {str(e)}")


@router.get("/search")
async def search_documents(
    query: str = Query(..., description="Search query"),
    status: Optional[str] = Query(None, description="Filter by status"),
    file_type: Optional[str] = Query(None, description="Filter by file type")
) -> Dict[str, Any]:
    """
    Search documents by filename or content
    """
    try:
        registry_service = get_document_registry_service()
        
        # Get all documents first (in production, you'd want proper text search)
        filters = {}
        if status:
            filters['status'] = status
        if file_type:
            filters['file_type'] = file_type
        
        documents = registry_service.list_documents(filters)
        
        # Simple text search (in production, use MongoDB text search)
        matching_docs = []
        query_lower = query.lower()
        
        for doc in documents:
            # Search in filename
            if query_lower in doc['filename'].lower():
                matching_docs.append(doc)
                continue
            
            # Search in metadata
            if 'metadata' in doc and 'original_filename' in doc['metadata']:
                if query_lower in doc['metadata']['original_filename'].lower():
                    matching_docs.append(doc)
                    continue
        
        return {
            "success": True,
            "data": {
                "documents": matching_docs,
                "query": query,
                "total_matches": len(matching_docs)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching documents: {str(e)}") 