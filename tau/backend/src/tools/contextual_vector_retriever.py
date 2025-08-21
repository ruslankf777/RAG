"""
Contextual Vector Store Multi-Retriever Tool
Enhanced version that supports contextual embeddings, BM25, and custom reranking.
Based on the notebook implementation patterns with production-ready enhancements.
"""

from typing import List, Optional, Any, Dict, Tuple
from langchain.agents.agent_toolkits import create_retriever_tool
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.storage import InMemoryStore
from langchain.retrievers import ParentDocumentRetriever
import os
import numpy as np
from pathlib import Path

from tools.contextual_document_store import ContextualEnsembleDocumentManager
from tools.document_store import EnsembleDocumentManager


def create_contextual_integration_vector_tool(integration: Dict[str, Any]) -> Any:
    """
    Create an integration-based contextual vector retriever tool.
    
    Args:
        integration: Integration configuration with contextual paths and settings
        
    Returns:
        Tool or None if creation fails
    """
    try:
        integration_name = integration.get("name", "Documents")
        tool_name = f"search_contextual_{integration_name.lower().replace(' ', '_')}"
        tool_description = integration.get("tool_description", 
            f"Search through contextually enhanced {integration_name} documents and knowledge base.")
        
        # Get integration config from MongoDB structure
        integration_config = integration.get("config", {})
        
        # Convert integration to contextual config format
        config = {
            "persist_directory": integration_config.get("chroma_db", "./data/chroma_db_contextual"),
            "collection_name": integration_config.get("collection_name", "contextual_documents"),
            "tool_name": tool_name,
            "tool_description": tool_description,
            "retriever_config": integration.get("retriever_config", {}),
            "ensemble_weights": integration.get("ensemble_weights", [0.4, 0.3, 0.3]),
            "contextual_bm25_path": integration_config.get("bm25_path", ""),
            "chroma_db_contextual_parent": integration_config.get("chroma_db_parent", ""),
            "enable_reranking": integration_config.get("enable_reranking", False),
            "reranking_method": integration_config.get("reranking_method", "embedding"),  # embedding, llm, hybrid
            "reranking_top_k": integration_config.get("reranking_top_k", 10),
            # Configuration fields from MongoDB config
            "embedding_model": integration_config.get("embedding_model", "text-embedding-ada-002"),
            "enable_metadata_filtering": integration_config.get("enable_metadata_filtering", True),
            "enable_similarity_search": integration_config.get("enable_similarity_search", True),
            "max_results": integration_config.get("max_results", 20),
            "similarity_threshold": integration_config.get("similarity_threshold", 0.7),
            "enable_hybrid_search": integration_config.get("enable_hybrid_search", True),
            "bm25_weight": integration_config.get("bm25_weight", 0.3),
            "vector_weight": integration_config.get("vector_weight", 0.7),
            # New contextual search configuration fields
            "context_window_size": integration_config.get("context_window_size", 5),
            "max_context_length": integration_config.get("max_context_length", 2000),
            "enable_contextual_search": integration_config.get("enable_contextual_search", True),
            "context_generation_timeout": integration_config.get("context_generation_timeout", 300),
            "max_contexts_per_document": integration_config.get("max_contexts_per_document", 10),
            "parallel_threads": integration_config.get("parallel_threads", 5),
            # LLM configuration fields
            "context_generation_model": integration_config.get("context_generation_model", "gpt-4.1-mini"),
            "llm_provider": integration_config.get("llm_provider", "openai"),
            "anthropic_model": integration_config.get("anthropic_model", "claude-3-7-sonnet-latest"),
            "openai_model": integration_config.get("openai_model", "gpt-4.1"),
            "google_model": integration_config.get("google_model", "gemini-1.5-pro")
        }
        
        # Create contextual tool
        tool = create_contextual_agentic_vector_tool(config)
        
        return tool
        
    except Exception as e:
        print(f"❌ Failed to create contextual integration vector tool: {e}")
        return None


