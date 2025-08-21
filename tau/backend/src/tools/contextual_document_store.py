"""
Enhanced Document Store for Contextual RAG
Extends the base document store to support contextual embeddings and BM25 indexing.
"""

import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
from langchain.schema import Document

from tools.document_store import DocumentStore, EnsembleDocumentManager


class ContextualDocumentStore(DocumentStore):
    """Enhanced document store that handles contextual embeddings and BM25 data."""
    
    def __init__(self, persist_directory: str):
        super().__init__(persist_directory)
        
        # Contextual file paths
        self.contextual_bm25_docs_path = self.persist_directory / "bm25_contextual_documents.pkl"
        self.contextual_bm25_metadata_path = self.persist_directory / "bm25_contextual_metadata.json"
        self.contextual_chunks_path = self.persist_directory / "contextual_chunks.pkl"
        
    def save_contextual_bm25_documents(self, documents: List[Document]) -> bool:
        """
        Save documents with contextual content for BM25 retriever recreation.
        
        Args:
            documents: List of Document objects with contextual metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Extract contextual data for BM25
            contextual_texts = []
            original_texts = []
            metadatas = []
            
            for doc in documents:
                metadata = doc.metadata
                original_content = metadata.get('original_content', doc.page_content)
                contextual_content = metadata.get('contextual_content', '')
                
                # Create multi-field content for BM25
                original_texts.append(original_content)
                
                # For contextual BM25, we include both original and contextual content
                if contextual_content:
                    contextual_text = f"{original_content}\n\n{contextual_content}"
                else:
                    contextual_text = original_content
                    
                contextual_texts.append(contextual_text)
                metadatas.append(metadata)
            
            # Save contextual BM25 documents
            contextual_bm25_data = {
                'texts': contextual_texts,
                'original_texts': original_texts,
                'metadatas': metadatas,
                'format': 'contextual_multi_field'
            }
            
            with open(self.contextual_bm25_docs_path, 'wb') as f:
                pickle.dump(contextual_bm25_data, f)
                
            # Save enhanced metadata
            metadata_info = {
                'document_count': len(documents),
                'contextual_count': sum(1 for doc in documents if doc.metadata.get('has_context', False)),
                'creation_timestamp': str(self.contextual_bm25_docs_path.stat().st_mtime),
                'format_version': '2.0_contextual',
                'multi_field_support': True
            }
            
            with open(self.contextual_bm25_metadata_path, 'w') as f:
                json.dump(metadata_info, f, indent=2)
                
            print(f"[SAVE] Saved {len(documents)} contextual documents for BM25 to {self.contextual_bm25_docs_path}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to save contextual BM25 documents: {e}")
            return False
    
    def load_contextual_bm25_documents(self) -> Optional[Dict[str, List]]:
        """
        Load contextual documents for BM25 retriever recreation.
        
        Returns:
            Dictionary with contextual BM25 data, or None if not found
        """
        try:
            if not self.contextual_bm25_docs_path.exists():
                print(f"[INFO] Contextual BM25 documents not found at {self.contextual_bm25_docs_path}")
                return None
                
            with open(self.contextual_bm25_docs_path, 'rb') as f:
                contextual_data = pickle.load(f)
                
            print(f"[LOAD] Loaded {len(contextual_data['texts'])} contextual documents for BM25")
            return contextual_data
            
        except Exception as e:
            print(f"[ERROR] Failed to load contextual BM25 documents: {e}")
            return None
    
    def save_contextual_chunks(self, chunks: List[Dict[str, Any]]) -> bool:
        """
        Save processed contextual chunks with all metadata.
        
        Args:
            chunks: List of processed chunks with contextual data
            
        Returns:
            True if successful
        """
        try:
            with open(self.contextual_chunks_path, 'wb') as f:
                pickle.dump(chunks, f)
                
            print(f"[SAVE] Saved {len(chunks)} contextual chunks to {self.contextual_chunks_path}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to save contextual chunks: {e}")
            return False
    
    def load_contextual_chunks(self) -> Optional[List[Dict[str, Any]]]:
        """Load saved contextual chunks."""
        try:
            if not self.contextual_chunks_path.exists():
                return None
                
            with open(self.contextual_chunks_path, 'rb') as f:
                chunks = pickle.load(f)
                
            print(f"[LOAD] Loaded {len(chunks)} contextual chunks")
            return chunks
            
        except Exception as e:
            print(f"[ERROR] Failed to load contextual chunks: {e}")
            return None
    
    def contextual_bm25_documents_exist(self) -> bool:
        """Check if contextual BM25 documents are available."""
        return self.contextual_bm25_docs_path.exists()
    
    def get_contextual_metadata(self) -> Optional[Dict[str, Any]]:
        """Get metadata about saved contextual documents."""
        try:
            if not self.contextual_bm25_metadata_path.exists():
                return None
                
            with open(self.contextual_bm25_metadata_path, 'r') as f:
                metadata = json.load(f)
                
            # Add file existence checks
            metadata['files_exist'] = {
                'contextual_bm25': self.contextual_bm25_docs_path.exists(),
                'contextual_chunks': self.contextual_chunks_path.exists(),
                'original_bm25': self.bm25_docs_path.exists()
            }
            
            return metadata
                
        except Exception as e:
            print(f"[WARNING] Failed to load contextual metadata: {e}")
            return None
    
    def migrate_from_classic(self) -> Dict[str, Any]:
        """
        Migrate classic BM25 documents to contextual format (without actual context).
        
        Returns:
            Migration status and statistics
        """
        migration_stats = {
            'classic_docs_found': False,
            'migration_needed': False,
            'migrated_count': 0,
            'errors': []
        }
        
        try:
            # Check if classic documents exist
            classic_data = self.load_bm25_documents()
            if not classic_data:
                migration_stats['errors'].append('No classic BM25 documents found')
                return migration_stats
                
            migration_stats['classic_docs_found'] = True
            
            # Check if contextual documents already exist
            if self.contextual_bm25_documents_exist():
                migration_stats['errors'].append('Contextual documents already exist')
                return migration_stats
                
            migration_stats['migration_needed'] = True
            
            # Convert classic format to contextual format
            contextual_texts = classic_data['texts']  # Use as-is for migration
            original_texts = classic_data['texts']    # Same for original
            metadatas = classic_data['metadatas']
            
            # Create migration documents
            migration_documents = []
            for i, (text, metadata) in enumerate(zip(classic_data['texts'], classic_data['metadatas'])):
                doc = Document(
                    page_content=text,
                    metadata={
                        **metadata,
                        'original_content': text,
                        'contextual_content': '',  # Empty for migration
                        'has_context': False,
                        'migrated_from_classic': True,
                        'migration_index': i
                    }
                )
                migration_documents.append(doc)
            
            # Save in contextual format
            success = self.save_contextual_bm25_documents(migration_documents)
            if success:
                migration_stats['migrated_count'] = len(migration_documents)
                print(f"[OK] Migrated {len(migration_documents)} documents from classic to contextual format")
            else:
                migration_stats['errors'].append('Failed to save migrated documents')
                
        except Exception as e:
            migration_stats['errors'].append(f'Migration error: {str(e)}')
            
        return migration_stats


class ContextualEnsembleDocumentManager(EnsembleDocumentManager):
    """Enhanced ensemble document manager with contextual support."""
    
    def __init__(self, persist_directory: str):
        super().__init__(persist_directory)
        self.contextual_doc_store = ContextualDocumentStore(persist_directory)
        
    def save_contextual_ensemble_documents(self, 
                                         all_documents: List[Document],
                                         requirements_only: List[Document]) -> bool:
        """
        Save documents for contextual ensemble retriever components.
        
        Args:
            all_documents: All documents with contextual enhancements
            requirements_only: Requirements documents for parent retriever
            
        Returns:
            True if successful
        """
        success = True
        
        # Save contextual documents for BM25 recreation
        if not self.contextual_doc_store.save_contextual_bm25_documents(all_documents):
            success = False
            
        # Save processed chunks for analysis
        chunk_data = []
        for doc in all_documents:
            chunk_data.append({
                'content': doc.page_content,
                'metadata': doc.metadata
            })
        
        if not self.contextual_doc_store.save_contextual_chunks(chunk_data):
            success = False
            
        # Also save classic format for compatibility
        if not self.doc_store.save_bm25_documents(all_documents):
            print("[WARNING] Failed to save classic format - contextual format saved successfully")
            
        return success
    
    def load_contextual_ensemble_components(self) -> Dict[str, Any]:
        """
        Load all components needed for contextual ensemble retriever.
        
        Returns:
            Dictionary with loaded components and status
        """
        components = {
            'contextual_bm25_data': self.contextual_doc_store.load_contextual_bm25_documents(),
            'contextual_bm25_available': self.contextual_doc_store.contextual_bm25_documents_exist(),
            'contextual_metadata': self.contextual_doc_store.get_contextual_metadata(),
            'contextual_chunks': self.contextual_doc_store.load_contextual_chunks(),
            
            # Classic components for fallback
            'classic_bm25_data': self.doc_store.load_bm25_documents(),
            'classic_bm25_available': self.doc_store.bm25_documents_exist(),
            'classic_metadata': self.doc_store.get_bm25_metadata()
        }
        
        return components
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive status of both contextual and classic systems."""
        contextual_meta = self.contextual_doc_store.get_contextual_metadata()
        classic_meta = self.doc_store.get_bm25_metadata()
        
        status = {
            'contextual_system': {
                'available': self.contextual_doc_store.contextual_bm25_documents_exist(),
                'metadata': contextual_meta,
                'document_count': contextual_meta.get('document_count', 0) if contextual_meta else 0,
                'contextual_count': contextual_meta.get('contextual_count', 0) if contextual_meta else 0
            },
            'classic_system': {
                'available': self.doc_store.bm25_documents_exist(),
                'metadata': classic_meta,
                'document_count': classic_meta.get('document_count', 0) if classic_meta else 0
            },
            'migration_available': self.doc_store.bm25_documents_exist() and not self.contextual_doc_store.contextual_bm25_documents_exist()
        }
        
        return status