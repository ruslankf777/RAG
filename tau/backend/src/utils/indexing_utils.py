"""
Indexing Utilities for TAU RAG System
Provides common document processing, loading, and indexing utilities
"""

import os
import sys
import logging
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

# LangChain imports
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.retrievers import ParentDocumentRetriever
from langchain.storage import InMemoryStore
from langchain.schema import Document
from langchain_community.document_loaders import TextLoader, CSVLoader

# Local imports
from utils.contextual_generator import ContextualizerFactory
from tools.contextual_document_store import ContextualEnsembleDocumentManager
from tools.document_store import EnsembleDocumentManager

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)




class DocumentProcessor:
    """Common document processing utilities"""
    
    def __init__(self, config_service=None, contextual_settings=None, system_settings=None):
        """Initialize with configuration services"""
        self.config_service = config_service
        self.contextual_settings = contextual_settings
        self.system_settings = system_settings
        
        # Initialize contextualizer if enabled
        self.contextualizer = None
        if contextual_settings and contextual_settings.enabled:
            try:
                self.contextualizer = ContextualizerFactory.create_from_config({
                    'llm_provider': contextual_settings.llm_provider,
                    'context_generation_model': contextual_settings.context_generation_model,
                    'max_context_length': contextual_settings.max_context_length
                })
                logger.info(f"[OK] Contextualizer initialized successfully with {contextual_settings.llm_provider}/{contextual_settings.context_generation_model}")
            except Exception as e:
                logger.warning(f"Failed to initialize contextualizer: {e}")
                logger.info("Proceeding without contextual enhancement")
        
        # Initialize text splitters based on configuration
        chunk_size = system_settings.chunk_size if system_settings else 800
        chunk_overlap = system_settings.chunk_overlap if system_settings else 100
        
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " "],
            length_function=len
        )
        
        self.csv_splitter = RecursiveCharacterTextSplitter(
            chunk_size=400,
            chunk_overlap=50,
            separators=["\n", ", ", " "],
            length_function=len
        )
        
        # Parent-child splitters for ensemble retrieval
        self.parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000,
            chunk_overlap=200
        )
        
        self.child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=300,
            chunk_overlap=50
        )
    
    def load_document_by_type(self, file_path: str) -> List[Document]:
        """Load a single document based on its file type"""
        file_path_obj = Path(file_path)
        file_extension = file_path_obj.suffix.lower()
        file_name = file_path_obj.name
        
        # Check if file type is supported
        if self.system_settings and file_extension not in self.system_settings.supported_file_types:
            logger.warning(f"Unsupported file type: {file_extension}")
            return []
        
        try:
            if file_extension == '.csv':
                return self._load_csv_document(file_path, file_name, file_extension)
            else:
                return self._load_text_document(file_path, file_name, file_extension)
                
        except Exception as e:
            logger.error(f"Error loading {file_path}: {e}")
            return []
    
    def _load_csv_document(self, file_path: str, file_name: str, file_extension: str) -> List[Document]:
        """Load CSV document"""
        loader = CSVLoader(file_path=file_path, encoding='utf-8')
        documents = loader.load()
        
        # Add metadata
        for doc in documents:
            doc.metadata.update({
                'source_file': file_name,
                'document_type': 'csv_data',
                'file_extension': file_extension,
                'indexed_at': datetime.utcnow().isoformat()
            })
        
        return documents
    
    def _load_text_document(self, file_path: str, file_name: str, file_extension: str) -> List[Document]:
        """Load text-based document"""
        loader = TextLoader(file_path, encoding='utf-8')
        documents = loader.load()
        
        # Split into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Add metadata to chunks
        for chunk in chunks:
            chunk.metadata.update({
                'source_file': file_name,
                'document_type': 'text_document',
                'file_extension': file_extension,
                'indexed_at': datetime.utcnow().isoformat()
            })
        
        return chunks
    
    def apply_contextual_enhancement(self, documents: List[Document], doc_content: str = "", progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[Document]:
        """Apply contextual enhancement to documents"""
        if not self.contextualizer:
            return documents
        
        try:
            logger.info(f"Applying contextual enhancement to {len(documents)} documents...")
            
            # Prepare documents for contextualization
            doc_data = []
            for i, doc in enumerate(documents):
                doc_data.append({
                    'content': doc.page_content,
                    'metadata': {
                        **doc.metadata,
                        'doc_id': doc.metadata.get('source_file', f'doc_{i}'),
                        'chunk_id': f"{doc.metadata.get('source_file', f'doc_{i}')}_{i}",
                        'original_index': i
                    }
                })
            
            # Generate contexts
            enhanced_data = self.contextualizer.contextualize_document_chunks(
                doc_content,
                doc_data,
                parallel_threads=self.contextual_settings.parallel_threads if self.contextual_settings else 3,
                progress_callback=progress_callback
            )
            
            # Convert back to Document objects
            enhanced_documents = []
            for enhanced_chunk in enhanced_data:
                doc = Document(
                    page_content=enhanced_chunk['metadata']['original_content'],
                    metadata=enhanced_chunk['metadata']
                )
                enhanced_documents.append(doc)
            
            logger.info(f"Successfully enhanced {len(enhanced_documents)} documents")
            return enhanced_documents
            
        except Exception as e:
            logger.error(f"Error applying contextual enhancement: {e}")
            logger.info("Returning original documents without enhancement")
            return documents
    
    def create_vectorstore(self, documents: List[Document], embeddings: OpenAIEmbeddings, persist_directory: str) -> Chroma:
        """Create and persist Chroma vector store"""
        logger.info(f"Creating vector store with {len(documents)} documents...")
        
        # Ensure persist directory exists
        persist_dir = Path(persist_directory)
        persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Create vector store
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=str(persist_dir),
            collection_name="documents"
        )
        
        logger.info(f"Vector store created at {persist_dir}")
        return vectorstore