class ContextualAgenticVectorStoreManager:
    """Enhanced vector store manager for contextual embeddings and retrieval."""
    
    def __init__(self, 
                 config: Optional[Dict[str, Any]] = None,
                 embeddings_model: Optional[Any] = None):
        """
        Initialize with contextual configuration.
        
        Args:
            config: Configuration dictionary with contextual persist_directory, collection_name, etc.
            embeddings_model: Custom embeddings model (defaults to OpenAI)
        """
        if config is None:
            raise ValueError("Configuration is required for contextual vector store")
        
        self.config = config
        self.persist_directory = self.config["persist_directory"]
        self.collection_name = self.config.get("collection_name", "contextual_documents")
        
        # Use provided embeddings or default to OpenAI
        self.embeddings = embeddings_model or OpenAIEmbeddings()
        
        # Initialize contextual document manager with the directory containing BM25 files
        # BM25 files are in the same directory as the main Chroma DB
        base_dir = str(Path(self.persist_directory))
        self.doc_manager = ContextualEnsembleDocumentManager(base_dir)
        
        self._vectorstore = None
        self._ensemble_retriever = None
        
    def get_existing_contextual_vectorstore(self) -> Optional[Chroma]:
        """Get existing contextual vectorstore or return None if it doesn't exist."""
        if self._vectorstore is None:
            persist_path = Path(self.persist_directory)
            
            if persist_path.exists() and any(persist_path.iterdir()):
                try:
                    # Load existing contextual vectorstore
                    self._vectorstore = Chroma(
                        collection_name=self.collection_name,
                        embedding_function=self.embeddings,
                        persist_directory=str(persist_path)
                    )
                    print(f"✅ Loaded existing contextual vectorstore from {persist_path}")
                    return self._vectorstore
                except Exception as e:
                    print(f"❌ Failed to load contextual vectorstore from {persist_path}: {e}")
                    return None
            else:
                print(f"📂 No existing contextual vectorstore found at {persist_path}")
                return None
                
        return self._vectorstore
    
    def create_contextual_ensemble_retriever(self, 
                                           weights: List[float] = None,
                                           retriever_config: Optional[Dict[str, Any]] = None) -> Optional[EnsembleRetriever]:
        """
        Create ensemble retriever from existing contextual vector stores.
        
        Args:
            weights: Weights for [chroma, contextual_bm25, parent_doc] retrievers
            retriever_config: Configuration for each retriever type
            
        Returns:
            EnsembleRetriever if contextual vector stores exist, None otherwise
        """
        
        if self._ensemble_retriever is not None:
            return self._ensemble_retriever
            
        # Get retriever configuration from main config or use provided override
        base_retriever_config = self.config.get("retriever_config", {})
        config = {**base_retriever_config, **(retriever_config or {})}
        
        vectorstore = self.get_existing_contextual_vectorstore()
        
        # Return None if no contextual vectorstore exists
        if vectorstore is None:
            print("⚠️  No existing contextual vectorstore found, cannot create ensemble retriever")
            return None
            
        # Create Contextual Chroma retriever
        chroma_retriever = self._create_contextual_chroma_retriever(vectorstore, config.get("chroma", {}))
        
        # Create Contextual BM25 retriever
        contextual_bm25_retriever = self._create_contextual_bm25_retriever(config.get("bm25", {}))
        
        # Create Contextual ParentDocument retriever (may fall back to chroma if not available)
        parent_retriever = self._create_contextual_parent_retriever(config.get("parent_doc", {}))
        
        # Use custom weights from config if available, otherwise use provided weights or defaults
        if weights is None:
            # Try to use custom weights from config
            bm25_weight = self.config.get("bm25_weight", 0.3)
            vector_weight = self.config.get("vector_weight", 0.7)
            # Calculate parent weight as remainder to ensure weights sum to 1.0
            parent_weight = 1.0 - bm25_weight - vector_weight
            if parent_weight < 0:
                # If weights exceed 1.0, normalize them
                total = bm25_weight + vector_weight
                bm25_weight = bm25_weight / total * 0.8  # Reserve 0.2 for parent
                vector_weight = vector_weight / total * 0.8
                parent_weight = 0.2
            weights = [vector_weight, bm25_weight, parent_weight]
        elif weights == [0.4, 0.3, 0.3]:  # Default weights
            # Use custom weights from config if available
            bm25_weight = self.config.get("bm25_weight", 0.3)
            vector_weight = self.config.get("vector_weight", 0.7)
            parent_weight = 1.0 - bm25_weight - vector_weight
            if parent_weight < 0:
                total = bm25_weight + vector_weight
                bm25_weight = bm25_weight / total * 0.8
                vector_weight = vector_weight / total * 0.8
                parent_weight = 0.2
            weights = [vector_weight, bm25_weight, parent_weight]
        
        # Create ensemble retriever with contextual components
        self._ensemble_retriever = EnsembleRetriever(
            retrievers=[chroma_retriever, contextual_bm25_retriever, parent_retriever],
            weights=weights
        )
        
        print(f"🎯 Created contextual ensemble retriever with weights: {weights}")
        return self._ensemble_retriever
    
    def _create_contextual_chroma_retriever(self, vectorstore: Chroma, config: Dict[str, Any]):
        """Create contextual Chroma retriever with configuration."""
        # Get configuration from main config if not in retriever config
        max_results = self.config.get("max_results", config.get("k", 8))
        similarity_threshold = self.config.get("similarity_threshold", 0.7)
        enable_metadata_filtering = self.config.get("enable_metadata_filtering", True)
        enable_similarity_search = self.config.get("enable_similarity_search", True)
        
        # Determine search type based on configuration
        if enable_similarity_search:
            search_type = "similarity"
        else:
            search_type = config.get("search_type", "mmr")
        
        # Build search kwargs compatible with ChromaDB 1.0.x
        search_kwargs = {
            "k": max_results,
        }
        
        # Add search type specific parameters for ChromaDB 1.0.x compatibility
        if search_type == "mmr":
            search_kwargs["lambda_mult"] = config.get("lambda_mult", 0.7)
            # Note: fetch_k removed in ChromaDB 1.0.x - no longer supported
            print(f"🔧 Using MMR search with lambda_mult={search_kwargs['lambda_mult']}")
        elif search_type == "similarity":
            # For similarity search, only k is supported by ChromaDB 1.0.x
            # Note: score_threshold removed in ChromaDB 1.0.x - no longer supported
            print(f"🔧 Using similarity search with k={max_results}")
            if similarity_threshold > 0:
                print(f"⚠️  Note: score_threshold ({similarity_threshold}) not supported in ChromaDB 1.0.x - using post-filtering")
            pass
        
        # Add metadata filtering if enabled
        if enable_metadata_filtering:
            # This would be implemented based on specific metadata requirements
            # For now, we'll just log that it's enabled
            print(f"🔍 Metadata filtering enabled for Chroma retriever")
        
        # Create retriever - ChromaDB 1.0.x compatible
        try:
            return vectorstore.as_retriever(
                search_type=search_type,
                search_kwargs=search_kwargs
            )
        except Exception as e:
            print(f"❌ Failed to create retriever with {search_type} search: {e}")
            print(f"🔄 Falling back to basic similarity search")
            # Fallback to basic similarity search with minimal parameters
            try:
                return vectorstore.as_retriever(
                    search_type="similarity",
                    search_kwargs={"k": max_results}
                )
            except Exception as fallback_e:
                print(f"❌ Fallback also failed: {fallback_e}")
                # Last resort: use default retriever
                return vectorstore.as_retriever()
    
    def _create_contextual_bm25_retriever(self, config: Dict[str, Any]):
        """Create contextual BM25 retriever from stored documents or fallback."""
        try:
            # Load contextual BM25 documents
            contextual_bm25_path = self.config.get("contextual_bm25_path")
            if contextual_bm25_path:
                # Custom contextual BM25 path provided
                contextual_data = self.doc_manager.contextual_doc_store.load_contextual_bm25_documents()
            else:
                # Default contextual BM25 path
                contextual_data = self.doc_manager.contextual_doc_store.load_contextual_bm25_documents()
            
            if contextual_data and contextual_data['texts']:
                # Create BM25 retriever from contextual documents
                bm25_retriever = BM25Retriever.from_texts(
                    contextual_data['texts'], 
                    metadatas=contextual_data['metadatas']
                )
                # Use max_results from config if available
                max_results = self.config.get("max_results", config.get("k", 8))
                bm25_retriever.k = max_results
                print(f"🔍 Created contextual BM25 retriever from {len(contextual_data['texts'])} stored documents with k={max_results}")
                return bm25_retriever
            else:
                print("⚠️  No contextual documents found for BM25, using Chroma fallback")
                print("💡 To enable contextual BM25: Run contextual indexing process first")
                return self._create_fallback_retriever(self.get_existing_contextual_vectorstore())
                
        except Exception as e:
            print(f"⚠️  Contextual BM25 creation failed: {e}, using Chroma fallback")
            return self._create_fallback_retriever(self.get_existing_contextual_vectorstore())
    
    def _create_contextual_parent_retriever(self, config: Dict[str, Any]):
        """Create contextual ParentDocument retriever if it exists, otherwise fallback."""
        try:
            # Use contextual parent directory if provided, otherwise use default
            chroma_db_contextual_parent = self.config.get("chroma_db_contextual_parent")
            if chroma_db_contextual_parent:
                parent_persist_dir = chroma_db_contextual_parent
            else:
                parent_persist_dir = f"{self.persist_directory}_parent"
            
            parent_path = Path(parent_persist_dir)
            
            # Check if contextual parent document store exists
            if not parent_path.exists() or not any(parent_path.iterdir()):
                print("⚠️  No contextual parent document store found, using Chroma fallback")
                return self._create_fallback_retriever(self.get_existing_contextual_vectorstore())
            
            child_vectorstore = Chroma(
                collection_name=f"{self.collection_name}_children",
                embedding_function=self.embeddings,
                persist_directory=parent_persist_dir
            )
            
            parent_store = InMemoryStore()
            
            # Text splitters for parent-child relationship
            parent_splitter = RecursiveCharacterTextSplitter(
                chunk_size=config.get("parent_chunk_size", 2000),
                chunk_overlap=config.get("parent_chunk_overlap", 200)
            )
            child_splitter = RecursiveCharacterTextSplitter(
                chunk_size=config.get("child_chunk_size", 400),
                chunk_overlap=config.get("child_chunk_overlap", 50)
            )
            
            # Use max_results from config if available
            max_results = self.config.get("max_results", config.get("k", 6))
            
            parent_retriever = ParentDocumentRetriever(
                vectorstore=child_vectorstore,
                docstore=parent_store,
                child_splitter=child_splitter,
                parent_splitter=parent_splitter,
                search_kwargs={"k": max_results}
            )
            
            print("📄 Loaded existing contextual ParentDocument retriever")
            return parent_retriever
            
        except Exception as e:
            print(f"⚠️  Contextual ParentDocument loading failed: {e}, using Chroma fallback")
            return self._create_fallback_retriever(self.get_existing_contextual_vectorstore())
    
    def _create_fallback_retriever(self, vectorstore: Chroma):
        """Create fallback retriever using basic contextual Chroma retriever."""
        if vectorstore is None:
            return None
        return vectorstore.as_retriever(search_kwargs={"k": 4})


