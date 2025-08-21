'use client'

import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { Zap, X, AlertCircle, CheckCircle, FileText, Hash, BookOpen, Database } from 'lucide-react'
import DashboardLayout from '@/components/layout/DashboardLayout'
import { FileUpload } from '@/components/upload/FileUpload'
import { DocumentList } from '@/components/documents/DocumentList'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import { useIndexing } from '@/hooks/useIndexing'
import { checkBackendConnectivity, checkHealth, getVectorDatabaseStatus, VectorDatabaseStatus } from '@/lib/api-client'
import toast from 'react-hot-toast'

interface SystemCapabilities {
  backendConnected: boolean
  backendVersion?: string
  vectorDatabases?: VectorDatabaseStatus
}

export default function IndexingPage() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [fileStatuses, setFileStatuses] = useState<{ [key: string]: 'pending' | 'completed' | 'failed' }>({})
  const [systemCapabilities, setSystemCapabilities] = useState<SystemCapabilities>({
    backendConnected: false
  })
  const [isLoadingCapabilities, setIsLoadingCapabilities] = useState(true)
  const [resetTrigger, setResetTrigger] = useState(0)
  const [fileUploadRef, setFileUploadRef] = useState<{ openFileDialog: () => void } | null>(null)
  const connectionToastShown = useRef(false)
  const vectorStatusToastShown = useRef(false)
  const lastFileCount = useRef(-1) // Track last file count to prevent duplicate messages
  const allFilesRemovedShown = useRef(false) // Track if we've shown the "all files removed" message
  
  const { isIndexing, status, progress, startIndexing, cancelIndexing, resetState } = useIndexing()
  
  // Check backend connectivity and capabilities on mount
  useEffect(() => {
    const checkCapabilities = async () => {
      try {
        setIsLoadingCapabilities(true)
        
        // Check backend connectivity
        const connectivity = await checkBackendConnectivity()
        
        if (connectivity.connected) {
          // Get detailed health info
          const health = await checkHealth()
          
          // Check vector database status
          const vectorStatus = await getVectorDatabaseStatus()
          
          setSystemCapabilities(prev => ({
            ...prev,
            backendConnected: true,
            backendVersion: health.version,
            vectorDatabases: vectorStatus.data
          }))
          
          // Only show toast once
          if (!connectionToastShown.current) {
            toast.success('Connected to TAU backend')
            connectionToastShown.current = true
          }
          
          // Show vector database status
          if (!vectorStatusToastShown.current) {
            if (vectorStatus.data.both_available) {
              toast.success(`Vector databases ready: ${vectorStatus.data.chromadb.document_count} docs in ChromaDB, ${vectorStatus.data.bm25.document_count} docs in BM25`)
            } else if (vectorStatus.data.chromadb.available || vectorStatus.data.bm25.available) {
              toast.error('Partial vector database availability')
            } else {
              toast('No vector databases found. Upload documents to create indexes.')
            }
            vectorStatusToastShown.current = true
          }
        } else {
          setSystemCapabilities(prev => ({
            ...prev,
            backendConnected: false
          }))
          
          if (!connectionToastShown.current) {
            toast.error('Backend connection failed. Some features may be limited.')
            connectionToastShown.current = true
          }
        }
      } catch (error) {
        console.error('Failed to check capabilities:', error)
        setSystemCapabilities(prev => ({
          ...prev,
          backendConnected: false
        }))
        
        if (!connectionToastShown.current) {
          toast.error('Unable to verify system capabilities')
          connectionToastShown.current = true
        }
      } finally {
        setIsLoadingCapabilities(false)
      }
    }
    
    checkCapabilities()
  }, [])
  
  const handleFilesSelected = (files: File[]) => {
    console.log('Files selected in indexing page:', files.length, 'files')
    setSelectedFiles(files)
    lastFileCount.current = files.length // Track initial file count
    allFilesRemovedShown.current = false // Reset the flag when new files are added
    
    // Reset the indexing status when new files are added
    // This allows users to start a new indexing operation
    if (status?.status === 'completed' || status?.status === 'failed') {
      console.log('Resetting indexing status due to new files being added')
      resetState()
    }
    
    toast.success(`${files.length} file(s) ready for indexing`)
  }

  const handleFilesChanged = (files: File[]) => {
    console.log('Files changed in indexing page:', files.length, 'files')
    console.log('Previous file count:', lastFileCount.current)
    console.log('Already shown "all removed" toast:', allFilesRemovedShown.current)
    console.log('Current selectedFiles.length before update:', selectedFiles.length)
    
    const previousCount = selectedFiles.length // Use actual current state instead of ref
    setSelectedFiles(files)
    
    console.log('setSelectedFiles called with:', files.length, 'files')
    
    // Show toast when going from having files to having no files (only once)
    if (files.length === 0 && previousCount > 0 && !allFilesRemovedShown.current) {
      console.log('Showing "All files removed" toast')
      toast('All files removed')
      allFilesRemovedShown.current = true // Mark as shown
    }
    
    // Reset flag if files are added again
    if (files.length > 0) {
      allFilesRemovedShown.current = false
      
      // Reset the indexing status when new files are added after completion/failure
      // This allows users to start a new indexing operation
      if (status?.status === 'completed' || status?.status === 'failed') {
        console.log('Resetting indexing status due to new files being added')
        resetState()
      }
    }
    
    lastFileCount.current = files.length
  }

  const handleFileStatusChanged = (statuses: { [key: string]: 'pending' | 'completed' | 'failed' }) => {
    console.log('File statuses changed:', statuses)
    setFileStatuses(statuses)
  }

  // Helper functions to determine file processing status
  const getFilesToProcess = () => {
    return selectedFiles.filter(file => {
      const fileKey = `${file.name}_${file.size}`
      const status = fileStatuses[fileKey]
      return status !== 'completed'
    })
  }

  const getCompletedFilesCount = () => {
    return selectedFiles.filter(file => {
      const fileKey = `${file.name}_${file.size}`
      return fileStatuses[fileKey] === 'completed'
    }).length
  }

  const getPendingFilesCount = () => {
    return selectedFiles.filter(file => {
      const fileKey = `${file.name}_${file.size}`
      const status = fileStatuses[fileKey]
      return status !== 'completed'
    }).length
  }

  const areAllFilesCompleted = () => {
    return selectedFiles.length > 0 && getCompletedFilesCount() === selectedFiles.length
  }

  const handleStartIndexing = async () => {
    if (!systemCapabilities.backendConnected) {
      toast.error('Backend not connected. Please check your connection.')
      return
    }
    
    const filesToProcess = getFilesToProcess()
    if (filesToProcess.length === 0) {
      toast.error('No files to process. All files are already completed.')
      return
    }
    
    console.log(`Starting indexing for ${filesToProcess.length} files (${getCompletedFilesCount()} already completed)`)
    await startIndexing(filesToProcess)
  }

  const handleReset = () => {
    resetState()
    setSelectedFiles([])
    setFileStatuses({})
    setResetTrigger(prev => prev + 1)
    lastFileCount.current = -1 // Reset file count tracking
    allFilesRemovedShown.current = false // Reset the toast flag
  }

  const handleUploadMoreFiles = () => {
    // Reset the state to clear the status display
    resetState()
    // Open the file dialog
    if (fileUploadRef) {
      fileUploadRef.openFileDialog()
    }
  }

  const getFileTypeIcon = (ext: string) => {
    switch (ext) {
      case '.txt':
        return <FileText className="w-4 h-4 text-blue-500" />
      case '.md':
      case '.markdown':
        return <Hash className="w-4 h-4 text-purple-500" />
      case '.rst':
        return <BookOpen className="w-4 h-4 text-orange-500" />
      case '.csv':
        return <Database className="w-4 h-4 text-green-500" />
      default:
        return null
    }
  }

  return (
    <DashboardLayout>
      <div className="p-6 space-y-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="max-w-4xl mx-auto"
        >
          <div className="text-center space-y-4">
            <h1 className="text-4xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
              Document Indexing
            </h1>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Upload your documents and let our advanced RAG system create contextual embeddings 
              for intelligent search and retrieval.
            </p>
            
            {/* Backend Connection Status - Centered */}
            <div className="flex justify-center space-x-2">
              <Badge 
                variant={systemCapabilities.backendConnected ? "default" : "destructive"} 
                className="gap-1 px-4 py-2"
              >
                {systemCapabilities.backendConnected ? (
                  <CheckCircle className="w-4 h-4" />
                ) : (
                  <AlertCircle className="w-4 h-4" />
                )}
                {systemCapabilities.backendConnected ? 'Backend Connected' : 'Backend Offline'}
                {systemCapabilities.backendVersion && (
                  <span className="ml-1 text-xs">v{systemCapabilities.backendVersion}</span>
                )}
              </Badge>
              
              {/* Vector Database Status */}
              {systemCapabilities.vectorDatabases && (
                <Badge 
                  variant={systemCapabilities.vectorDatabases.both_available ? "default" : "secondary"} 
                  className="gap-1 px-4 py-2"
                >
                  <Database className="w-4 h-4" />
                  {systemCapabilities.vectorDatabases.both_available ? 'Vector DB Ready' : 'Vector DB Setup'}
                  {systemCapabilities.vectorDatabases.both_available && (
                    <span className="ml-1 text-xs">
                      {systemCapabilities.vectorDatabases.chromadb.document_count + systemCapabilities.vectorDatabases.bm25.document_count} docs
                    </span>
                  )}
                </Badge>
              )}
            </div>
          </div>
        </motion.div>

        {/* Backend Status Warning */}
        {!systemCapabilities.backendConnected && !isLoadingCapabilities && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
            className="max-w-4xl mx-auto"
          >
            <Card className="border-red-200 bg-red-50/50">
              <CardHeader className="pb-3">
                <CardTitle className="text-lg text-red-700 flex items-center gap-2">
                  <AlertCircle className="w-5 h-5" />
                  Backend Connection Required
                </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-red-600 mb-3">
                  The TAU backend is not connected. Please ensure the backend server is running on port 8001.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => window.location.reload()}
                  className="text-red-600 border-red-200 hover:bg-red-50"
                >
                  Retry Connection
                </Button>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {/* File Upload Component */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
        >
          <FileUpload 
            onFilesSelected={handleFilesSelected}
            onFilesChanged={handleFilesChanged}
            onFileStatusChanged={handleFileStatusChanged}
            globalProgress={progress}
            isProcessing={isIndexing}
            acceptedTypes={['.txt', '.md', '.markdown', '.rst', '.csv']}
            resetTrigger={resetTrigger}
            onRef={setFileUploadRef}
          />
        </motion.div>

        {/* Real-time Status Display */}
        {(isIndexing || status) && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
            className="max-w-4xl mx-auto"
          >
            <Card className="border-blue-200 bg-blue-50/50">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg text-blue-700">
                    {isIndexing ? 'Processing Documents' : 'Operation Complete'}
                  </CardTitle>
                  {!isIndexing && (
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={handleReset}
                      className="h-6 w-6 text-blue-600 hover:text-blue-700"
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-blue-600">
                      {status?.current_step || 'Starting indexing process...'}
                    </span>
                    <span className="font-medium text-blue-700">
                      {Math.round(progress)}%
                    </span>
                  </div>
                  <Progress value={progress} className="h-2" />
                </div>
                
                {/* Detailed contextual progress */}
                {status?.contextual_progress && status.contextual_progress.total > 0 && (
                  <div className="space-y-2 pt-2 border-t border-blue-200">
                    <div className="flex justify-between text-sm">
                      <span className="text-blue-600">
                        {status.detailed_status || 'Generating contextual embeddings...'}
                      </span>
                      <span className="font-medium text-blue-700">
                        {status.contextual_progress.current}/{status.contextual_progress.total}
                      </span>
                    </div>
                    <Progress value={status.contextual_progress.percentage} className="h-1.5" />
                    <p className="text-xs text-blue-500">
                      Contextual enhancement: {Math.round(status.contextual_progress.percentage)}%
                    </p>
                  </div>
                )}

                {status?.status === 'completed' && (
                  <div className="space-y-3">
                    <div className="flex items-center gap-2">
                      <Badge variant="success">Completed</Badge>
                      <span className="text-sm text-green-600">
                        Documents successfully indexed and ready for search!
                      </span>
                    </div>
                  </div>
                )}

                {status?.status === 'failed' && (
                  <div className="flex items-center gap-2">
                    <Badge variant="destructive">Failed</Badge>
                    <span className="text-sm text-red-600">
                      {status.error_message || 'Indexing failed'}
                    </span>
                  </div>
                )}

                {isIndexing && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={cancelIndexing}
                    className="text-red-600 border-red-200 hover:bg-red-50"
                  >
                    Cancel Operation
                  </Button>
                )}
              </CardContent>
            </Card>
          </motion.div>
        )}

        {/* Start Indexing Button */}
        {systemCapabilities.backendConnected && !status?.status && !areAllFilesCompleted() && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
            className="max-w-4xl mx-auto text-center"
          >
            <Button
              onClick={handleStartIndexing}
              disabled={isIndexing || !systemCapabilities.backendConnected || status?.status === 'completed' || getPendingFilesCount() === 0}
              size="lg"
              className="bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-700 hover:to-blue-700 text-white px-8 py-3"
              onMouseEnter={() => {
                console.log('Button debug - selectedFiles.length:', selectedFiles.length)
                console.log('Button debug - pendingFiles:', getPendingFilesCount())
                console.log('Button debug - completedFiles:', getCompletedFilesCount())
                console.log('Button debug - isIndexing:', isIndexing)
                console.log('Button debug - backendConnected:', systemCapabilities.backendConnected)
                console.log('Button debug - status:', status?.status)
                console.log('Button debug - disabled:', isIndexing || !systemCapabilities.backendConnected || status?.status === 'completed' || getPendingFilesCount() === 0)
              }}
            >
              {isIndexing ? (
                <>
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    className="w-4 h-4 border-2 border-white border-t-transparent rounded-full mr-2"
                  />
                  Processing...
                </>
              ) : (
                <>
                  <Zap className="w-4 h-4 mr-2" />
                  {getPendingFilesCount() === 0 ? 'No Files to Process' : `Start Indexing (${getPendingFilesCount()} files)`}
                </>
              )}
            </Button>
            <p className="text-sm text-muted-foreground mt-2">
              {getPendingFilesCount() === 0 
                ? areAllFilesCompleted() 
                  ? 'All files have been indexed successfully!' 
                  : 'No files selected. Upload files to begin indexing.'
                : `${getPendingFilesCount()} file(s) ready • ${getCompletedFilesCount()} completed • Estimated time: ~${Math.ceil(getPendingFilesCount() * 0.5)} min`
              }
            </p>
          </motion.div>
        )}

        {/* Document List - Show when no files are selected */}
        {systemCapabilities.backendConnected && selectedFiles.length === 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="max-w-4xl mx-auto"
          >
            <DocumentList 
              onDocumentRemoved={() => {
                // Refresh the page or update state as needed
                console.log('Document removed, list updated')
              }}
              onNoDocuments={() => {
                // Show toast only once when no documents are found
                if (!vectorStatusToastShown.current) {
                  toast('No documents in vector store. Upload and index documents to get started.')
                  vectorStatusToastShown.current = true
                }
              }}
            />
          </motion.div>
        )}

        {/* All Files Completed Status */}
        {areAllFilesCompleted() && (
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.3 }}
            className="max-w-4xl mx-auto text-center"
          >
            <Card className="border-green-200 bg-green-50/50">
              <CardContent className="p-6">
                <div className="flex items-center justify-center gap-3">
                  <CheckCircle className="w-8 h-8 text-green-600" />
                  <div>
                    <h3 className="text-lg font-semibold text-green-700">All Files Indexed Successfully!</h3>
                    <p className="text-sm text-green-600">
                      {selectedFiles.length} file(s) have been processed and are ready for search.
                    </p>
                  </div>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleUploadMoreFiles}
                  className="mt-4 text-green-600 border-green-200 hover:bg-green-50"
                >
                  Upload More Files
                </Button>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {/* Info Cards */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="max-w-4xl mx-auto grid md:grid-cols-2 gap-6"
        >
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">What happens during indexing?</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="flex items-start gap-3">
                <div className="w-6 h-6 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-xs font-semibold">1</div>
                <div>
                  <p className="font-medium">Document Processing</p>
                  <p className="text-sm text-muted-foreground">Extract and chunk text content</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-6 h-6 rounded-full bg-purple-100 text-purple-600 flex items-center justify-center text-xs font-semibold">2</div>
                <div>
                  <p className="font-medium">Contextual Enhancement</p>
                  <p className="text-sm text-muted-foreground">Generate contextual embeddings</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="w-6 h-6 rounded-full bg-green-100 text-green-600 flex items-center justify-center text-xs font-semibold">3</div>
                <div>
                  <p className="font-medium">Dual Storage</p>
                  <p className="text-sm text-muted-foreground">Store in ChromaDB + BM25 index</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Supported Formats</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-3">
                {['.txt', '.md', '.markdown', '.rst', '.csv'].map((ext) => (
                  <div key={ext} className="flex items-center gap-2">
                    {getFileTypeIcon(ext)}
                    <Badge variant="outline" className="font-mono text-xs">
                      {ext}
                    </Badge>
                    <span className="text-sm text-muted-foreground">
                      {ext === '.txt' && 'Plain text'}
                      {ext === '.md' && 'Markdown files'}
                      {ext === '.markdown' && 'Markdown alt.'}
                      {ext === '.rst' && 'reStructuredText'}
                      {ext === '.csv' && 'CSV data'}
                    </span>
                  </div>
                ))}
              </div>
              <div className="mt-4 p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
                <p className="text-xs text-blue-600 dark:text-blue-400">
                  <strong>Coming Soon:</strong> PDF, DOCX, XLSX, and JSON format support
                </p>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </DashboardLayout>
  )
} 