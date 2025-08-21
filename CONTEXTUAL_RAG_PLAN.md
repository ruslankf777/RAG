# CONTEXTUAL RAG UPGRADE PLAN

## Overview
This plan outlines the steps to upgrade the current document indexing and retrieval system to support:
- **Contextual Embeddings** (using OpenAI LLM to generate context for each chunk)
- **Contextual BM25** (BM25 over context-enriched chunks)
- **Custom Reranking** (embedding-based + LLM-based reranking instead of Cohere)

**Based on `contexual_indexing.ipynb` implementation patterns. Legacy and multimodal support are excluded for now.**

---

## 1. Document Processing & Contextualization

### 1.1. Chunking
- Keep existing chunking logic for text, CSV, and other supported formats.

### 1.2. Context Generation (NEW)
- After chunking, for each chunk, generate a short context using OpenAI Claude (Haiku for efficiency) that situates the chunk within its document.
- Use prompt caching for cost optimization when processing multiple chunks from the same document.
- Store both the original chunk and its generated context in the chunk's metadata.
- Isolate the LLM call in a function/class (`OpenAIContextualizer`) for future extensibility.

**Context Generation Prompt Pattern:**
```
<document>
{doc_content}
</document>

Here is the chunk we want to situate within the whole document
<chunk>
{chunk_content}
</chunk>

Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk.
Answer only with the succinct context and nothing else.
```

### 1.3. Data Model
- Update chunk/document data model to include:
  - `original_content` (original chunk text)
  - `contextual_content` (LLM-generated context)
  - `contextualized_text` (concatenated: `{original_content}\n\n{contextual_content}`)
  - `doc_id`, `chunk_id`, `original_index` (for tracking)
  
**Implementation Pattern from Notebook:**
```python
{
    'text_to_embed': f"{chunk['content']}\n\n{contextualized_text}",
    'metadata': {
        'doc_id': doc['doc_id'],
        'chunk_id': chunk['chunk_id'],
        'original_index': chunk['original_index'],
        'original_content': chunk['content'],
        'contextualized_content': contextualized_text
    }
}
```

---

## 2. Indexing

### 2.1. Contextual Embedding
- For each chunk, embed the `contextualized_text` using OpenAI embeddings (following notebook pattern).
- Store these embeddings in a **new Chroma collection** (`chroma_db_contextual`).
- If using parent-child Chroma, mirror this structure (`chroma_db_contextual_parent`).
- Use batch processing for efficient embedding generation.

### 2.2. Contextual BM25
- Build a new BM25 index over both `original_content` and `contextualized_content` using multi-field search.
- Store BM25 documents in a new location (`bm25_contextual_documents.pkl`).
- Use Elasticsearch or similar for efficient BM25 implementation with multi-field support.
- Remove or ignore classic BM25 for new retrievals.

**Multi-field BM25 Search Pattern:**
```python
"multi_match": {
    "query": query,
    "fields": ["content", "contextualized_content"]
}
```

### 2.3. Configuration
- Shift all config (paths, collection names, etc.) to point to the new contextual Chroma and BM25 stores.
- Document the config changes clearly for future reference.

---

## 3. Retrieval Pipeline

### 3.1. Candidate Retrieval
- Retrieve candidates using both:
  - Contextual vector search (Chroma, over contextualized embeddings)
  - Contextual BM25 (over contextualized text)
- Merge results (e.g., reciprocal rank fusion or weighted sum).

### 3.2. Custom Reranking (NEW APPROACH)
Instead of Cohere, implement custom reranking with two methods:

**A. Embedding-based Reranking:**
- Calculate semantic similarity between query and candidate chunks using embeddings
- Use cosine similarity or other distance metrics
- Fast and cost-effective

**B. LLM-based Reranking:**
- Use Claude/OpenAI to score relevance of chunks to query
- More accurate but slower and more expensive
- Batch multiple chunks per API call for efficiency

