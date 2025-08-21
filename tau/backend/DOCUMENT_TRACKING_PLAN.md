# Document Tracking and Removal Implementation Plan (Adjusted)

## Overview

This document outlines the adjusted plan for implementing document tracking, management, and removal capabilities in the TAU RAG system. The plan is based on the current project state and builds upon existing infrastructure.

## Current State Analysis

### ✅ Already Implemented
- **MongoDB Integration**: Config service with MongoDB connection
- **Indexing Service**: Basic document indexing with progress tracking
- **Contextual RAG System**: Enhanced document processing with contextual embeddings
- **Document Stores**: 
  - `DocumentStore` - Basic BM25 document persistence
  - `ContextualDocumentStore` - Enhanced contextual document handling
  - `EnsembleDocumentManager` - Multi-retriever document management
- **Vector Storage**: ChromaDB integration with contextual embeddings
- **File Processing**: Text and CSV document loading with chunking
- **Operation Tracking**: Basic async operation tracking for uploads
- **API Infrastructure**: FastAPI with indexing and database routes

### ❌ Missing Components
- Document registry with MongoDB persistence
- File-level tracking during indexing
- Document removal capabilities
- Audit trail for operations
- UI for document management
- Document metadata tracking

## Phase 1: Enhanced Document Registry (Week 1-2)

### 1.1 Document Registry Service
**File:** `src/services/document_registry_service.py`

**Builds on existing:** MongoDB config service, document stores

**Components:**
```python
class DocumentRegistryService:
    def __init__(self, config_service: ConfigService):
        self.config = config_service
        self.db = config_service.connect()
        
    def register_document(self, file_info: Dict, operation_id: str) -> str
    def update_document_status(self, doc_id: str, status: str)
    def get_document_by_hash(self, file_hash: str) -> Optional[Dict]
    def list_documents(self, filters: Dict) -> List[Dict]
    def get_document_chunks(self, doc_id: str) -> List[Dict]
    def soft_delete_document(self, doc_id: str) -> bool
```

### 1.2 Enhanced Indexing Service Integration
**File:** `src/services/indexing_service.py` (modifications)

**Builds on existing:** Current indexing service with progress tracking

**Changes:**
- Integrate document registry during indexing
- Track individual file processing with existing progress callbacks
- Store chunk-to-document mappings
- Update document status during processing

**New Methods:**
```python
def _track_document_processing(self, operation_id: str, file_path: Path, registry_service)
def _store_chunk_mappings(self, doc_id: str, chunks: List[Dict])
def _update_document_status(self, doc_id: str, status: str)
```

### 1.3 Database Schema (MongoDB Collections)
**Builds on existing:** MongoDB connection from config service

**New Collections:**

1. **document_registry**
   ```javascript
   {
     _id: ObjectId,
     filename: String,
     file_path: String,
     file_hash: String,
     file_size: Number,
     file_type: String,
     upload_timestamp: Date,
     operation_id: String,
     status: String, // "uploaded", "processing", "indexed", "failed", "deleted"
     chunk_count: Number,
     vector_count: Number,
     metadata: Object,
     created_at: Date,
     updated_at: Date
   }
   ```

2. **document_chunks**
   ```javascript
   {
     _id: ObjectId,
     document_id: ObjectId,
     chunk_id: String,
     chunk_index: Number,
     vector_id: String,
     content_preview: String,
     chunk_size: Number,
     created_at: Date
   }
   ```

3. **document_operations**
   ```javascript
   {
     _id: ObjectId,
     operation_id: String,
     operation_type: String, // "upload", "delete", "update"
     status: String,
     files_count: Number,
     processed_count: Number,
     start_time: Date,
     end_time: Date,
     error_message: String
   }
   ```

## Phase 2: Document Management API (Week 3-4)

### 2.1 Document Management Routes
**File:** `api/routes/document_management.py`

**Builds on existing:** FastAPI router pattern from indexing routes

**Endpoints:**
```python
# Document listing and search
GET /api/documents
GET /api/documents/{doc_id}
GET /api/documents/search

# Document operations
DELETE /api/documents/{doc_id}
DELETE /api/documents/batch
POST /api/documents/cleanup

# Document statistics
GET /api/documents/stats
GET /api/documents/storage-usage
```

### 2.2 Enhanced Indexing Routes
**File:** `api/routes/indexing.py` (modifications)

**Builds on existing:** Current upload and status endpoints

**Enhancements:**
- Integrate document registry with existing upload endpoint
- Add document tracking to operation status
- Add document validation endpoints

**New Endpoints:**
```python
# Enhanced indexing with document tracking
GET /api/indexing/documents/{operation_id}
POST /api/indexing/validate-documents
GET /api/indexing/document-status/{doc_id}
```

### 2.3 Integration with Existing API
**File:** `api/main.py` (modifications)

**Add new router:**
```python
from .routes import document_management_router
app.include_router(document_management_router)
```

## Phase 3: Document Removal Capabilities (Week 5-6)

### 3.1 Document Removal Service
**File:** `src/services/document_removal_service.py`

**Builds on existing:** Document registry service, ChromaDB integration