class ProductionDocumentProcessor:
    """Enhanced document processor that saves documents for BM25 persistence"""
    
    def __init__(self, data_directory: str, enable_contextual: bool = False):
        self.data_directory = Path(data_directory)
        self.embeddings = OpenAIEmbeddings()
        self.enable_contextual = enable_contextual
        
        logger.info(f"Initializing document processor: data_dir={data_directory}, contextual={enable_contextual}")
        
        # Initialize contextualizer if enabled
        self.contextualizer = None
        if enable_contextual:
            try:
                # Get configuration for contextualizer
                from services.config_service import get_config_service
                config_service = get_config_service()
                contextual_settings = config_service.get_contextual_settings()
                
                # Create contextualizer based on configuration
                self.contextualizer = ContextualizerFactory.create_from_config({
                    'llm_provider': contextual_settings.llm_provider,
                    'context_generation_model': contextual_settings.context_generation_model,
                    'max_context_length': contextual_settings.max_context_length
                })
                logger.info(f"[OK] Contextualizer initialized successfully with {contextual_settings.llm_provider}/{contextual_settings.context_generation_model}")
            except Exception as e:
                logger.warning(f"Failed to initialize contextualizer: {e}")
                logger.info("Proceeding without contextual enhancement")
                self.enable_contextual = False
        
        # Text splitters for different content types
        self.requirements_splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ". ", " "],
            length_function=len
        )
        
        self.csv_splitter = RecursiveCharacterTextSplitter(
            chunk_size=400,
            chunk_overlap=50,
            separators=["\n", ", ", " "],
            length_function=len
        )
        
        self.parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=2000,  # Larger chunks for parent documents
            chunk_overlap=200
        )
        
        self.child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=300,   # Smaller chunks for precise retrieval
            chunk_overlap=50
        )
    
    def _apply_contextual_enhancement(self, doc_content: str, chunks: List[Document], source_file: str, progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[Document]:
        """Apply contextual enhancement to document chunks."""
        try:
            logger.info(f"  [AI] Generating contexts for {len(chunks)} chunks...")
            
            # Prepare chunks for contextualization
            chunk_data = []
            for i, chunk in enumerate(chunks):
                chunk_data.append({
                    'content': chunk.page_content,
                    'metadata': {
                        **chunk.metadata,
                        'doc_id': source_file,
                        'chunk_id': f"{source_file}_{i}",
                        'original_index': i
                    }
                })
            
            # Generate contexts
            if self.contextualizer is not None:
                enhanced_chunks_data = self.contextualizer.contextualize_document_chunks(
                    doc_content, chunk_data, parallel_threads=3, progress_callback=progress_callback
                )
            else:
                # Fallback to original chunks if contextualizer is not available
                enhanced_chunks_data = chunk_data
            
            # Convert back to Document objects
            enhanced_documents = []
            for enhanced_chunk in enhanced_chunks_data:
                doc = Document(
                    page_content=enhanced_chunk['metadata']['original_content'],
                    metadata=enhanced_chunk['metadata']
                )
                enhanced_documents.append(doc)
            
            logger.info(f"  [OK] Generated contexts for {len(enhanced_documents)} chunks")
            return enhanced_documents
            
        except Exception as e:
            logger.error(f"  [ERROR] Contextual enhancement failed: {e}")
            logger.info(f"  Returning original chunks for {source_file}")
            return chunks

    def load_text_documents(self, progress_callback: Optional[Callable[[int, int, float], None]] = None) -> List[Document]:
        """Load and process all text files from data directory"""
        all_docs = []
        
        # Find all .txt files in the data directory
        txt_files = list(self.data_directory.glob("*.txt"))
        
        if not txt_files:
            logger.info("No .txt files found in data directory")
            return all_docs
        
        for file_path in txt_files:
            file_name = file_path.name
            logger.info(f"Loading {file_name}...")
            
            try:
                # Load the document
                loader = TextLoader(str(file_path), encoding='utf-8')
                documents = loader.load()
                
                # Add basic metadata
                for doc in documents:
                    doc.metadata.update({
                        'source_file': file_name,
                        'document_type': 'text_document',
                        'file_extension': '.txt'
                    })
                
                # Split into chunks
                chunks = self.requirements_splitter.split_documents(documents)
                
                # Apply contextual enhancement if enabled
                if self.enable_contextual and self.contextualizer:
                    enhanced_chunks = self._apply_contextual_enhancement(
                        documents[0].page_content, chunks, file_name, progress_callback
                    )
                    all_docs.extend(enhanced_chunks)
                else:
                    all_docs.extend(chunks)
                    
                logger.info(f"  Created {len(chunks)} chunks from {file_name}")
                
            except Exception as e:
                logger.warning(f"  [WARNING] Failed to load {file_name}: {e}")
                continue
        
        # Print contextualizer summary if used
        if self.enable_contextual and self.contextualizer:
            self.contextualizer.print_usage_summary()
            
        return all_docs

    def load_csv_documents(self) -> List[Document]:
        """Load and process all CSV files from data directory"""
        all_docs = []
        
        # Find all .csv files in the data directory
        csv_files = list(self.data_directory.glob("*.csv"))
        
        if not csv_files:
            logger.info("No .csv files found in data directory")
            return all_docs
        
        for file_path in csv_files:
            file_name = file_path.name
            logger.info(f"Loading {file_name}...")
            
            try:
                # Load CSV data
                loader = CSVLoader(file_path=str(file_path), encoding='utf-8')
                data = loader.load()
                
                # Add basic metadata to CSV documents
                for doc in data:
                    doc.metadata.update({
                        'source_file': file_name,
                        'document_type': 'csv_data',
                        'file_extension': '.csv'
                    })
                
                all_docs.extend(data)
                logger.info(f"  Created {len(data)} documents from {file_name}")
                
            except Exception as e:
                logger.warning(f"  [WARNING] Failed to load {file_name}: {e}")
                continue
        
        return all_docs

    def load_other_documents(self) -> List[Document]:
        """Load other document types (PDF, MD, etc.) from data directory"""
        all_docs = []
        
        # Support additional file types
        supported_extensions = ['.md', '.markdown', '.rst']
        
        for ext in supported_extensions:
            files = list(self.data_directory.glob(f"*{ext}"))
            
            for file_path in files:
                file_name = file_path.name
                logger.info(f"Loading {file_name}...")
                
                try:
                    # Load the document
                    loader = TextLoader(str(file_path), encoding='utf-8')
                    documents = loader.load()
                    
                    # Add basic metadata
                    for doc in documents:
                        doc.metadata.update({
                            'source_file': file_name,
                            'document_type': 'text_document',  # Markdown files should be treated as text documents
                            'file_extension': ext
                        })
                    
                    # Split into chunks using appropriate splitter
                    chunks = self.requirements_splitter.split_documents(documents)
                    
                    all_docs.extend(chunks)
                    logger.info(f"  Created {len(chunks)} chunks from {file_name}")
                    
                except Exception as e:
                    logger.warning(f"  [WARNING] Failed to load {file_name}: {e}")
                    continue
        
        return all_docs


class ProductionEnsembleIndexBuilder:
    """Production-ready ensemble index builder with proper persistence"""
    
    def __init__(self, data_directory: str, persist_directory: str, enable_contextual: bool = False, registry_service = None):
        self.data_directory = data_directory
        self.persist_directory = persist_directory
        self.enable_contextual = enable_contextual
        self.registry_service = registry_service
        self.doc_processor = ProductionDocumentProcessor(data_directory, enable_contextual)
        
        logger.info(f"Initializing index builder: data_dir={data_directory}, persist_dir={persist_directory}, contextual={enable_contextual}")
        
        # Ensure persist directory exists
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        
        # Initialize document manager (contextual if enabled, otherwise classic)
        if enable_contextual:
            self.doc_manager = ContextualEnsembleDocumentManager(persist_directory)
        else:
            self.doc_manager = EnsembleDocumentManager(persist_directory)
    
    def build_production_ensemble_system(self, progress_callback: Optional[Callable[[int, int, float], None]] = None) -> bool:
        """Build complete ensemble system with proper persistence"""
        
        logger.info("[START] Building Production Ensemble Retriever System")
        logger.info("=" * 60)
        
        # Step 1: Load all documents
        logger.info("\n1. Loading documents...")
        text_docs = self.doc_processor.load_text_documents(progress_callback)
        csv_docs = self.doc_processor.load_csv_documents()
        other_docs = self.doc_processor.load_other_documents()
        all_docs = text_docs + csv_docs + other_docs
        
        if not all_docs:
            logger.error("[ERROR] No documents found to index!")
            return False
        
        logger.info(f"Total documents loaded: {len(all_docs)}")
        
        # Step 2: Build and persist Chroma vector store
        logger.info("\n2. Building Chroma vector store...")
        vectorstore = self._build_chroma_vectorstore(all_docs)
        
        # Step 3: Save documents for BM25 recreation
        logger.info("\n3. Saving documents for BM25 retriever...")
        try:
            if self.enable_contextual:
                # Use contextual document manager method
                from tools.contextual_document_store import ContextualEnsembleDocumentManager
                contextual_manager: ContextualEnsembleDocumentManager = self.doc_manager  # type: ignore
                if not contextual_manager.save_contextual_ensemble_documents(all_docs, text_docs):
                    logger.warning("[WARNING] Failed to save contextual documents for BM25 - BM25 will use fallback")
            else:
                # Use classic document manager method
                if not self.doc_manager.save_ensemble_documents(all_docs, text_docs):
                    logger.warning("[WARNING] Failed to save documents for BM25 - BM25 will use fallback")
        except AttributeError:
            logger.warning("[WARNING] Document manager method not available - BM25 will use fallback")
        except Exception as e:
            logger.warning(f"[WARNING] Failed to save documents for BM25: {e}")
        
        # Step 4: Build ParentDocument retriever if we have text documents
        logger.info("\n4. Building ParentDocument retriever...")
        # Combine text_docs and other_docs for parent-child structure (both are text-based)
        all_text_docs = text_docs + other_docs
        if all_text_docs:
            self._build_parent_document_retriever(all_text_docs)
        else:
            logger.info("  No text documents - skipping ParentDocument retriever")
        
        # Step 5: Store chunk mappings and update status in MongoDB if registry service is available
        logger.info("\n5. Checking registry service availability...")
        if self.registry_service:
            logger.info("Registry service is available, storing chunks and updating statuses...")
            self._store_chunk_mappings(all_docs)
            self._update_document_statuses(all_docs)
        else:
            logger.warning("No registry service available - skipping chunk storage and status updates")
        
        logger.info("\n[SUCCESS] Production Ensemble System Build Complete!")
        logger.info("\nYou can now use the AgenticVectorStoreManager to load:")
        logger.info("  - Chroma vectorstore (from persist directory)")
        logger.info("  - BM25 retriever (from saved documents)")
        logger.info("  - ParentDocument retriever (if available)")
        
        return True
    
    def _build_chroma_vectorstore(self, documents: List[Document]) -> Chroma:
        """Build and persist Chroma vector store"""
        
        logger.info(f"  Building Chroma vector store with {len(documents)} documents...")
        
        # Create new Chroma vector store
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=self.doc_processor.embeddings,
            persist_directory=self.persist_directory,
            collection_name="documents"  # Match the config default
        )
        
        logger.info(f"  [OK] Chroma: Indexed {len(documents)} documents to {self.persist_directory}")
        return vectorstore
    
    def _build_parent_document_retriever(self, text_docs: List[Document]):
        """Build ParentDocument retriever with proper persistence"""
        
        # Use text documents for parent-child relationship
        # (CSV data typically doesn't benefit from this approach)
        text_docs_only = [doc for doc in text_docs if doc.metadata.get('document_type') == 'text_document']
        
        if not text_docs_only:
            logger.info("  No text documents for parent retriever")
            return
        
        logger.info(f"  Building ParentDocument retriever with {len(text_docs_only)} text documents...")
        
        # Create vector store for child documents using config
        from services.config_service import get_config_service
        config = get_config_service()
        parent_persist_dir = config.parent_persist_directory
        
        # Create vector store for child documents
        child_vectorstore = Chroma(
            collection_name="parent_documents",  # Match the config default
            embedding_function=self.doc_processor.embeddings,
            persist_directory=parent_persist_dir
        )
        
        # Create document store for parent documents
        parent_store = InMemoryStore()
        
        # Create ParentDocument retriever
        parent_retriever = ParentDocumentRetriever(
            vectorstore=child_vectorstore,
            docstore=parent_store,
            child_splitter=self.doc_processor.child_splitter,
            parent_splitter=self.doc_processor.parent_splitter,
            search_kwargs={"k": 6}
        )
        
        # Add documents to parent retriever
        parent_retriever.add_documents(text_docs_only)
        
        logger.info(f"  [OK] ParentDocument: Indexed {len(text_docs_only)} text documents to {parent_persist_dir}")
    
    def _store_chunk_mappings(self, all_docs: List[Document]) -> None:
        """Store chunk mappings in MongoDB using the existing registry service"""
        if not self.registry_service:
            logger.warning("No registry service available for chunk storage")
            return
        
        try:
            # Group chunks by source file
            chunks_by_file = {}
            for doc in all_docs:
                source_file = doc.metadata.get('source_file')
                if source_file:
                    if source_file not in chunks_by_file:
                        chunks_by_file[source_file] = []
                    chunks_by_file[source_file].append(doc)
            
            # Store chunks for each file
            for filename, chunks in chunks_by_file.items():
                try:
                    # Find document in registry
                    documents = self.registry_service.list_documents({'filename': filename})
                    if documents:
                        doc_id = str(documents[0]['_id'])
                        
                        # Convert chunks to storage format
                        chunk_data = []
                        for i, chunk in enumerate(chunks):
                            chunk_data.append({
                                'chunk_id': f"{filename}_{i}",
                                'content': chunk.page_content,
                                'metadata': chunk.metadata
                            })
                        
                        # Use existing store_chunk_mappings method
                        success = self.registry_service.store_chunk_mappings(doc_id, chunk_data)
                        if success:
                            logger.info(f"  Stored {len(chunks)} chunks for {filename}")
                        else:
                            logger.warning(f"  Failed to store chunks for {filename}")
                    else:
                        logger.warning(f"  Document not found in registry: {filename}")
                        
                except Exception as e:
                    logger.error(f"  Error storing chunks for {filename}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error in chunk storage: {e}")
    
    def _store_chunk_mappings(self, all_docs: List[Document]) -> None:
        """Store chunk mappings in MongoDB using the existing registry service"""
        if not self.registry_service:
            logger.warning("No registry service available for chunk storage")
            return
        
        try:
            logger.info("Starting chunk storage process...")
            
            # Group chunks by source file
            chunks_by_file = {}
            for doc in all_docs:
                source_file = doc.metadata.get('source_file')
                if source_file:
                    if source_file not in chunks_by_file:
                        chunks_by_file[source_file] = []
                    chunks_by_file[source_file].append(doc)
            
            logger.info(f"Found {len(chunks_by_file)} unique files with chunks to store")
            
            # Store chunks for each file
            for filename, chunks in chunks_by_file.items():
                try:
                    logger.info(f"  Storing {len(chunks)} chunks for {filename}")
                    
                    # Find document in registry
                    documents = self.registry_service.list_documents({'filename': filename})
                    if documents:
                        doc_id = str(documents[0]['_id'])
                        
                        # Convert chunks to storage format
                        chunk_data = []
                        for i, chunk in enumerate(chunks):
                            chunk_data.append({
                                'chunk_id': f"{filename}_{i}",
                                'content': chunk.page_content,
                                'metadata': chunk.metadata
                            })
                        
                        # Use existing store_chunk_mappings method
                        success = self.registry_service.store_chunk_mappings(doc_id, chunk_data)
                        if success:
                            logger.info(f"    ✅ Successfully stored {len(chunks)} chunks for {filename}")
                        else:
                            logger.warning(f"    ❌ Failed to store chunks for {filename}")
                    else:
                        logger.warning(f"    ❌ Document not found in registry: {filename}")
                        
                except Exception as e:
                    logger.error(f"    ❌ Error storing chunks for {filename}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error in chunk storage: {e}")
    
    def _update_document_statuses(self, all_docs: List[Document]) -> None:
        """Update document statuses to 'indexed' in MongoDB"""
        if not self.registry_service:
            logger.warning("No registry service available for status update")
            return
        
        try:
            logger.info("Starting document status update process...")
            
            # Test registry service connection
            try:
                test_docs = self.registry_service.list_documents()
                logger.info(f"Registry service test successful - found {len(test_docs)} documents")
            except Exception as e:
                logger.error(f"Registry service test failed: {e}")
                return
            
            # Get unique filenames from documents
            filenames = set()
            for doc in all_docs:
                source_file = doc.metadata.get('source_file')
                if source_file:
                    filenames.add(source_file)
            
            logger.info(f"Found {len(filenames)} unique files to update: {list(filenames)}")
            
            # Get all documents in registry for comparison
            all_registry_docs = self.registry_service.list_documents()
            registry_filenames = [doc['filename'] for doc in all_registry_docs]
            logger.info(f"Registry contains {len(registry_filenames)} documents: {registry_filenames}")
            
            # Update status for each file
            for filename in filenames:
                try:
                    logger.info(f"  Looking for document: {filename}")
                    
                    # Try exact match first
                    documents = self.registry_service.list_documents({'filename': filename})
                    
                    # If not found, try partial match
                    if not documents:
                        logger.info(f"    Exact match not found, trying partial match...")
                        for reg_doc in all_registry_docs:
                            if filename in reg_doc['filename'] or reg_doc['filename'] in filename:
                                logger.info(f"    Found potential match: {reg_doc['filename']}")
                                documents = [reg_doc]
                                break
                    
                    # If still not found, try case-insensitive match
                    if not documents:
                        logger.info(f"    Partial match not found, trying case-insensitive match...")
                        for reg_doc in all_registry_docs:
                            if filename.lower() == reg_doc['filename'].lower():
                                logger.info(f"    Found case-insensitive match: {reg_doc['filename']}")
                                documents = [reg_doc]
                                break
                    
                    if documents:
                        doc_id = str(documents[0]['_id'])
                        current_status = documents[0].get('status', 'unknown')
                        
                        logger.info(f"    Found document with ID: {doc_id}, current status: {current_status}")
                        
                        # Update status to indexed
                        success = self.registry_service.update_document_status(doc_id, 'indexed')
                        if success:
                            logger.info(f"    ✅ Updated {filename} status to 'indexed'")
                        else:
                            logger.warning(f"    ❌ Failed to update {filename} status to 'indexed'")
                    else:
                        logger.warning(f"    ❌ Document not found in registry: {filename}")
                        logger.info(f"    Available in registry: {registry_filenames}")
                        
                except Exception as e:
                    logger.error(f"    ❌ Error updating status for {filename}: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error in status update: {e}")


