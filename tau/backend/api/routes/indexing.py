"""
Indexing routes for TAU RAG API
Handles document indexing operations
"""

import os
from pathlib import Path
from typing import List, Dict, Any
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
import asyncio
from concurrent.futures import ThreadPoolExecutor

from services.config_service import get_config_service
from services.indexing_service import get_indexing_service
from ..models.indexing import (
    create_operation, get_operation, mark_operation_running, 
    mark_operation_completed, mark_operation_failed, update_operation_progress
)

router = APIRouter(prefix="/indexing", tags=["indexing"])


@router.post("/start")
async def start_indexing():
    """
    Start indexing operation with default configuration
    """
    try:
        config_service = get_config_service()
        indexing_service = get_indexing_service()
        
        # Get data directory from config
        data_directory = config_service._resolve_path(config_service.persist_directory)
        
        # Get all supported files from data directory
        data_path = Path(data_directory)
        if not data_path.exists():
            raise HTTPException(status_code=400, detail=f"Data directory not found: {data_directory}")
        
        # Find all supported files
        supported_extensions = config_service.get_system_settings().supported_file_types
        file_paths = []
        
        for ext in supported_extensions:
            files = list(data_path.glob(f"*{ext}"))
            file_paths.extend([str(f) for f in files])
        
        if not file_paths:
            raise HTTPException(status_code=400, detail="No supported files found in data directory")
        
        # Start indexing
        result = indexing_service.index_documents(file_paths)
        
        return {
            "success": result["success"],
            "message": result["message"],
            "total_documents": result["total_documents"],
            "indexed_files": result["indexed_files"],
            "failed_files": result["failed_files"]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting indexing: {e}")


@router.post("/upload")
async def upload_and_index(files: List[UploadFile] = File(...)):
    """
    Upload files and index them asynchronously
    """
    try:
        config_service = get_config_service()
        
        # Get upload directory from config service property
        upload_dir = Path(config_service.get_system_settings().upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        uploaded_files = []
        failed_files = []
        
        # Save uploaded files
        for file in files:
            try:
                # Check file extension
                file_extension = Path(file.filename).suffix.lower()
                if file_extension not in config_service.get_system_settings().supported_file_types:
                    failed_files.append({
                        "filename": file.filename,
                        "error": f"Unsupported file type: {file_extension}"
                    })
                    continue
                
                # Save file
                file_path = upload_dir / file.filename
                with open(file_path, "wb") as buffer:
                    content = await file.read()
                    buffer.write(content)
                
                uploaded_files.append(str(file_path))
                
            except Exception as e:
                failed_files.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        if not uploaded_files:
            raise HTTPException(status_code=400, detail="No valid files uploaded")
        
        # Create operation for tracking
        operation_id = create_operation(uploaded_files)
        
        # Start async indexing in background
        asyncio.create_task(process_indexing_operation(operation_id, uploaded_files))
        
        return {
            "operation_id": operation_id,
            "status": "pending",
            "files_count": len(uploaded_files),
            "message": f"Started indexing {len(uploaded_files)} files",
            "upload_failures": failed_files
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error uploading files: {e}")


async def process_indexing_operation(operation_id: str, file_paths: List[str]):
    """
    Process indexing operation asynchronously
    """
    try:
        indexing_service = get_indexing_service()
        
        # Mark operation as running
        mark_operation_running(operation_id)
        
        # Create progress callback
        def progress_callback(current: int, total: int, percentage: float):
            update_operation_progress(operation_id, current, f"Processing {current}/{total} files ({percentage:.1f}%)")
        
        # Run indexing in thread pool to avoid blocking
        with ThreadPoolExecutor() as executor:
            # Submit indexing task
            future = executor.submit(
                indexing_service.index_documents, 
                file_paths, 
                progress_callback
            )
            
            try:
                # Wait for completion
                result = future.result()
                
                if result["success"]:
                    mark_operation_completed(operation_id)
                else:
                    mark_operation_failed(operation_id, result.get("message", "Indexing failed"))
                    
            except Exception as e:
                mark_operation_failed(operation_id, f"Indexing operation failed: {e}")
        
    except Exception as e:
        mark_operation_failed(operation_id, f"Indexing operation failed: {e}")


@router.get("/status")
async def get_indexing_status():
    """
    Get current indexing system status
    """
    try:
        indexing_service = get_indexing_service()
        status = indexing_service.get_indexing_status()
        
        return {
            "status": status["status"],
            "message": status["message"],
            "document_count": status["document_count"],
            "last_indexed": status["last_indexed"],
            "persist_directory": status.get("persist_directory"),
            "system_ready": status["status"] in ["ready", "not_initialized"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting indexing status: {e}")


@router.get("/status/{operation_id}")
async def get_operation_status(operation_id: str):
    """
    Get status of a specific indexing operation
    """
    try:
        operation = get_operation(operation_id)
        if not operation:
            raise HTTPException(status_code=404, detail=f"Operation {operation_id} not found")
        
        return operation.to_dict()
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting operation status: {e}")


@router.post("/clear")
async def clear_index():
    """
    Clear the current index
    """
    try:
        indexing_service = get_indexing_service()
        result = indexing_service.clear_index()
        
        return {
            "success": result["success"],
            "message": result["message"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing index: {e}")


@router.get("/config")
async def get_indexing_config():
    """
    Get current indexing configuration
    """
    try:
        config_service = get_config_service()
        
        return {
            "system_settings": {
                "supported_file_types": config_service.get_system_settings().supported_file_types,
                "chunk_size": config_service.get_system_settings().chunk_size,
                "chunk_overlap": config_service.get_system_settings().chunk_overlap,
                "max_file_size_mb": config_service.get_system_settings().max_file_size_mb
            },
            "contextual_settings": {
                "enabled": config_service.get_contextual_settings().enabled,
                "parallel_threads": config_service.get_contextual_settings().parallel_threads
            },
            "paths": {
                "data_directory": config_service.persist_directory,
                "persist_directory": config_service.persist_directory,
                "upload_directory": config_service.get_system_settings().upload_dir
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting indexing config: {e}")