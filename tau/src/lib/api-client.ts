/**
 * TAU API Client
 * Handles communication with FastAPI backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8001'

export interface UploadResponse {
  operation_id: string
  status: string
  files_count: number
  message: string
}

export interface OperationStatus {
  operation_id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  progress_percentage: number
  document_progress_percentage?: number
  current_step: string
  error_message?: string
  detailed_status?: string
  contextual_progress?: {
    current: number
    total: number
    percentage: number
  }
}

export interface DatabaseTestResponse {
  status: 'success' | 'failed'
  message: string
  database: string
  error_details?: string
  details?: {
    version?: string
    host?: string
    tables_count?: number
  }
}

export interface DatabaseConfig {
  name: string
  database_type: 'postgresql' | 'mysql' | 'sqlite' | 'mongodb'
  connection_string: string
  database_name: string
  collection_names?: string[]
}

/**
 * Upload files to FastAPI backend
 */
export async function uploadFiles(files: File[]): Promise<UploadResponse> {
  const formData = new FormData()
  
  // Add files
  files.forEach(file => formData.append('files', file))

  const response = await fetch(`${API_BASE_URL}/indexing/upload`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get operation status
 */
export async function getOperationStatus(operationId: string): Promise<OperationStatus> {
  const response = await fetch(`${API_BASE_URL}/indexing/status/${operationId}`)
  
  if (!response.ok) {
    let errorMessage = `HTTP ${response.status}: ${response.statusText}`
    try {
      const errorData = await response.json()
      errorMessage = errorData.detail || errorMessage
    } catch {
      // If JSON parsing fails, use the default error message
    }
    throw new Error(errorMessage)
  }

  return response.json()
}

/**
 * Poll operation status until completion
 */
export function pollOperationStatus(
  operationId: string,
  onUpdate: (status: OperationStatus) => void,
  onComplete: (status: OperationStatus) => void,
  onError: (error: Error) => void,
  interval = 1000
): () => void {
  let isPolling = true
  
  const poll = async () => {
    if (!isPolling) return
    
    try {
      const status = await getOperationStatus(operationId)
      onUpdate(status)
      
      if (status.status === 'completed' || status.status === 'failed') {
        isPolling = false
        onComplete(status)
        return
      }
      
      if (isPolling) {
        setTimeout(poll, interval)
      }
    } catch (error) {
      isPolling = false
      onError(error as Error)
    }
  }
  
  poll()
  
  // Return cleanup function
  return () => {
    isPolling = false
  }
}

/**
 * Test database connection
 */
export async function testDatabaseConnection(config: DatabaseConfig): Promise<DatabaseTestResponse> {
  const response = await fetch(`${API_BASE_URL}/database/test`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Get available database configurations
 */
export async function getDatabaseConfigs(): Promise<{ configs: Record<string, any> }> {
  const response = await fetch(`${API_BASE_URL}/database/configs`)
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`)
  }

  return response.json()
}

/**
 * Check API health
 */
export async function checkHealth(): Promise<{ status: string; service: string; version: string }> {
  const response = await fetch(`${API_BASE_URL}/health`)
  
  if (!response.ok) {
    throw new Error(`API Health Check Failed: HTTP ${response.status}`)
  }

  return response.json()
}

/**
 * Check backend connectivity with timeout
 */
export async function checkBackendConnectivity(timeoutMs = 5000): Promise<{
  connected: boolean;
  message: string;
  baseUrl: string;
}> {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), timeoutMs);
    
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      signal: controller.signal,
    });
    
    clearTimeout(timeoutId);
    
    if (response.ok) {
      const data = await response.json();
      return {
        connected: true,
        message: `Connected to ${data.service} v${data.version}`,
        baseUrl: API_BASE_URL
      };
    } else {
      return {
        connected: false,
        message: `Backend responded with ${response.status}: ${response.statusText}`,
        baseUrl: API_BASE_URL
      };
    }
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      return {
        connected: false,
        message: `Backend connection timeout (${timeoutMs}ms). Please check if the backend is running.`,
        baseUrl: API_BASE_URL
      };
    } else {
      return {
        connected: false,
        message: `Unable to connect to backend at ${API_BASE_URL}. Please ensure it's running.`,
        baseUrl: API_BASE_URL
      };
    }
  }
}

// Document Management API
export interface Document {
  _id: string;
  filename: string;
  file_path: string;
  file_hash: string;
  file_size: number;
  file_type: string;
  upload_timestamp: string;
  operation_id: string;
  status: 'uploaded' | 'processing' | 'indexed' | 'failed' | 'deleted';
  chunk_count: number;
  vector_count: number;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
}

export interface DocumentListResponse {
  success: boolean;
  data: {
    documents: Document[];
    pagination: {
      total: number;
      limit: number;
      offset: number;
      has_more: boolean;
    };
  };
}

export interface DocumentStats {
  total_documents: number;
  indexed_documents: number;
  uploaded_documents: number;
  processing_documents: number;
  failed_documents: number;
  deleted_documents: number;
  total_chunks: number;
}

export interface DocumentRemovalResponse {
  success: boolean;
  message: string;
  data: {
    doc_id: string;
    removal_type: string;
    filename: string;
    timestamp: string;
  };
}

// Document Management API functions
export async function listDocuments(params?: {
  status?: string;
  file_type?: string;
  limit?: number;
  offset?: number;
}): Promise<DocumentListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.append('status', params.status);
  if (params?.file_type) searchParams.append('file_type', params.file_type);
  if (params?.limit) searchParams.append('limit', params.limit.toString());
  if (params?.offset) searchParams.append('offset', params.offset.toString());

  const response = await fetch(`${API_BASE_URL}/api/documents?${searchParams}`);
  if (!response.ok) {
    throw new Error(`Failed to list documents: ${response.statusText}`);
  }
  return response.json();
}

