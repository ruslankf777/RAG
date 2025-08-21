"""
Document Persistence Layer for BM25 and Ensemble Retrievers
Handles saving and loading documents for BM25 retriever creation
"""

import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional
from langchain.schema import Document


class DocumentStore:
    """Handles persistence of documents for BM25 retriever recreation"""
    
    def __init__(self, persist_directory: str):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        # File paths for different document stores
        self.bm25_docs_path = self.persist_directory / "bm25_documents.pkl"
        self.bm25_metadata_path = self.persist_directory / "bm25_metadata.json"
        
    def save_bm25_documents(self, documents: List[Document]) -> bool:
        """
        Save documents for BM25 retriever recreation
        
        Args:
            documents: List of Document objects to save
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Extract texts and metadatas for BM25
            texts = [doc.page_content for doc in documents]
            metadatas = [doc.metadata for doc in documents]
            
            # Save documents as pickle for exact recreation
            with open(self.bm25_docs_path, 'wb') as f:
                pickle.dump({'texts': texts, 'metadatas': metadatas}, f)
                
            # Save metadata info
            metadata_info = {
                'document_count': len(documents),
                'creation_timestamp': str(Path(self.bm25_docs_path).stat().st_mtime),
                'format_version': '1.0'
            }
            
            with open(self.bm25_metadata_path, 'w') as f:
                json.dump(metadata_info, f, indent=2)
                
            print(f"[SAVE] Saved {len(documents)} documents for BM25 to {self.bm25_docs_path}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to save BM25 documents: {e}")
            return False
    
    def load_bm25_documents(self) -> Optional[Dict[str, List]]:
        """
        Load documents for BM25 retriever recreation
        
        Returns:
            Dictionary with 'texts' and 'metadatas' keys, or None if not found
        """
        try:
            if not self.bm25_docs_path.exists():
                print(f"[INFO] BM25 documents not found at {self.bm25_docs_path}")
                return None
                
            with open(self.bm25_docs_path, 'rb') as f:
                bm25_data = pickle.load(f)
                
            print(f"[LOAD] Loaded {len(bm25_data['texts'])} documents for BM25 from {self.bm25_docs_path}")
            return bm25_data
            
        except Exception as e:
            print(f"[ERROR] Failed to load BM25 documents: {e}")
            return None
    
    def bm25_documents_exist(self) -> bool:
        """Check if BM25 documents are available"""
        return self.bm25_docs_path.exists()
    
    def get_bm25_metadata(self) -> Optional[Dict[str, Any]]:
        """Get metadata about saved BM25 documents"""
        try:
            if not self.bm25_metadata_path.exists():
                return None
                
            with open(self.bm25_metadata_path, 'r') as f:
                return json.load(f)
                
        except Exception as e:
            print(f"[WARNING] Failed to load BM25 metadata: {e}")
            return None


class EnsembleDocumentManager:
    """Manages document storage for the entire ensemble retriever system"""
    
    def __init__(self, persist_directory: str):
        self.persist_directory = persist_directory
        self.doc_store = DocumentStore(persist_directory)
        
    def save_ensemble_documents(self, 
                              all_documents: List[Document],
                              requirements_only: List[Document]) -> bool:
        """
        Save documents for ensemble retriever components
        
        Args:
            all_documents: All documents for BM25 and Chroma
            requirements_only: Requirements documents for parent retriever
            
        Returns:
            True if successful
        """
        success = True
        
        # Save documents for BM25 recreation
        if not self.doc_store.save_bm25_documents(all_documents):
            success = False
            
        return success
    
    def load_ensemble_components(self) -> Dict[str, Any]:
        """
        Load all components needed for ensemble retriever
        
        Returns:
            Dictionary with loaded components and status
        """
        components = {
            'bm25_data': self.doc_store.load_bm25_documents(),
            'bm25_available': self.doc_store.bm25_documents_exist(),
            'bm25_metadata': self.doc_store.get_bm25_metadata()
        }
        
        return components 