"""
Document Removal Service for TAU RAG System
Handles document removal from MongoDB registry and vector databases
"""

import logging
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from services.document_registry_service import get_document_registry_service
from services.config_service import get_config_service
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentRemovalService:
    """Service for removing documents from the system"""
    
    def __init__(self):
        self.registry_service = get_document_registry_service()
        self.config = get_config_service()
        
        # Get OpenAI API key from config service
        openai_api_key = self.config.get_api_key("OPENAI_API_KEY")
        if not openai_api_key:
            raise ValueError("OpenAI API key not configured. Please set OPENAI_API_KEY in environment or MongoDB.")
        
        self.embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
        
    def remove_document(self, doc_id: str, hard_delete: bool = True) -> Dict[str, Any]:
        """
        Remove a document from the system
        
        Args:
            doc_id: Document ID
            hard_delete: If True, permanently delete; if False, soft delete
            
        Returns:
            Dictionary with removal results
        """
        try:
            # Get document info
            doc = self.registry_service.get_document_by_id(doc_id)
            if not doc:
                return {
                    'success': False,
                    'message': f'Document {doc_id} not found',
                    'doc_id': doc_id
                }
            
            logger.info(f"Removing document: {doc['filename']} (ID: {doc_id})")
            
            # Remove from vector databases
            vector_removal_result = self._remove_from_vector_databases(doc_id, doc)
            
            # Remove from MongoDB registry
            if hard_delete:
                registry_result = self.registry_service.hard_delete_document(doc_id)
                removal_type = 'hard_delete'
            else:
                registry_result = self.registry_service.soft_delete_document(
                    doc_id, 
                    reason="User request via UI"
                )
                removal_type = 'soft_delete'
            
            # Remove physical file if it exists
            file_removal_result = self._remove_physical_file(doc.get('file_path', ''))
            
            return {
                'success': registry_result and vector_removal_result['success'],
                'message': f'Document {doc["filename"]} removed successfully',
                'doc_id': doc_id,
                'removal_type': removal_type,
                'filename': doc['filename'],
                'vector_removal': vector_removal_result,
                'file_removal': file_removal_result,
                'storage_cleaned': {
                    'mongodb': registry_result,
                    'chroma_main': vector_removal_result.get('chroma_main_removed', False),
                    'chroma_parent': vector_removal_result.get('chroma_parent_removed', False),
                    'bm25': vector_removal_result.get('bm25_removed', False),
                    'physical_file': file_removal_result.get('success', False)
                },
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error removing document {doc_id}: {e}")
            return {
                'success': False,
                'message': f'Error removing document: {str(e)}',
                'doc_id': doc_id
            }
    
    def remove_multiple_documents(self, doc_ids: List[str], hard_delete: bool = True) -> Dict[str, Any]:
        """
        Remove multiple documents from the system
        
        Args:
            doc_ids: List of document IDs
            hard_delete: If True, permanently delete; if False, soft delete
            
        Returns:
            Dictionary with removal results
        """
        try:
            results = []
            success_count = 0
            failed_count = 0
            
            for doc_id in doc_ids:
                result = self.remove_document(doc_id, hard_delete)
                results.append(result)
                
                if result['success']:
                    success_count += 1
                else:
                    failed_count += 1
            
            return {
                'success': failed_count == 0,
                'message': f'Removed {success_count} documents, {failed_count} failed',
                'total_requested': len(doc_ids),
                'success_count': success_count,
                'failed_count': failed_count,
                'results': results,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error removing multiple documents: {e}")
            return {
                'success': False,
                'message': f'Error removing documents: {str(e)}',
                'total_requested': len(doc_ids),
                'success_count': 0,
                'failed_count': len(doc_ids)
            }
    
    def _remove_from_vector_databases(self, doc_id: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove document from vector databases (ChromaDB main, ChromaDB parent, and BM25)
        
        Args:
            doc_id: Document ID
            doc_info: Document information
            
        Returns:
            Dictionary with removal results
        """
        try:
            results = {
                'chroma_main_removed': False,
                'chroma_parent_removed': False,
                'bm25_removed': False,
                'errors': []
            }
            
            # Remove from main ChromaDB
            try:
                chroma_result = self._remove_from_chromadb(doc_id, doc_info)
                results['chroma_main_removed'] = chroma_result['success']
                if not chroma_result['success']:
                    results['errors'].append(f"ChromaDB Main: {chroma_result['message']}")
            except Exception as e:
                results['errors'].append(f"ChromaDB Main error: {str(e)}")
            
            # Remove from parent ChromaDB (for text documents)
            try:
                parent_result = self._remove_from_parent_chromadb(doc_id, doc_info)
                results['chroma_parent_removed'] = parent_result['success']
                if not parent_result['success'] and parent_result['message'] != 'No parent store to clean':
                    results['errors'].append(f"ChromaDB Parent: {parent_result['message']}")
            except Exception as e:
                results['errors'].append(f"ChromaDB Parent error: {str(e)}")
            
            # Remove from BM25
            try:
                bm25_result = self._remove_from_bm25(doc_id, doc_info)
                results['bm25_removed'] = bm25_result['success']
                if not bm25_result['success']:
                    results['errors'].append(f"BM25: {bm25_result['message']}")
            except Exception as e:
                results['errors'].append(f"BM25 error: {str(e)}")
            
            results['success'] = (results['chroma_main_removed'] or results['chroma_parent_removed'] or results['bm25_removed'])
            results['message'] = f"Vector removal completed with {len(results['errors'])} errors"
            
            return results
            
        except Exception as e:
            logger.error(f"Error removing from vector databases: {e}")
            return {
                'success': False,
                'message': f'Vector database removal error: {str(e)}',
                'chroma_main_removed': False,
                'chroma_parent_removed': False,
                'bm25_removed': False,
                'errors': [str(e)]
            }
    
    def _remove_from_chromadb(self, doc_id: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove document from main ChromaDB
        
        Args:
            doc_id: Document ID
            doc_info: Document information
            
        Returns:
            Dictionary with removal results
        """
        try:
            persist_dir = self.config.persist_directory
            
            if not Path(persist_dir).exists():
                return {
                    'success': False,
                    'message': f'ChromaDB directory not found: {persist_dir}'
                }
            
            # Load ChromaDB collection
            vectorstore = Chroma(
                collection_name="documents",
                embedding_function=self.embeddings,
                persist_directory=persist_dir
            )
            
            # Remove by source_file metadata filter (more reliable)
            removed_count = 0
            filename = doc_info.get('filename', '')
            
            if filename:
                try:
                    # Use source_file metadata to find and remove all chunks for this document
                    vectorstore._collection.delete(where={"source_file": filename})
                    
                    # Get count of documents after deletion to estimate removal
                    collection_info = vectorstore._collection.get()
                    logger.info(f"Removed chunks for document {filename} from main ChromaDB")
                    removed_count = 1  # Assume successful if no exception
                    
                except Exception as e:
                    logger.warning(f"Failed to remove document {filename} from main ChromaDB: {e}")
                    
                    # Fallback: try removing by chunk metadata from registry
                    chunks = self.registry_service.get_document_chunks(doc_id)
                    for chunk in chunks:
                        try:
                            # Try multiple removal strategies
                            vectorstore._collection.delete(where={"chunk_id": chunk.get('chunk_id', '')})
                            removed_count += 1
                        except Exception as chunk_e:
                            logger.warning(f"Failed to remove chunk {chunk.get('chunk_id', 'unknown')}: {chunk_e}")
            
            logger.info(f"Removed {removed_count} document(s) from main ChromaDB for {filename}")
            
            return {
                'success': removed_count > 0,
                'message': f'Removed {removed_count} document(s) from main ChromaDB',
                'removed_count': removed_count
            }
            
        except Exception as e:
            logger.error(f"Error removing from main ChromaDB: {e}")
            return {
                'success': False,
                'message': f'Main ChromaDB removal error: {str(e)}'
            }
    
    def _remove_from_parent_chromadb(self, doc_id: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove document from parent ChromaDB (for text documents with parent-child indexing)
        
        Args:
            doc_id: Document ID
            doc_info: Document information
            
        Returns:
            Dictionary with removal results
        """
        try:
            # Only remove from parent store if this was a text document
            document_type = doc_info.get('file_type', '').lower()
            if document_type == '.csv':
                return {
                    'success': True,
                    'message': 'CSV document - no parent store to clean'
                }
            
            parent_persist_dir = self.config.parent_persist_directory
            
            if not Path(parent_persist_dir).exists():
                return {
                    'success': True,
                    'message': 'No parent store to clean'
                }
            
            # Load parent ChromaDB collection
            parent_vectorstore = Chroma(
                collection_name="parent_documents",
                embedding_function=self.embeddings,
                persist_directory=parent_persist_dir
            )
            
            # Remove by source_file metadata filter
            removed_count = 0
            filename = doc_info.get('filename', '')
            
            if filename:
                try:
                    # Use source_file metadata to find and remove all parent chunks for this document
                    parent_vectorstore._collection.delete(where={"source_file": filename})
                    
                    logger.info(f"Removed parent chunks for document {filename} from parent ChromaDB")
                    removed_count = 1  # Assume successful if no exception
                    
                except Exception as e:
                    logger.warning(f"Failed to remove document {filename} from parent ChromaDB: {e}")
            
            logger.info(f"Removed {removed_count} parent document(s) from parent ChromaDB for {filename}")
            
            return {
                'success': removed_count > 0,
                'message': f'Removed {removed_count} parent document(s) from parent ChromaDB',
                'removed_count': removed_count
            }
            
        except Exception as e:
            logger.error(f"Error removing from parent ChromaDB: {e}")
            return {
                'success': False,
                'message': f'Parent ChromaDB removal error: {str(e)}'
            }
    
    def _remove_from_bm25(self, doc_id: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Remove document from BM25 index by recreating the index without this document
        
        Args:
            doc_id: Document ID
            doc_info: Document information
            
        Returns:
            Dictionary with removal results
        """
        try:
            persist_dir = Path(self.config.persist_directory)
            filename = doc_info.get('filename', '')
            
            # Check for BM25 files
            bm25_files = [
                persist_dir / 'bm25_documents.pkl',
                persist_dir / 'bm25_contextual_documents.pkl'
            ]
            
            # Check metadata files
            metadata_files = [
                persist_dir / 'bm25_metadata.json',
                persist_dir / 'bm25_contextual_metadata.json'
            ]
            
            removed_from_files = []
            
            for bm25_file, metadata_file in zip(bm25_files, metadata_files):
                if bm25_file.exists():
                    try:
                        # Load existing BM25 data
                        import pickle
                        import json
                        
                        with open(bm25_file, 'rb') as f:
                            bm25_data = pickle.load(f)
                        
                        # Load metadata if exists
                        metadata = {}
                        if metadata_file.exists():
                            with open(metadata_file, 'r') as f:
                                metadata = json.load(f)
                        
                        # Remove documents with matching source_file
                        original_count = len(bm25_data.get('texts', []))
                        
                        # Filter out documents from the file being removed
                        filtered_texts = []
                        filtered_metadatas = []
                        
                        texts = bm25_data.get('texts', [])
                        metadatas = bm25_data.get('metadatas', [])
                        
                        for i, (text, meta) in enumerate(zip(texts, metadatas)):
                            # Skip documents from the file being removed
                            if meta.get('source_file') != filename:
                                filtered_texts.append(text)
                                filtered_metadatas.append(meta)
                        
                        removed_count = original_count - len(filtered_texts)
                        
                        if removed_count > 0:
                            # Update BM25 data
                            bm25_data['texts'] = filtered_texts
                            bm25_data['metadatas'] = filtered_metadatas
                            
                            # Save updated BM25 data
                            with open(bm25_file, 'wb') as f:
                                pickle.dump(bm25_data, f)
                            
                            # Update metadata file if it exists
                            if metadata_file.exists():
                                metadata['document_count'] = len(filtered_texts)
                                metadata['last_updated'] = datetime.utcnow().isoformat()
                                
                                with open(metadata_file, 'w') as f:
                                    json.dump(metadata, f, indent=2)
                            
                            removed_from_files.append(f"{bm25_file.name} ({removed_count} documents)")
                            logger.info(f"Removed {removed_count} documents from {bm25_file.name}")
                        
                    except Exception as e:
                        logger.warning(f"Failed to remove from {bm25_file.name}: {e}")
            
            if removed_from_files:
                return {
                    'success': True,
                    'message': f'Removed from BM25 files: {", ".join(removed_from_files)}',
                    'files_updated': removed_from_files
                }
            else:
                return {
                    'success': True,
                    'message': 'No BM25 files found or no documents to remove',
                    'files_updated': []
                }
            
        except Exception as e:
            logger.error(f"Error removing from BM25: {e}")
            return {
                'success': False,
                'message': f'BM25 removal error: {str(e)}'
            }
    
    def _remove_physical_file(self, file_path: str) -> Dict[str, Any]:
        """
        Remove physical file from disk
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary with removal results
        """
        try:
            if not file_path or not Path(file_path).exists():
                return {
                    'success': True,
                    'message': 'File not found or no path provided',
                    'file_path': file_path
                }
            
            # Remove the file
            Path(file_path).unlink()
            
            logger.info(f"Removed physical file: {file_path}")
            
            return {
                'success': True,
                'message': f'File removed: {file_path}',
                'file_path': file_path
            }
            
        except Exception as e:
            logger.error(f"Error removing physical file {file_path}: {e}")
            return {
                'success': False,
                'message': f'File removal error: {str(e)}',
                'file_path': file_path
            }
    
    def cleanup_deleted_documents(self, older_than_days: int = 30) -> Dict[str, Any]:
        """
        Clean up documents that have been soft-deleted for more than specified days
        
        Args:
            older_than_days: Number of days after which to hard delete
            
        Returns:
            Dictionary with cleanup results
        """
        try:
            from datetime import timedelta
            
            cutoff_date = datetime.utcnow() - timedelta(days=older_than_days)
            
            # Find soft-deleted documents older than cutoff
            deleted_docs = self.registry_service.collection.find({
                'status': 'deleted',
                'deleted_at': {'$lt': cutoff_date}
            })
            
            doc_ids = [str(doc['_id']) for doc in deleted_docs]
            
            if not doc_ids:
                return {
                    'success': True,
                    'message': 'No documents to clean up',
                    'cleaned_count': 0
                }
            
            # Hard delete these documents
            result = self.remove_multiple_documents(doc_ids, hard_delete=True)
            
            return {
                'success': result['success'],
                'message': f'Cleaned up {result["success_count"]} old deleted documents',
                'cleaned_count': result['success_count'],
                'failed_count': result['failed_count']
            }
            
        except Exception as e:
            logger.error(f"Error cleaning up deleted documents: {e}")
            return {
                'success': False,
                'message': f'Cleanup error: {str(e)}',
                'cleaned_count': 0
            }


# Global document removal service instance
_document_removal_service = None


def get_document_removal_service() -> DocumentRemovalService:
    """Get the global document removal service instance"""
    global _document_removal_service
    if _document_removal_service is None:
        _document_removal_service = DocumentRemovalService()
    return _document_removal_service 