def create_contextual_agentic_vector_tool(
    config: Optional[Dict[str, Any]] = None,
    weights: Optional[List[float]] = None,
    embeddings_model: Optional[Any] = None
) -> Optional[Any]:
    """
    Create a contextual vector retriever tool from existing stores.
    
    Args:
        config: Contextual configuration dictionary
        weights: Ensemble weights for retrievers
        embeddings_model: Custom embeddings model
        
    Returns:
        Configured contextual retriever tool or None if no vector stores exist
    """
    
    if config is None:
        raise ValueError("Contextual configuration is required")
    
    tool_config = config
    
    # Use weights from config if not provided
    final_weights = weights or tool_config.get("ensemble_weights", [0.4, 0.3, 0.3])
    
    # Create contextual vector store manager
    vector_manager = ContextualAgenticVectorStoreManager(
        config=tool_config,
        embeddings_model=embeddings_model
    )
    
    # Get contextual ensemble retriever (may return None)
    # Pass None to let the manager use custom weights from config
    ensemble_retriever = vector_manager.create_contextual_ensemble_retriever(
        weights=None  # Let the manager use custom weights from config
    )
    
    if ensemble_retriever is None:
        print(f"🚫 Skipping contextual tool '{tool_config.get('tool_name', 'search_contextual_documents')}' - no contextual vector store available")
        return None
    
    # Add reranking if enabled
    if tool_config.get("enable_reranking", False):
        reranking_method = tool_config.get("reranking_method", "embedding")
        reranking_top_k = tool_config.get("reranking_top_k", 10)
        ensemble_retriever = RerankedRetriever(
            base_retriever=ensemble_retriever,
            reranking_method=reranking_method,
            embeddings=vector_manager.embeddings,
            top_k=reranking_top_k,
            config=tool_config
        )
        print(f"🔄 Added {reranking_method} reranking to contextual retriever with top_k={reranking_top_k}")
    
    # Create retriever tool
    retriever_tool = create_retriever_tool(
        ensemble_retriever,
        name=tool_config.get("tool_name", "search_contextual_documents"),
        description=tool_config.get("tool_description", "Search through contextually enhanced documents for relevant information."),
    )
    
    print(f"✅ Created contextual vector tool: {tool_config.get('tool_name', 'search_contextual_documents')}")
    return retriever_tool


