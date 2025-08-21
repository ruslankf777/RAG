'use client'

import React, { useCallback, useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Upload, File, X, CheckCircle, AlertCircle, Loader2, FileText, Hash, BookOpen, Database } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'

interface FileUploadProps {
  onFilesSelected: (files: File[]) => void
  onFilesChanged?: (files: File[]) => void // Called whenever files list changes (add/remove)
  onFileStatusChanged?: (fileStatuses: { [key: string]: 'pending' | 'completed' | 'failed' }) => void // Called when file statuses change
  acceptedTypes?: string[]
  maxFiles?: number
  maxSize?: number // in MB
  globalProgress?: number // Overall progress from external source
  isProcessing?: boolean // External processing state
  resetTrigger?: number // Increment this to reset the component
  onRef?: (ref: { openFileDialog: () => void }) => void // Callback to get ref to component methods
}

interface UploadedFile {
  file: File
  id: string
  status: 'pending' | 'uploading' | 'success' | 'error'
  progress: number
  error?: string
}

export function FileUpload({ 
  onFilesSelected, 
  onFilesChanged,
  onFileStatusChanged,
  acceptedTypes = ['.txt', '.md', '.markdown', '.rst', '.csv'],
  maxFiles = 10,
  maxSize = 50,
  globalProgress = 0,
  isProcessing = false,
  resetTrigger = 0,
  onRef
}: FileUploadProps) {
  const [isDragOver, setIsDragOver] = useState(false)
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([])
  const [pendingNotification, setPendingNotification] = useState<File[]>([])
  const hasPendingNotification = useRef(false)
  
  // Store the latest callbacks in refs to avoid dependency issues
  const onFilesChangedRef = useRef(onFilesChanged)
  const onFilesSelectedRef = useRef(onFilesSelected)
  const onFileStatusChangedRef = useRef(onFileStatusChanged)
  const onRefRef = useRef(onRef)
  onFilesChangedRef.current = onFilesChanged
  onFilesSelectedRef.current = onFilesSelected
  onFileStatusChangedRef.current = onFileStatusChanged
  onRefRef.current = onRef

  // Expose methods to parent component
  const openFileDialogRef = useRef(() => {
    const fileInput = document.getElementById('file-upload') as HTMLInputElement
    if (fileInput) {
      fileInput.click()
    }
  })

  // Pass ref to parent component
  useEffect(() => {
    if (onRefRef.current) {
      onRefRef.current({ openFileDialog: openFileDialogRef.current })
    }
  }, [])

  // Handle parent notifications
  React.useEffect(() => {
    // Only notify parent if there's actually a pending notification
    if (hasPendingNotification.current) {
      // Always notify parent, even with 0 files (for when files are removed)
      if (onFilesChangedRef.current) {
        onFilesChangedRef.current(pendingNotification)
      } else if (onFilesSelectedRef.current) {
        onFilesSelectedRef.current(pendingNotification)
      }
      setPendingNotification([])
      hasPendingNotification.current = false
    }
  }, [pendingNotification])

  // Notify parent of file status changes
  const notifyFileStatusChange = useCallback(() => {
    if (onFileStatusChangedRef.current) {
      const fileStatuses: { [key: string]: 'pending' | 'completed' | 'failed' } = {}
      uploadedFiles.forEach(uploadFile => {
        const fileKey = `${uploadFile.file.name}_${uploadFile.file.size}`
        if (uploadFile.status === 'success') {
          fileStatuses[fileKey] = 'completed'
        } else if (uploadFile.status === 'error') {
          fileStatuses[fileKey] = 'failed'
        } else {
          fileStatuses[fileKey] = 'pending'
        }
      })
      onFileStatusChangedRef.current(fileStatuses)
    }
  }, [uploadedFiles])

  // Reset component when resetTrigger changes
  React.useEffect(() => {
    if (resetTrigger > 0) {
      setUploadedFiles([])
      setPendingNotification([])
      hasPendingNotification.current = false
      // Notify parent that files were cleared
      if (onFilesChangedRef.current) {
        onFilesChangedRef.current([])
      }
    }
  }, [resetTrigger])

  // Update file status based on external processing state
  React.useEffect(() => {
    if (isProcessing && uploadedFiles.length > 0) {
      setUploadedFiles(prev => 
        prev.map(file => 
          file.status === 'pending' 
            ? { ...file, status: 'uploading', progress: globalProgress }
            : file.status === 'uploading'
            ? { ...file, progress: globalProgress }
            : file
        )
      )
    } else if (!isProcessing && globalProgress >= 99 && uploadedFiles.length > 0) {
      // Only mark files as complete if they were actually uploading (part of the current operation)
      setUploadedFiles(prev =>
        prev.map(file =>
          file.status === 'uploading'
            ? { ...file, status: 'success', progress: 100 }
            : file
        )
      )
    }
  }, [isProcessing, globalProgress, uploadedFiles.length])

  // Separate effect to notify parent of file status changes
  React.useEffect(() => {
    notifyFileStatusChange()
  }, [notifyFileStatusChange])

  const handleFiles = useCallback((files: File[]) => {
    console.log('handleFiles called with:', files.length, 'files')
    
    // Filter and validate files
    const validFiles = files.filter(file => {
      const filenameParts = file.name.split('.')
      const extension = filenameParts.length > 1 ? '.' + filenameParts.pop()?.toLowerCase() : ''
      const isValidType = extension && acceptedTypes.includes(extension)
      const isValidSize = file.size <= maxSize * 1024 * 1024
      
      console.log(`File ${file.name}: type=${isValidType}, size=${isValidSize}`)
      
      if (!isValidType || !isValidSize) {
        // Add error file
        setUploadedFiles(prev => [...prev, {
          file,
          id: Math.random().toString(36).substring(2, 11),
          status: 'error',
          progress: 0,
          error: !isValidType ? 'Invalid file type' : 'File too large'
        }])
        return false
      }
      return true
    })

    console.log('Valid files:', validFiles.length)

    // Check if we can add more files
    setUploadedFiles(prev => {
      const nonErrorFiles = prev.filter(f => f.status !== 'error')
      const availableSlots = maxFiles - nonErrorFiles.length
      
      console.log('Available slots:', availableSlots)
      
      let updatedFiles = prev
      let filesToAdd: UploadedFile[] = []
      let errorFiles: UploadedFile[] = []
      
      if (availableSlots <= 0) {
        // Add error for exceeding max files
        const excessFiles = validFiles.slice(availableSlots)
        errorFiles = excessFiles.map(file => ({
          file,
          id: Math.random().toString(36).substring(2, 11),
          status: 'error' as const,
          progress: 0,
          error: 'Maximum files exceeded'
        }))
        
        filesToAdd = validFiles.slice(0, availableSlots).map(file => ({
          file,
          id: Math.random().toString(36).substring(2, 11),
          status: 'pending' as const,
          progress: 0
        }))
      } else {
        filesToAdd = validFiles.slice(0, availableSlots).map(file => ({
          file,
          id: Math.random().toString(36).substring(2, 11),
          status: 'pending' as const,
          progress: 0
        }))
      }
      
      updatedFiles = [...prev, ...filesToAdd, ...errorFiles]
      
      // Get all valid files for parent notification
      const allValidFiles = updatedFiles
        .filter(f => f.status !== 'error')
        .map(f => f.file)
      
      // Remove duplicates based on file name and size
      const uniqueFiles = allValidFiles.filter((file, index, self) => 
        index === self.findIndex(f => 
          f.name === file.name && f.size === file.size
        )
      )
      
      console.log('Notifying parent with', uniqueFiles.length, 'total files')
      
      // Always notify parent, even with 0 files (for when files are removed)
      setPendingNotification(uniqueFiles)
      hasPendingNotification.current = true
      
      return updatedFiles
    })
  }, [acceptedTypes, maxSize, maxFiles])

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragOver(false)
    
    const files = Array.from(e.dataTransfer.files)
    handleFiles(files)
  }, [handleFiles])

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    console.log('File input changed:', e.target.files)
    const files = Array.from(e.target.files || [])
    console.log('Selected files:', files)
    
    // Clear existing files when new files are selected via "Choose Files"
    setUploadedFiles([])
    setPendingNotification([])
    hasPendingNotification.current = false
    
    // Handle the new files
    handleFiles(files)
    e.target.value = ''
  }, [handleFiles])

  const removeFile = useCallback((id: string) => {
    console.log('Removing file with id:', id)
    setUploadedFiles(prev => {
      const newFiles = prev.filter(f => f.id !== id)
      
      // Get the actual File objects from the remaining uploaded files
      const remainingFiles = newFiles
        .filter(f => f.status !== 'error') // Only include valid files
        .map(f => f.file)
      
      console.log('Remaining files after removal:', remainingFiles.length)
      
      // Set pending notification to be handled by useEffect (always notify, even with 0 files)
      setPendingNotification(remainingFiles)
      hasPendingNotification.current = true
      
      return newFiles
    })
  }, [])

  const getFileTypeIcon = (filename: string) => {
    const filenameParts = filename.split('.')
    const extension = filenameParts.length > 1 ? '.' + filenameParts.pop()?.toLowerCase() : ''
    
    switch (extension) {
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
        return <File className="w-4 h-4 text-gray-400" />
    }
  }

  const getStatusIcon = (status: UploadedFile['status']) => {
    switch (status) {
      case 'pending':
        return <File className="w-4 h-4 text-gray-400" />
      case 'uploading':
        return <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />
      case 'success':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-500" />
    }
  }

  const getStatusBadge = (status: UploadedFile['status']) => {
    switch (status) {
      case 'pending':
        return <Badge variant="secondary">Pending</Badge>
      case 'uploading':
        return <Badge variant="default">Uploading</Badge>
      case 'success':
        return <Badge variant="success">Complete</Badge>
      case 'error':
        return <Badge variant="destructive">Error</Badge>
    }
  }

  return (
    <div className="w-full max-w-4xl mx-auto space-y-6">
      {/* Upload Area */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <Card className={`transition-all duration-300 ${
          isDragOver 
            ? 'border-primary border-2 bg-primary/5' 
            : 'border-dashed border-2 hover:border-primary/50'
        }`}>
          <CardContent className="p-8">
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className="text-center space-y-4"
            >
              <motion.div
                animate={{ 
                  scale: isDragOver ? 1.1 : 1,
                  rotate: isDragOver ? 5 : 0 
                }}
                transition={{ duration: 0.2 }}
              >
                <Upload className={`w-16 h-16 mx-auto ${
                  isDragOver ? 'text-primary' : 'text-gray-400'
                }`} />
              </motion.div>
              
              <div>
                <h3 className="text-lg font-semibold">
                  {isDragOver ? 'Drop files here' : 'Upload Documents'}
                </h3>
                <p className="text-sm text-muted-foreground mt-2">
                  Drag and drop files here, or click to browse
                </p>
                <div className="flex flex-col items-center gap-2 mt-2">
                  <p className="text-xs text-muted-foreground">
                    Supports: {acceptedTypes.join(', ')} • Max {maxSize}MB per file
                  </p>
                  <div className="flex flex-col items-center gap-1">
                    <div className="flex items-center gap-2" title="Supported file types: TXT, Markdown, reStructuredText, CSV">
                      <span title="Plain text files (.txt)">
                        <FileText className="w-4 h-4 text-blue-500" />
                      </span>
                      <span title="Markdown files (.md, .markdown)">
                        <Hash className="w-4 h-4 text-purple-500" />
                      </span>
                      <span title="reStructuredText files (.rst)">
                        <BookOpen className="w-4 h-4 text-orange-500" />
                      </span>
                      <span title="CSV data files (.csv)">
                        <Database className="w-4 h-4 text-green-500" />
                      </span>
                    </div>
                    <p className="text-xs text-muted-foreground">TXT • MD • RST • CSV</p>
                  </div>
                </div>
              </div>

              <div>
                <input
                  type="file"
                  multiple
                  accept={acceptedTypes.join(',')}
                  onChange={handleFileSelect}
                  className="hidden"
                  id="file-upload"
                  aria-label="Choose files to upload"
                  onClick={(e) => {
                    // Reset the input value to allow selecting the same file again
                    e.currentTarget.value = ''
                  }}
                />
                <label 
                  htmlFor="file-upload"
                  className="inline-block cursor-pointer"
                >
                  <Button 
                    variant="outline" 
                    className="cursor-pointer hover:bg-gray-50 transition-colors"
                    onClick={() => {
                      // Trigger the file input programmatically as backup
                      const fileInput = document.getElementById('file-upload') as HTMLInputElement
                      if (fileInput) {
                        fileInput.click()
                      }
                    }}
                  >
                    Choose Files
                  </Button>
                </label>
              </div>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* File List */}
      <AnimatePresence>
        {uploadedFiles.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.3 }}
          >
            <Card>
              <CardContent className="p-6">
                <h4 className="font-semibold mb-4">
                  Files ({uploadedFiles.length})
                </h4>
                <div className="space-y-3">
                  <AnimatePresence>
                    {uploadedFiles.map((uploadFile) => (
                      <motion.div
                        key={uploadFile.id}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: 20 }}
                        transition={{ duration: 0.2 }}
                        className="flex items-center gap-3 p-3 rounded-lg border bg-gray-50 dark:bg-gray-900"
                      >
                        <div className="flex items-center gap-2">
                          {getFileTypeIcon(uploadFile.file.name)}
                          {getStatusIcon(uploadFile.status)}
                        </div>
                        
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-medium truncate">
                            {uploadFile.file.name}
                          </p>
                          <p className="text-xs text-muted-foreground">
                            {(uploadFile.file.size / 1024 / 1024).toFixed(2)} MB
                          </p>
                          {uploadFile.status === 'uploading' && (
                            <Progress 
                              value={uploadFile.progress} 
                              className="mt-2 h-2"
                            />
                          )}
                          {uploadFile.error && (
                            <p className="text-xs text-red-500 mt-1">
                              {uploadFile.error}
                            </p>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          {getStatusBadge(uploadFile.status)}
                          <Button
                            variant="ghost"
                            size="icon"
                            onClick={() => removeFile(uploadFile.id)}
                            className="h-8 w-8"
                            aria-label={`Remove ${uploadFile.file.name}`}
                          >
                            <X className="w-4 h-4" />
                          </Button>
                        </div>
                      </motion.div>
                    ))}
                  </AnimatePresence>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}