export async function getDocument(docId: string): Promise<{ success: boolean; data: { document: Document; chunks: any[]; chunk_count: number } }> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${docId}`);
  if (!response.ok) {
    throw new Error(`Failed to get document: ${response.statusText}`);
  }
  return response.json();
}

export async function getDocumentStats(): Promise<{ success: boolean; data: DocumentStats }> {
  const response = await fetch(`${API_BASE_URL}/api/documents/stats/overview`);
  if (!response.ok) {
    throw new Error(`Failed to get document stats: ${response.statusText}`);
  }
  return response.json();
}

export interface VectorDatabaseStatus {
  chromadb: {
    available: boolean;
    error?: string;
    path?: string;
    document_count: number;
  };
  bm25: {
    available: boolean;
    error?: string;
    path?: string;
    document_count: number;
  };
  both_available: boolean;
  config: Record<string, any>;
}

export async function getVectorDatabaseStatus(): Promise<{ success: boolean; data: VectorDatabaseStatus }> {
  const response = await fetch(`${API_BASE_URL}/api/documents/vector-status`);
  if (!response.ok) {
    throw new Error(`Failed to get vector database status: ${response.statusText}`);
  }
  return response.json();
}

export async function removeDocument(docId: string, hardDelete: boolean = true): Promise<DocumentRemovalResponse> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${docId}?hard_delete=${hardDelete}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new Error(`Failed to remove document: ${response.statusText}`);
  }
  return response.json();
}

export async function removeMultipleDocuments(docIds: string[], hardDelete: boolean = true): Promise<{
  success: boolean;
  message: string;
  data: {
    total_requested: number;
    success_count: number;
    failed_count: number;
    results: any[];
  };
}> {
  const response = await fetch(`${API_BASE_URL}/api/documents/batch/remove?hard_delete=${hardDelete}`, {
    method: 'DELETE',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(docIds),
  });
  if (!response.ok) {
    throw new Error(`Failed to remove documents: ${response.statusText}`);
  }
  return response.json();
}

export async function searchDocuments(query: string, params?: {
  status?: string;
  file_type?: string;
}): Promise<{ success: boolean; data: { documents: Document[]; query: string; total_matches: number } }> {
  const searchParams = new URLSearchParams({ query });
  if (params?.status) searchParams.append('status', params.status);
  if (params?.file_type) searchParams.append('file_type', params.file_type);

  const response = await fetch(`${API_BASE_URL}/api/documents/search?${searchParams}`);
  if (!response.ok) {
    throw new Error(`Failed to search documents: ${response.statusText}`);
  }
  return response.json();
}

export async function cleanupDeletedDocuments(olderThanDays: number = 30): Promise<{
  success: boolean;
  message: string;
  data: {
    cleaned_count: number;
    failed_count: number;
    older_than_days: number;
  };
}> {
  const response = await fetch(`${API_BASE_URL}/api/documents/cleanup/deleted?older_than_days=${olderThanDays}`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(`Failed to cleanup documents: ${response.statusText}`);
  }
  return response.json();
}