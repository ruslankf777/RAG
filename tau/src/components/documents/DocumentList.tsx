'use client'

import React, { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Trash2, FileText, Hash, BookOpen, Database, AlertCircle, CheckCircle, Clock } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Document, listDocuments, removeDocument } from '@/lib/api-client'
import toast from 'react-hot-toast'

interface DocumentListProps {
  onDocumentRemoved?: () => void
  onNoDocuments?: () => void
}

export function DocumentList({ onDocumentRemoved, onNoDocuments }: DocumentListProps) {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(true)
  const [removingDocId, setRemovingDocId] = useState<string | null>(null)
  const [showConfirmDialog, setShowConfirmDialog] = useState<string | null>(null)

  useEffect(() => {
    loadDocuments()
  }, [])

  const loadDocuments = async () => {
    try {
      setLoading(true)
      const response = await listDocuments({ status: 'indexed' })
      if (response.success) {
        setDocuments(response.data.documents)
        
        // Call onNoDocuments callback if no documents found
        if (response.data.documents.length === 0 && onNoDocuments) {
          onNoDocuments()
        }
      } else {
        toast.error('Failed to load documents')
      }
    } catch (error) {
      console.error('Error loading documents:', error)
      toast.error('Failed to load documents')
    } finally {
      setLoading(false)
    }
  }

  const handleRemoveDocument = async (docId: string) => {
    try {
      setRemovingDocId(docId)
      const response = await removeDocument(docId, true) // Hard delete
      
      if (response.success) {
        toast.success(`Removed ${response.data.filename}`)
        setDocuments(prev => prev.filter(doc => doc._id !== docId))
        onDocumentRemoved?.()
      } else {
        toast.error(response.message || 'Failed to remove document')
      }
    } catch (error) {
      console.error('Error removing document:', error)
      toast.error('Failed to remove document')
    } finally {
      setRemovingDocId(null)
      setShowConfirmDialog(null)
    }
  }

  const getFileTypeIcon = (fileType: string) => {
    switch (fileType) {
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
        return <FileText className="w-4 h-4 text-gray-500" />
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'indexed':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'processing':
        return <Clock className="w-4 h-4 text-yellow-500" />
      case 'failed':
        return <AlertCircle className="w-4 h-4 text-red-500" />
      default:
        return <Clock className="w-4 h-4 text-gray-500" />
    }
  }

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-600"></div>
        <span className="ml-2 text-muted-foreground">Loading documents...</span>
      </div>
    )
  }

  if (documents.length === 0) {
    return null // Don't render anything when no documents
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Indexed Documents ({documents.length})</h3>
        <Button
          variant="outline"
          size="sm"
          onClick={loadDocuments}
          disabled={loading}
        >
          Refresh
        </Button>
      </div>

      <AnimatePresence>
        {documents.map((doc) => (
          <motion.div
            key={doc._id}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.2 }}
          >
            <Card className="hover:shadow-md transition-shadow">
              <CardContent className="p-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3 flex-1 min-w-0">
                    {getFileTypeIcon(doc.file_type)}
                    
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center space-x-2">
                        <h4 className="font-medium text-sm truncate">
                          {doc.filename}
                        </h4>
                        <Badge variant="outline" className="text-xs">
                          {doc.file_type}
                        </Badge>
                        {getStatusIcon(doc.status)}
                      </div>
                      
                      <div className="flex items-center space-x-4 mt-1 text-xs text-muted-foreground">
                        <span>{formatFileSize(doc.file_size)}</span>
                        <span>{doc.chunk_count} chunks</span>
                        <span>{formatDate(doc.upload_timestamp)}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setShowConfirmDialog(doc._id)}
                      disabled={removingDocId === doc._id}
                      className="text-red-600 hover:text-red-700 hover:bg-red-50"
                    >
                      {removingDocId === doc._id ? (
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-red-600"></div>
                      ) : (
                        <Trash2 className="w-4 h-4" />
                      )}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Confirmation Dialog */}
            {showConfirmDialog === doc._id && (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.95 }}
                className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50"
                onClick={() => setShowConfirmDialog(null)}
              >
                <Card className="w-96 mx-4" onClick={(e) => e.stopPropagation()}>
                  <CardHeader>
                    <CardTitle className="text-lg flex items-center space-x-2">
                      <Trash2 className="w-5 h-5 text-red-600" />
                      <span>Remove Document</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <p className="text-sm text-gray-600">
                      Are you sure you want to remove <strong>{doc.filename}</strong>?
                    </p>
                    <p className="text-xs text-gray-500">
                      This will permanently delete the document and all its chunks from the system. This action cannot be undone.
                    </p>
                    
                    <div className="flex space-x-2">
                      <Button
                        variant="outline"
                        onClick={() => setShowConfirmDialog(null)}
                        className="flex-1"
                      >
                        Cancel
                      </Button>
                      <Button
                        variant="destructive"
                        onClick={() => handleRemoveDocument(doc._id)}
                        disabled={removingDocId === doc._id}
                        className="flex-1"
                      >
                        {removingDocId === doc._id ? 'Removing...' : 'Remove'}
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  )
} 