**Components:**
```python
class DocumentRemovalService:
    def __init__(self, registry_service: DocumentRegistryService, config_service: ConfigService):
        self.registry = registry_service
        self.config = config_service
        
    def soft_delete_document(self, doc_id: str, reason: str) -> bool
    def hard_delete_document(self, doc_id: str) -> bool
    def restore_document(self, doc_id: str) -> bool
    def cleanup_deleted_documents(self, older_than_days: int) -> int
```

### 3.2 Vector Database Integration
**File:** `src/services/vector_cleanup_service.py`

**Builds on existing:** ChromaDB integration from contextual vector retriever

**Components:**
```python
class VectorCleanupService:
    def __init__(self, persist_directory: str):
        self.persist_directory = persist_directory
        
    def remove_document_vectors(self, doc_id: str, chunk_ids: List[str]) -> bool
    def remove_chunk_vectors(self, chunk_ids: List[str]) -> bool
    def rebuild_index(self) -> bool
    def compact_storage(self) -> bool
```

### 3.3 Batch Operations
**File:** `src/services/batch_operations_service.py`

**Builds on existing:** Operation tracking from indexing service

**Components:**
```python
class BatchOperationsService:
    def preview_deletion(self, criteria: Dict) -> Dict
    def batch_delete(self, criteria: Dict) -> str
    def get_batch_status(self, batch_id: str) -> Dict
    def cancel_batch_operation(self, batch_id: str) -> bool
```

## Phase 4: Advanced Features (Week 7-8)

### 4.1 Storage Optimization
**File:** `src/services/storage_optimization_service.py`

**Builds on existing:** Document stores, ChromaDB integration

**Components:**
- Orphaned vector detection
- Storage usage analysis
- Automatic cleanup scheduling
- Performance monitoring

### 4.2 Audit Trail
**File:** `src/services/audit_service.py`

**Builds on existing:** MongoDB connection, operation tracking

**Components:**
- Comprehensive operation logging
- User action tracking
- Compliance reporting
- Security monitoring

## Phase 5: UI Integration (Week 9-10)

### 5.1 Document Management Dashboard
**File:** `tau/src/app/documents/page.tsx`

**Builds on existing:** Next.js app structure, API client

**Features:**
- Document browser with search and filter
- Bulk selection and operations
- Document details and metadata
- Status indicators and progress

### 5.2 Document Operations UI
**File:** `tau/src/components/documents/`

**Builds on existing:** React components, API client patterns

**Components:**
- `DocumentList.tsx` - Main document listing
- `DocumentDetails.tsx` - Document information
- `DocumentOperations.tsx` - Delete, restore, etc.
- `BatchOperations.tsx` - Bulk operations interface

## Implementation Priority (Adjusted)

### High Priority (Week 1-2)
1. **Document Registry Service** - Core tracking functionality
2. **Enhanced Indexing Integration** - Connect existing indexing with registry
3. **Basic Document Management API** - Essential CRUD operations

### Medium Priority (Week 3-4)
1. **Document Removal Service** - Soft/hard delete capabilities
2. **Vector Cleanup Integration** - ChromaDB integration
3. **Batch Operations** - Bulk document management

### Low Priority (Week 5-6)
1. **Storage Optimization** - Performance improvements
2. **Audit Trail** - Comprehensive logging
3. **UI Components** - User interface

## Technical Integration Points

### Existing Services to Extend
1. **ConfigService** - Already has MongoDB connection
2. **IndexingService** - Already has progress tracking and file processing
3. **DocumentStore** - Already handles document persistence
4. **ContextualDocumentStore** - Already handles enhanced document storage

### New Services to Create
1. **DocumentRegistryService** - MongoDB-based document tracking
2. **DocumentRemovalService** - Document deletion and cleanup
3. **VectorCleanupService** - ChromaDB vector management
4. **BatchOperationsService** - Bulk operation handling

### API Integration
1. **Existing Routes** - Extend indexing routes with document tracking
2. **New Routes** - Add document management endpoints
3. **Frontend Integration** - Extend existing API client

## Database Schema Integration

### Leverage Existing MongoDB
- Use existing MongoDB connection from ConfigService
- Extend existing collections or create new ones
- Maintain consistency with current data models

### ChromaDB Integration
- Build on existing ChromaDB setup in contextual vector retriever
- Extend vector storage management
- Add cleanup and optimization capabilities

## Success Criteria (Adjusted)

1. **Functionality**
   - Complete document lifecycle management
   - Reliable tracking and removal
   - Efficient bulk operations
   - Integration with existing contextual RAG system

2. **Performance**
   - Sub-second document listing
   - Efficient storage usage
   - Scalable to thousands of documents
   - Minimal impact on existing indexing performance

3. **Usability**
   - Intuitive UI for document management
   - Clear status indicators
   - Comprehensive search and filtering
   - Integration with existing frontend patterns

4. **Reliability**
   - Data consistency across operations
   - Proper error handling
   - Comprehensive logging
   - Backward compatibility with existing features

## Migration Strategy

### Phase 1: Backward Compatible
- Add document registry without breaking existing functionality
- Maintain current indexing workflow
- Add tracking as optional enhancement

### Phase 2: Enhanced Features
- Enable document removal capabilities
- Add batch operations
- Implement storage optimization

### Phase 3: Full Integration
- Complete UI integration
- Full audit trail
- Advanced features

This adjusted plan leverages the existing infrastructure while adding the missing document tracking and management capabilities in a way that's compatible with the current system architecture. 