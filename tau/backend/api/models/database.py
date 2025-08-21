"""
Models for database operations - minimal implementation
"""

from typing import List, Optional
from pydantic import BaseModel, Field

class DatabaseConfig(BaseModel):
    """Database connection configuration"""
    name: str = Field(description="Friendly name for the database")
    connection_string: str = Field(description="Database connection string")
    database_name: str = Field(description="Database name to connect to")
    collection_names: Optional[List[str]] = Field(default=None, description="Collections/tables to include")
    config_type: str = Field(description="Database type: 'sql', 'mongodb', etc.")

class DatabaseTestResponse(BaseModel):
    """Response from database connection test"""
    status: str  # "success" or "failed"
    message: str
    database: str
    error_details: Optional[str] = None