def run_production_indexing(data_directory: str | None = None, persist_directory: str | None = None, enable_contextual: bool = True, progress_callback: Optional[Callable[[int, int, float], None]] = None) -> bool:
    """
    Main function to run production indexing
    
    Args:
        data_directory: Directory containing source documents (uses config default if None)
        persist_directory: Directory to persist indices (uses config default if None)
        enable_contextual: Whether to enable contextual enhancement (default: True)
        progress_callback: Optional callback for contextual generation progress updates
        
    Returns:
        True if successful, False otherwise
    """
    
    # Use config defaults if not provided
    if data_directory is None or persist_directory is None:
        from services.config_service import get_config_service
        config = get_config_service()
        
        if data_directory is None:
            data_directory = config.persist_directory
            logger.info(f"Using default data directory: {data_directory}")
        
        if persist_directory is None:
            persist_directory = config.persist_directory
            logger.info(f"Using default persist directory: {persist_directory}")
    
    logger.info(f"Starting production indexing: data_dir={data_directory}, persist_dir={persist_directory}, contextual={enable_contextual}")
    
    # Verify data directory exists
    if not Path(data_directory).exists():
        logger.error(f"[ERROR] Data directory not found: {data_directory}")
        return False
    
    # Build the system
    builder = ProductionEnsembleIndexBuilder(data_directory, persist_directory, enable_contextual)
    return builder.build_production_ensemble_system(progress_callback)


if __name__ == "__main__":
    # Example usage - no parameters needed, uses config defaults
    success = run_production_indexing()
    
    if success:
        logger.info("\n[SUCCESS] Indexing completed successfully!")
        logger.info("You can now run your production system with the AgenticVectorStoreManager")
    else:
        logger.error("\n[ERROR] Indexing failed!") 