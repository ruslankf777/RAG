"""
Models for indexing operations - only what's actually implemented
"""

import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

class UploadResponse(BaseModel):
    """Response for file upload operation"""
    operation_id: str = Field(..., description="Unique operation ID for tracking")
    status: str = Field(..., description="Operation status")
    files_count: int = Field(..., description="Number of files uploaded")
    message: str = Field(..., description="Status message")

class OperationStatus(BaseModel):
    """Status of an indexing operation"""
    operation_id: str = Field(..., description="Unique operation ID")
    status: str = Field(..., description="Operation status: pending, running, completed, failed")
    progress_percentage: int = Field(..., description="Progress percentage (0-100)")
    current_step: str = Field(..., description="Current processing step")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    detailed_status: Optional[str] = Field(None, description="Detailed status information")
    files_processed: int = Field(0, description="Number of files processed")
    total_files: int = Field(0, description="Total number of files")
    start_time: Optional[datetime] = Field(None, description="Operation start time")
    end_time: Optional[datetime] = Field(None, description="Operation end time")

class IndexingOperation:
    """Internal operation tracking class"""
    def __init__(self, operation_id: str, files: List[str]):
        self.operation_id = operation_id
        self.files = files
        self.total_files = len(files)
        self.files_processed = 0
        self.status = "pending"
        self.current_step = "Initializing"
        self.error_message = None
        self.start_time = datetime.now()
        self.end_time = None
        self.progress_percentage = 0
        
    def update_progress(self, files_processed: int, current_step: str):
        """Update operation progress"""
        self.files_processed = files_processed
        self.current_step = current_step
        self.progress_percentage = int((files_processed / self.total_files) * 100) if self.total_files > 0 else 0
        
    def mark_running(self):
        """Mark operation as running"""
        self.status = "running"
        self.current_step = "Processing files"
        
    def mark_completed(self):
        """Mark operation as completed"""
        self.status = "completed"
        self.current_step = "Completed"
        self.progress_percentage = 100
        self.end_time = datetime.now()
        
    def mark_failed(self, error_message: str):
        """Mark operation as failed"""
        self.status = "failed"
        self.error_message = error_message
        self.end_time = datetime.now()
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response"""
        return {
            "operation_id": self.operation_id,
            "status": self.status,
            "progress_percentage": self.progress_percentage,
            "current_step": self.current_step,
            "error_message": self.error_message,
            "detailed_status": f"Processed {self.files_processed}/{self.total_files} files",
            "files_processed": self.files_processed,
            "total_files": self.total_files,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None
        }

# Global operation store
_operations: Dict[str, IndexingOperation] = {}

def create_operation(files: List[str]) -> str:
    """Create a new operation and return its ID"""
    operation_id = str(uuid.uuid4())
    _operations[operation_id] = IndexingOperation(operation_id, files)
    return operation_id

def get_operation(operation_id: str) -> Optional[IndexingOperation]:
    """Get operation by ID"""
    return _operations.get(operation_id)

def update_operation_progress(operation_id: str, files_processed: int, current_step: str):
    """Update operation progress"""
    operation = get_operation(operation_id)
    if operation:
        operation.update_progress(files_processed, current_step)

def mark_operation_running(operation_id: str):
    """Mark operation as running"""
    operation = get_operation(operation_id)
    if operation:
        operation.mark_running()

def mark_operation_completed(operation_id: str):
    """Mark operation as completed"""
    operation = get_operation(operation_id)
    if operation:
        operation.mark_completed()

def mark_operation_failed(operation_id: str, error_message: str):
    """Mark operation as failed"""
    operation = get_operation(operation_id)
    if operation:
        operation.mark_failed(error_message)