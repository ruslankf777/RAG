/**
 * Custom hook for managing indexing operations with real-time progress
 */

import { useState, useCallback, useRef, useEffect } from 'react'
import { uploadFiles, pollOperationStatus, type OperationStatus } from '@/lib/api-client'
import toast from 'react-hot-toast'

interface IndexingState {
  isIndexing: boolean
  operationId: string | null
  status: OperationStatus | null
  error: string | null
}

export function useIndexing() {
  const [state, setState] = useState<IndexingState>({
    isIndexing: false,
    operationId: null,
    status: null,
    error: null
  })

  const pollCleanupRef = useRef<(() => void) | null>(null)

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollCleanupRef.current) {
        pollCleanupRef.current()
      }
    }
  }, [])

  const startIndexing = useCallback(async (files: File[]) => {
    if (files.length === 0) {
      toast.error('No files to index')
      return
    }

    setState(prev => ({
      ...prev,
      isIndexing: true,
      error: null,
      operationId: null,
      status: null
    }))

    try {
      // Upload files
      const response = await uploadFiles(files)
      
      console.log('Upload response:', response)
      console.log('Operation ID:', response.operation_id)
      
      setState(prev => ({
        ...prev,
        operationId: response.operation_id
      }))

      toast.success(`Started indexing ${response.files_count} files`)

      // Start polling for status updates
      const cleanup = pollOperationStatus(
        response.operation_id,
        // On update
        (status) => {
          console.log('Status update:', status)
          setState(prev => ({
            ...prev,
            status
          }))
        },
        // On complete
        (status) => {
          console.log('Status complete:', status)
          setState(prev => ({
            ...prev,
            isIndexing: false,
            status
          }))

          if (status.status === 'completed') {
            toast.success('🎉 Indexing completed successfully!')
          } else if (status.status === 'failed') {
            toast.error(`Indexing failed: ${status.error_message || 'Unknown error'}`)
          }

          pollCleanupRef.current = null
        },
        // On error
        (error) => {
          console.error('Polling error:', error)
          setState(prev => ({
            ...prev,
            isIndexing: false,
            error: error.message
          }))

          toast.error(`Indexing error: ${error.message}`)
          pollCleanupRef.current = null
        }
      )

      pollCleanupRef.current = cleanup

    } catch (error) {
      console.error('Upload error:', error)
      setState(prev => ({
        ...prev,
        isIndexing: false,
        error: error instanceof Error ? error.message : 'Unknown error'
      }))

      toast.error(`Failed to start indexing: ${error instanceof Error ? error.message : 'Unknown error'}`)
    }
  }, [])

  const cancelIndexing = useCallback(() => {
    if (pollCleanupRef.current) {
      pollCleanupRef.current()
      pollCleanupRef.current = null
    }

    setState(prev => ({
      ...prev,
      isIndexing: false
    }))

    toast.success('Indexing cancelled')
  }, [])

  const resetState = useCallback(() => {
    if (pollCleanupRef.current) {
      pollCleanupRef.current()
      pollCleanupRef.current = null
    }

    setState({
      isIndexing: false,
      operationId: null,
      status: null,
      error: null
    })
  }, [])

  return {
    isIndexing: state.isIndexing,
    operationId: state.operationId,
    status: state.status,
    error: state.error,
    progress: state.status?.progress_percentage || 0,
    startIndexing,
    cancelIndexing,
    resetState
  }
}