"""
Database routes for TAU RAG API
Handles database connections, testing, and configuration
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List

from ..models.database import DatabaseConfig, DatabaseTestResponse
from services.config_service import get_config_service

router = APIRouter(prefix="/database", tags=["database"])


@router.get("/configs", response_model=Dict[str, DatabaseConfig])
async def get_database_configs():
    """
    Get available database configurations
    """
    try:
        config_service = get_config_service()
        return config_service.get_database_configs()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting database configs: {e}")


@router.get("/integrations", response_model=Dict[str, Any])
async def get_integration_configs():
    """
    Get available integration configurations
    """
    try:
        config_service = get_config_service()
        return config_service.get_integration_configs()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting integration configs: {e}")


@router.post("/test", response_model=DatabaseTestResponse)
async def test_database_connection(config: DatabaseConfig):
    """
    Test database connection
    """
    try:
        # Import here to avoid circular imports
        from ..models.database import test_database_connection
        
        result = test_database_connection(config)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error testing database connection: {e}")


@router.get("/status")
async def get_database_status():
    """
    Get overall database status
    """
    try:
        config_service = get_config_service()
        
        # Test MongoDB connection
        mongodb_status = "connected" if config_service.connect() else "disconnected"
        
        return {
            "mongodb": {
                "status": mongodb_status,
                "connection_string": config_service.connection_string
            },
            "configurations": {
                "total_configs": len(config_service.list_all_configs()),
                "available_configs": config_service.list_all_configs()
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting database status: {e}")