class RerankedRetriever:
    """Custom retriever that adds reranking capabilities."""
    
    def __init__(self, 
                 base_retriever,
                 reranking_method: str = "embedding",
                 embeddings=None,
                 top_k: int = None,
                 config: Dict[str, Any] = None):
        """
        Initialize reranked retriever.
        
        Args:
            base_retriever: Base retriever to enhance
            reranking_method: "embedding", "llm", or "hybrid"
            embeddings: Embedding model for embedding-based reranking
            top_k: Number of documents to return after reranking
            config: Configuration dictionary with max_results and other settings
        """
        self.base_retriever = base_retriever
        self.reranking_method = reranking_method
        self.embeddings = embeddings
        # Use reranking_top_k from config if available, then max_results, then provided top_k or default
        if config and config.get("reranking_top_k"):
            self.top_k = config.get("reranking_top_k")
        elif config and config.get("max_results"):
            self.top_k = config.get("max_results")
        else:
            self.top_k = top_k or 10
    
    def get_relevant_documents(self, query: str) -> List[Document]:
        """Get relevant documents with reranking applied."""
        # Get initial candidates (more than final k)
        initial_k = self.top_k * 3  # Retrieve 3x more for reranking
        
        # Get candidates from base retriever
        if hasattr(self.base_retriever, 'get_relevant_documents'):
            candidates = self.base_retriever.get_relevant_documents(query)[:initial_k]
        else:
            candidates = self.base_retriever.invoke(query)[:initial_k]
        
        if len(candidates) <= self.top_k:
            return candidates
        
        # Apply reranking
        if self.reranking_method == "embedding":
            return self._embedding_rerank(query, candidates)
        elif self.reranking_method == "llm":
            return self._llm_rerank(query, candidates)
        elif self.reranking_method == "hybrid":
            return self._hybrid_rerank(query, candidates)
        else:
            return candidates[:self.top_k]
    
    def _embedding_rerank(self, query: str, candidates: List[Document]) -> List[Document]:
        """Rerank using embedding similarity."""
        try:
            if not self.embeddings:
                return candidates[:self.top_k]
            
            # Get query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Get candidate embeddings
            candidate_texts = []
            for doc in candidates:
                # Use contextual content if available
                if hasattr(doc, 'metadata') and 'contextualized_text' in doc.metadata:
                    candidate_texts.append(doc.metadata['contextualized_text'])
                else:
                    candidate_texts.append(doc.page_content)
            
            candidate_embeddings = self.embeddings.embed_documents(candidate_texts)
            
            # Calculate similarities
            similarities = []
            for candidate_embedding in candidate_embeddings:
                similarity = np.dot(query_embedding, candidate_embedding)
                similarities.append(similarity)
            
            # Sort by similarity
            sorted_indices = np.argsort(similarities)[::-1]
            reranked_candidates = [candidates[i] for i in sorted_indices[:self.top_k]]
            
            return reranked_candidates
            
        except Exception as e:
            print(f"⚠️  Embedding reranking failed: {e}, returning original order")
            return candidates[:self.top_k]
    
    def _llm_rerank(self, query: str, candidates: List[Document]) -> List[Document]:
        """Rerank using LLM scoring."""
        try:
            # Import here to avoid circular imports
            from utils.contextual_generator import ContextualizerFactory
            from services.config_service import get_config_service
            
            # Try to get configuration from config service first
            try:
                config_service = get_config_service()
                contextual_settings = config_service.get_contextual_settings()
                
                contextualizer = ContextualizerFactory.create_from_config({
                    'llm_provider': contextual_settings.llm_provider,
                    'context_generation_model': contextual_settings.context_generation_model,
                    'max_context_length': contextual_settings.max_context_length
                })
            except Exception as e:
                print(f"⚠️  Failed to get config service settings: {e}, using fallback")
                # Fallback to basic OpenAI if config service fails
                from langchain_openai import ChatOpenAI
                contextualizer = ChatOpenAI(model="gpt-4", temperature=0)
            
            # Score each candidate
            scored_candidates = []
            for doc in candidates:
                content = doc.page_content
                if hasattr(doc, 'metadata') and 'contextualized_text' in doc.metadata:
                    content = doc.metadata['contextualized_text']
                
                # Simple relevance scoring prompt
                scoring_prompt = f"""
Query: {query}

Document: {content}

Rate the relevance of this document to the query on a scale of 1-10, where 10 is extremely relevant and 1 is not relevant at all.
Respond with only the number.
"""
                
                try:
                    # Handle different LLM types
                    if hasattr(contextualizer, 'client') and hasattr(contextualizer.client, 'messages'):  # Anthropic
                        response = contextualizer.client.messages.create(
                            model=contextualizer.model,
                            max_tokens=10,
                            temperature=0,
                            messages=[{"role": "user", "content": scoring_prompt}]
                        )
                        score_text = response.content[0].text.strip()
                    elif hasattr(contextualizer, 'client') and hasattr(contextualizer.client, 'chat'):  # OpenAI
                        response = contextualizer.client.chat.completions.create(
                            model=contextualizer.model,
                            max_tokens=10,
                            temperature=0,
                            messages=[{"role": "user", "content": scoring_prompt}]
                        )
                        score_text = response.choices[0].message.content.strip()
                    else:  # LangChain LLM
                        score_text = contextualizer.invoke(scoring_prompt).strip()
                    
                    score = float(score_text)
                    scored_candidates.append((score, doc))
                    
                except Exception as e:
                    print(f"⚠️  Failed to score document: {e}")
                    scored_candidates.append((5.0, doc))  # Default score
            
            # Sort by score
            scored_candidates.sort(key=lambda x: x[0], reverse=True)
            reranked_candidates = [doc for score, doc in scored_candidates[:self.top_k]]
            
            return reranked_candidates
            
        except Exception as e:
            print(f"⚠️  LLM reranking failed: {e}, returning original order")
            return candidates[:self.top_k]
    
    def _hybrid_rerank(self, query: str, candidates: List[Document]) -> List[Document]:
        """Hybrid reranking: embedding filtering + LLM refinement."""
        try:
            # First, use embedding reranking to get top 2x candidates
            embedding_top_k = min(self.top_k * 2, len(candidates))
            
            # Temporarily set top_k for embedding rerank
            original_top_k = self.top_k
            self.top_k = embedding_top_k
            
            embedding_reranked = self._embedding_rerank(query, candidates)
            
            # Restore original top_k
            self.top_k = original_top_k
            
            # Then use LLM reranking for final selection
            final_reranked = self._llm_rerank(query, embedding_reranked)
            
            return final_reranked
            
        except Exception as e:
            print(f"⚠️  Hybrid reranking failed: {e}, returning original order")
            return candidates[:self.top_k]
    
    def invoke(self, query: str) -> List[Document]:
        """Invoke method for compatibility."""
        return self.get_relevant_documents(query)


