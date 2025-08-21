from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, Union
from datetime import datetime
from enum import Enum

from tau.backend.api.models.database import DatabaseConfig
from tau.backend.api.models.mcp_server import MCPServer

class IntegrationType(str, Enum):
    CONTEXTUAL = "contextual"
    SQL = "sql"
    MCP = "mcp"

class IntegrationStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"

class Integration(BaseModel):
    id: Optional[str] = Field(alias="_id")
    name: str
    type: IntegrationType
    connection_string: str = ""
    config: Union[MCPServer, DatabaseConfig, Dict[str, Any]] = Field(default_factory=dict, description="Configuration parameters for the integration")
    active: bool = True
    status: IntegrationStatus = IntegrationStatus.ACTIVE
    created_at: datetime
    updated_at: datetime
    version: str = "1.0"

    class Config:
        allow_population_by_field_name = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
