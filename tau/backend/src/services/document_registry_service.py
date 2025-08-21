"""
Document Registry Service for TAU RAG System
Handles document tracking and management in MongoDB
"""

import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from bson import ObjectId

from services.config_service import get_config_service

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentRegistryService:
    """Service for managing document registry in MongoDB"""
    
    def __init__(self):
        self.config = get_config_service()
        # Connect to MongoDB
        if not self.config.connect():
            raise Exception("Failed to connect to MongoDB")
        # Get the database from the config service
        self.db = self.config.db
        self.collection = self.db.document_registry
        self.chunks_collection = self.db.document_chunks
        self.operations_collection = self.db.document_operations
        
    def register_document(self, file_info: Dict[str, Any], operation_id: str) -> str:
        """
        Register a new document in the registry
        
        Args:
            file_info: Dictionary containing file information
            operation_id: ID of the indexing operation
            
        Returns:
            Document ID (MongoDB ObjectId as string)
        """
        try:
            # Calculate file hash
            file_hash = self._calculate_file_hash(file_info['file_path'])
            
            # Check if document already exists
            existing_doc = self.get_document_by_hash(file_hash)
            if existing_doc:
                logger.info(f"Document '{file_info['filename']}' already exists (hash: {file_hash[:8]}...)")
                return str(existing_doc['_id'])
            
            # Create document record
            doc_data = {
                'filename': file_info['filename'],
                'file_path': file_info['file_path'],
                'file_hash': file_hash,
                'file_size': file_info['file_size'],
                'file_type': file_info['file_type'],
                'upload_timestamp': datetime.utcnow(),
                'operation_id': operation_id,
                'status': 'uploaded',
                'chunk_count': 0,
                'vector_count': 0,
                'metadata': {
                    'original_filename': file_info.get('original_filename', file_info['filename']),
                    'content_type': file_info.get('content_type', ''),
                    'upload_source': 'indexing_page'
                },
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
            
            result = self.collection.insert_one(doc_data)
            doc_id = str(result.inserted_id)
            
            logger.info(f"Registered document: {file_info['filename']} with ID: {doc_id}")
            return doc_id
            
        except Exception as e:
            logger.error(f"Error registering document: {e}")
            raise
    
    def update_document_status(self, doc_id: str, status: str, **kwargs) -> bool:
        """
        Update document status and optional fields
        
        Args:
            doc_id: Document ID
            status: New status
            **kwargs: Additional fields to update
            
        Returns:
            True if successful
        """
        try:
            update_data = {
                'status': status,
                'updated_at': datetime.utcnow(),
                **kwargs
            }
            
            result = self.collection.update_one(
                {'_id': ObjectId(doc_id)},
                {'$set': update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"Updated document {doc_id} status to: {status}")
                return True
            else:
                logger.warning(f"Document {doc_id} not found for status update")
                return False
                
        except Exception as e:
            logger.error(f"Error updating document status: {e}")
            return False
    
    def get_document_by_hash(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get document by file hash
        
        Args:
            file_hash: File hash to search for
            
        Returns:
            Document data or None
        """
        try:
            doc = self.collection.find_one({'file_hash': file_hash})
            if doc:
                doc['_id'] = str(doc['_id'])
            return doc
        except Exception as e:
            logger.error(f"Error getting document by hash: {e}")
            return None
    
    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        Get document by ID
        
        Args:
            doc_id: Document ID
            
        Returns:
            Document data or None
        """
        try:
            doc = self.collection.find_one({'_id': ObjectId(doc_id)})
            if doc:
                doc['_id'] = str(doc['_id'])
            return doc
        except Exception as e:
            logger.error(f"Error getting document by ID: {e}")
            return None
    
    def list_documents(self, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        List documents with optional filters
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            List of documents
        """
        try:
            query = {}
            if filters:
                # Handle status filter
                if 'status' in filters:
                    query['status'] = filters['status']
                
                # Handle filename filter
                if 'filename' in filters:
                    query['filename'] = filters['filename']
                
                # Handle file type filter
                if 'file_type' in filters:
                    query['file_type'] = filters['file_type']
                
                # Handle date range filter
                if 'date_from' in filters:
                    query['upload_timestamp'] = {'$gte': filters['date_from']}
                if 'date_to' in filters:
                    if 'upload_timestamp' in query:
                        query['upload_timestamp']['$lte'] = filters['date_to']
                    else:
                        query['upload_timestamp'] = {'$lte': filters['date_to']}
            
            # Sort by upload timestamp (newest first)
            cursor = self.collection.find(query).sort('upload_timestamp', -1)
            
            documents = []
            for doc in cursor:
                doc['_id'] = str(doc['_id'])
                documents.append(doc)
            
            return documents
            
        except Exception as e:
            logger.error(f"Error listing documents: {e}")
            return []
    
    def get_document_chunks(self, doc_id: str) -> List[Dict[str, Any]]:
        """
        Get chunks for a specific document
        
        Args:
            doc_id: Document ID
            
        Returns:
            List of chunk data
        """
        try:
            cursor = self.chunks_collection.find({'document_id': ObjectId(doc_id)})
            
            chunks = []
            for chunk in cursor:
                chunk['_id'] = str(chunk['_id'])
                chunk['document_id'] = str(chunk['document_id'])
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error getting document chunks: {e}")
            return []
    
    def store_chunk_mappings(self, doc_id: str, chunks: List[Dict[str, Any]]) -> bool:
        """
        Store chunk-to-document mappings
        
        Args:
            doc_id: Document ID
            chunks: List of chunk data
            
        Returns:
            True if successful
        """
        try:
            chunk_records = []
            for i, chunk in enumerate(chunks):
                chunk_record = {
                    'document_id': ObjectId(doc_id),
                    'chunk_id': chunk.get('chunk_id', f'chunk_{i}'),
                    'chunk_index': i,
                    'vector_id': chunk.get('vector_id', ''),
                    'content_preview': chunk.get('content', '')[:200] + '...' if len(chunk.get('content', '')) > 200 else chunk.get('content', ''),
                    'chunk_size': len(chunk.get('content', '')),
                    'created_at': datetime.utcnow()
                }
                chunk_records.append(chunk_record)
            
            if chunk_records:
                self.chunks_collection.insert_many(chunk_records)
                
                # Update document with chunk count
                self.update_document_status(doc_id, 'indexed', chunk_count=len(chunks))
                
                logger.info(f"Stored {len(chunks)} chunks for document {doc_id}")
                return True
            else:
                logger.warning(f"No chunks to store for document {doc_id}")
                return False
                
        except Exception as e:
            logger.error(f"Error storing chunk mappings: {e}")
            return False
    
    def soft_delete_document(self, doc_id: str, reason: str = "User request") -> bool:
        """
        Soft delete a document (mark as deleted)
        
        Args:
            doc_id: Document ID
            reason: Reason for deletion
            
        Returns:
            True if successful
        """
        try:
            update_data = {
                'status': 'deleted',
                'deleted_at': datetime.utcnow(),
                'deletion_reason': reason,
                'updated_at': datetime.utcnow()
            }
            
            result = self.collection.update_one(
                {'_id': ObjectId(doc_id)},
                {'$set': update_data}
            )
            
            if result.modified_count > 0:
                logger.info(f"Soft deleted document {doc_id}: {reason}")
                return True
            else:
                logger.warning(f"Document {doc_id} not found for soft delete")
                return False
                
        except Exception as e:
            logger.error(f"Error soft deleting document: {e}")
            return False
    
    def hard_delete_document(self, doc_id: str) -> bool:
        """
        Hard delete a document and its chunks
        
        Args:
            doc_id: Document ID
            
        Returns:
            True if successful
        """
        try:
            # Delete document chunks first
            chunks_result = self.chunks_collection.delete_many({'document_id': ObjectId(doc_id)})
            logger.info(f"Removed {chunks_result.deleted_count} chunks for document {doc_id}")
            
            # Delete document record
            result = self.collection.delete_one({'_id': ObjectId(doc_id)})
            
            if result.deleted_count > 0:
                logger.info(f"Hard deleted document {doc_id} and {chunks_result.deleted_count} chunks")
                return True
            else:
                logger.warning(f"Document {doc_id} not found for hard delete")
                return False
                
        except Exception as e:
            logger.error(f"Error hard deleting document: {e}")
            return False
    
    def get_document_stats(self) -> Dict[str, Any]:
        """
        Get document statistics
        
        Returns:
            Dictionary with document statistics
        """
        try:
            total_docs = self.collection.count_documents({})
            indexed_docs = self.collection.count_documents({'status': 'indexed'})
            uploaded_docs = self.collection.count_documents({'status': 'uploaded'})
            processing_docs = self.collection.count_documents({'status': 'processing'})
            failed_docs = self.collection.count_documents({'status': 'failed'})
            deleted_docs = self.collection.count_documents({'status': 'deleted'})
            
            total_chunks = self.chunks_collection.count_documents({})
            
            return {
                'total_documents': total_docs,
                'indexed_documents': indexed_docs,
                'uploaded_documents': uploaded_docs,
                'processing_documents': processing_docs,
                'failed_documents': failed_docs,
                'deleted_documents': deleted_docs,
                'total_chunks': total_chunks
            }
            
        except Exception as e:
            logger.error(f"Error getting document stats: {e}")
            return {}
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """
        Calculate SHA-256 hash of a file
        
        Args:
            file_path: Path to the file
            
        Returns:
            File hash as string
        """
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating file hash: {e}")
            return ""


# Global document registry service instance
_document_registry_service = None


def get_document_registry_service() -> DocumentRegistryService:
    """Get the global document registry service instance"""
    global _document_registry_service
    if _document_registry_service is None:
        _document_registry_service = DocumentRegistryService()
    return _document_registry_service 