**Implementation Pattern:**
```python
def custom_rerank(query: str, candidates: List[Dict], method="embedding"):
    if method == "embedding":
        return embedding_rerank(query, candidates)
    elif method == "llm":
        return llm_rerank(query, candidates)
    elif method == "hybrid":
        # First filter with embedding, then refine with LLM
        top_candidates = embedding_rerank(query, candidates, k=k*2)
        return llm_rerank(query, top_candidates, k=k)
```

### 3.3. Output
- For each query, return:
  - Top-k results (with and without rerank)
  - Scores for both
  - Optionally, metadata showing which retriever(s) contributed each result

---

## 4. Code Structure & Extensibility

### 4.1. LLM Context Generation
- Encapsulate LLM context generation in `AnthropicContextualizer` class (following notebook pattern).
- Support prompt caching for cost optimization.
- Allow easy swapping in the future ("pluggable LLM").
- Include token usage tracking and rate limiting.

**Implementation Structure:**
```python
class AnthropicContextualizer:
    def __init__(self, api_key, model="claude-3-haiku-20240307"):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.token_counts = {'input': 0, 'output': 0, 'cache_read': 0, 'cache_creation': 0}
    
    def situate_context(self, doc: str, chunk: str) -> tuple[str, Any]
    def batch_contextualize(self, doc: str, chunks: List[str]) -> List[str]
```

### 4.2. Modular Indexing & Retrieval
- Keep document format logic modular and unchanged unless context generation requires it.
- Design retrieval pipeline so that additional rerankers or retrievers can be added with minimal changes.

### 4.3. Future Multimodal Support (Placeholder)
- For now, exclude images, video, and non-text. In the future, extend the chunk/document model to support multimodal fields.

---

## 5. Migration & Deployment

- The new contextual Chroma and BM25 stores will be built in parallel to the existing ones.
- All new retrieval and indexing will use the contextual stores/config.
- Legacy (classic) retrieval is deprecated and not supported in the new pipeline.
- Document migration steps for switching config to the new stores.

---

## 6. Implementation Steps

### Phase 1: Core Contextual System
1. **Create `AnthropicContextualizer`** class in `tau/backend/src/utils/contextualizer.py`
2. **Update `ProductionDocumentProcessor`** to include context generation step
3. **Enhance `DocumentStore`** classes for contextual BM25 support
4. **Test context generation** on sample documents

### Phase 2: Contextual Indexing  
5. **Update indexing pipeline** in `indexing_utils.py` for contextual embeddings
6. **Implement contextual BM25** with multi-field search support
7. **Create new storage paths** (`chroma_db_contextual`, `bm25_contextual_documents.pkl`)
8. **Test full indexing pipeline** with contextual data

### Phase 3: Enhanced Retrieval
9. **Update `AgenticVectorStoreManager`** for contextual collections
10. **Implement custom reranking** (embedding + LLM-based)
11. **Add reciprocal rank fusion** for hybrid search
12. **Test retrieval quality** improvements

### Phase 4: UI Integration & Re-seeding Service
13. **Create indexing service API** for UI integration
14. **Implement re-seeding functionality** for existing databases
15. **Add progress tracking** and status reporting
16. **Create database migration utilities**

### Phase 5: Integration & Production
17. **Update `run_indexing.py`** with contextual mode
18. **Add configuration management** for contextual settings
19. **Implement parallel processing** and error handling
20. **Performance testing and optimization**

---

## 7. Notes
- All API keys (Anthropic, OpenAI) should be stored in `.env` and loaded securely.
- Use prompt caching for cost optimization (90% discount on cached tokens).
- The plan is designed for one-way migration: all new data uses contextual RAG.
- For future extensibility, keep LLM and reranker logic isolated and modular.
- Custom reranking provides more control and potentially better performance than Cohere.

## 8. Expected Performance Improvements
Based on the notebook implementation:
- **Pass@5**: 80.92% → 86.37% (+5.45%)
- **Pass@10**: 87.15% → 92.81% (+5.66%) → 94.79% with reranking (+2.98%)
- **Pass@20**: 90.06% → 93.78% (+3.72%) → 96.30% with reranking (+2.52%)

**Total improvement: ~6-7% improvement in retrieval accuracy with contextual embeddings + BM25 + custom reranking** 