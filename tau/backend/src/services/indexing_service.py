"""
Indexing Service for TAU RAG System
Handles document indexing and vector store management
"""

import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain.schema import Document

from services.config_service import get_config_service
from services.document_registry_service import get_document_registry_service
from utils.indexing_utils import ProductionEnsembleIndexBuilder

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IndexingService:
    """Service for managing document indexing and vector stores"""
    
    def __init__(self):
        self.config = get_config_service()
        
        # Get OpenAI API key from config service
        openai_api_key = self.config.get_api_key("OPENAI_API_KEY")
        if not openai_api_key:
            raise ValueError("OpenAI API key not configured. Please set OPENAI_API_KEY in environment or MongoDB.")
        
        self.embeddings = OpenAIEmbeddings(openai_api_key=openai_api_key)
        self.registry_service = get_document_registry_service()
        
        # Get settings from config
        self.system_settings = self.config.get_system_settings()
        self.contextual_settings = self.config.get_contextual_settings()
    
    def index_documents(self, file_paths: List[str], progress_callback: Optional[Callable[[int, int, float], None]] = None) -> Dict[str, Any]:
        """
        Index documents from file paths using ProductionEnsembleIndexBuilder
        
        Args:
            file_paths: List of file paths to index
            progress_callback: Optional callback for progress updates
            
        Returns:
            Dictionary with indexing results
        """
        logger.info(f"Starting indexing of {len(file_paths)} documents using ensemble system")
        
        indexed_files = []
        failed_files = []
        
        try:
            # Step 1: Prepare temporary data directory with files
            import tempfile
            import shutil
            
            with tempfile.TemporaryDirectory() as temp_data_dir:
                logger.info(f"Preparing files in temporary directory: {temp_data_dir}")
                
                # Copy files to temp directory and register in document registry
                for i, file_path in enumerate(file_paths):
                    try:
                        file_path_obj = Path(file_path)
                        if not file_path_obj.exists():
                            logger.warning(f"File not found: {file_path}")
                            failed_files.append(file_path)
                            continue
                            
                        # Register document in registry
                        file_info = {
                            'filename': file_path_obj.name,
                            'file_path': file_path,
                            'file_size': file_path_obj.stat().st_size,
                            'file_type': file_path_obj.suffix.lower(),
                            'original_filename': file_path_obj.name
                        }
                        
                        # Generate operation ID for this batch
                        operation_id = f"indexing_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
                        
                        # Register document
                        doc_id = self.registry_service.register_document(file_info, operation_id)
                        self.registry_service.update_document_status(doc_id, 'processing')
                        
                        # Copy file to temp directory
                        temp_file_path = Path(temp_data_dir) / file_path_obj.name
                        shutil.copy2(file_path, temp_file_path)
                        indexed_files.append(file_path)
                        
                        logger.info(f"Prepared {file_path} ({i+1}/{len(file_paths)})")
                        
                        # Call progress callback for preparation phase
                        if progress_callback:
                            progress = (i + 1) / len(file_paths) * 0.1  # 10% for preparation
                            progress_callback(i + 1, len(file_paths), progress)
                            
                    except Exception as e:
                        logger.error(f"Error preparing {file_path}: {e}")
                        failed_files.append(file_path)
                
                if not indexed_files:
                    logger.error("No files found to index!")
                    return {
                        "success": False,
                        "message": "No files found to index",
                        "indexed_files": [],
                        "failed_files": failed_files,
                        "total_documents": 0
                    }
                
                
                # Step 2: Use ProductionEnsembleIndexBuilder to build complete system
                logger.info(f"Building ensemble system from {len(indexed_files)} prepared files...")
                
                # Create ensemble builder
                builder = ProductionEnsembleIndexBuilder(
                    data_directory=temp_data_dir,
                    persist_directory=self.config.persist_directory,
                    enable_contextual=self.contextual_settings.enabled,
                    registry_service=self.registry_service
                )
                
                # Wrap progress callback to account for preparation phase
                def adjusted_progress_callback(current, total, progress):
                    if progress_callback:
                        # 10% for preparation, 90% for ensemble building
                        adjusted_progress = 0.1 + (progress * 0.9)
                        progress_callback(current, total, adjusted_progress)
                
                # Build the complete ensemble system
                success = builder.build_production_ensemble_system(
                    progress_callback=adjusted_progress_callback
                )
                
                if not success:
                    return {
                        "success": False,
                        "message": "Ensemble system building failed",
                        "indexed_files": [],
                        "failed_files": indexed_files + failed_files,
                        "total_documents": 0
                    }
                

                
                # Success
                logger.info(f"Successfully indexed {len(indexed_files)} documents using ensemble system")
                
                return {
                    "success": True,
                    "message": f"Successfully indexed {len(indexed_files)} documents with complete ensemble system (main + parent-child + BM25)",
                    "indexed_files": indexed_files,
                    "failed_files": failed_files,
                    "total_documents": len(indexed_files),
                    "vectorstore_path": self.config.persist_directory,
                    "parent_vectorstore_path": self.config.parent_persist_directory
                }
                
        except Exception as e:
            logger.error(f"Error during ensemble indexing: {e}")
            return {
                "success": False,
                "message": f"Error during ensemble indexing: {e}",
                "indexed_files": indexed_files,
                "failed_files": failed_files + [fp for fp in file_paths if fp not in indexed_files],
                "total_documents": 0
            }
    
    def get_indexing_status(self) -> Dict[str, Any]:
        """Get current indexing status and statistics"""
        try:
            # Use the properly resolved persist directory path
            persist_dir_path = self.config.persist_directory
            persist_dir = Path(persist_dir_path)
            
            if not persist_dir.exists():
                return {
                    "status": "not_initialized",
                    "message": f"No vector store found at {persist_dir_path}",
                    "document_count": 0,
                    "last_indexed": None
                }
            
            # Try to load existing vector store using the actual collection name
            # Note: The actual collection name is "documents" regardless of config
            vectorstore = None
            try:
                vectorstore = Chroma(
                    collection_name="documents",
                    embedding_function=self.embeddings,
                    persist_directory=str(persist_dir)
                )
                
                # Get collection info
                collection = vectorstore._collection
                count = collection.count()
                
                return {
                    "status": "ready",
                    "message": f"Vector store ready with {count} documents",
                    "document_count": count,
                    "last_indexed": None,  # Could be enhanced to track this
                    "persist_directory": str(persist_dir)
                }
            finally:
                # Ensure proper cleanup
                if vectorstore is not None:
                    try:
                        vectorstore._client.reset()
                    except:
                        pass
            
        except Exception as e:
            logger.error(f"Error getting indexing status: {e}")
            return {
                "status": "error",
                "message": f"Error: {e}",
                "document_count": 0,
                "last_indexed": None
            }
    
    def clear_index(self) -> Dict[str, Any]:
        """Clear the current index"""
        try:
            persist_dir = Path(self.config.persist_directory)
            
            if persist_dir.exists():
                # Remove the directory
                import shutil
                shutil.rmtree(persist_dir)
                logger.info(f"Cleared index at {persist_dir}")
        
            return {
                        "success": True,
                        "message": "Index cleared successfully"
                    }

    
        except Exception as e:
            logger.error(f"Error clearing index: {e}")
            return {
                    "success": False,
                    "message": f"Error clearing index: {e}"
                }


# Global indexing service instance
_indexing_service = None


def get_indexing_service() -> IndexingService:
    """Get the global indexing service instance"""
    global _indexing_service
    if _indexing_service is None:
        _indexing_service = IndexingService()
    return _indexing_service