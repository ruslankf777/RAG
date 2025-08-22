"""Integrations API Routes

Provides minimal endpoints for creating, listing, retrieving and updating
non-contextual integrations (SQL, MCP). Contextual integrations are excluded.

Adheres to SOLID:
 - SRP: Router only orchestrates HTTP <-> service translation
 - OCP: Adding new integration types requires no changes to existing logic
 - LSP: Service abstraction returns domain model; router treats it uniformly
 - ISP: Narrow request models (Create/Update) for specific operations
 - DIP: Depends on IntegrationService accessor, not concrete instantiation
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Body, status
from pydantic import BaseModel, Field

from ..models.integration import Integration, IntegrationType, IntegrationStatus
from services.integration_service import get_integration_service, IntegrationService

# Expose under /api/integrations to align with frontend fetch `${API_BASE_URL}/api/integrations`
router = APIRouter(prefix="/api/integrations", tags=["integrations"])


# ----------------------------- Request Models ----------------------------- #

class IntegrationCreateRequest(BaseModel):
	name: str = Field(..., description="Unique integration name")
	type: IntegrationType = Field(..., description="Integration type (sql, mcp)")
	config: Dict[str, Any] = Field(default_factory=dict, description="Type-specific configuration")
	active: bool = True
	overwrite_if_exists: bool = False

	def ensure_supported(self):
		if self.type == IntegrationType.CONTEXTUAL:
			raise ValueError("Contextual integrations are not supported via this endpoint")


class IntegrationUpdateRequest(BaseModel):
	name: Optional[str] = Field(None, description="New name for integration")
	connection_string: Optional[str] = None
	active: Optional[bool] = None
	status: Optional[IntegrationStatus] = None
	config: Optional[Dict[str, Any]] = Field(None, description="Partial config update (shallow merge)")

	def sanitized_updates(self) -> Dict[str, Any]:
		updates: Dict[str, Any] = {}
		if self.name is not None:
			updates["name"] = self.name
		if self.connection_string is not None:
			updates["connection_string"] = self.connection_string
		if self.active is not None:
			updates["active"] = self.active
		if self.status is not None:
			updates["status"] = self.status.value
		if self.config is not None:
			updates["config"] = self.config
		return updates


# ----------------------------- Dependencies ----------------------------- #

def _get_service() -> IntegrationService:
	return get_integration_service()


# ----------------------------- Routes ----------------------------- #

@router.post("", response_model=Integration, status_code=status.HTTP_201_CREATED)
def create_integration(req: IntegrationCreateRequest, service: IntegrationService = Depends(_get_service)):
	try:
		req.ensure_supported()
		integ = service.create_integration(
			name=req.name,
			integration_type=req.type,
			config=req.config,
			active=req.active,
			overwrite_if_exists=req.overwrite_if_exists,
		)
		return integ
	except ValueError as ve:
		raise HTTPException(status_code=400, detail=str(ve)) from ve
	except Exception as e:
		raise HTTPException(status_code=500, detail="Failed to create integration") from e


@router.get("", response_model=List[Integration])
def list_integrations(include_inactive: bool = Query(True), service: IntegrationService = Depends(_get_service)):
	try:
		return service.list_integrations(include_inactive=include_inactive)
	except Exception as e:
		raise HTTPException(status_code=500, detail="Failed to list integrations") from e


@router.get("/{integration_id}", response_model=Integration)
def get_integration(integration_id: str, service: IntegrationService = Depends(_get_service)):
	integ = service.get_integration(integration_id=integration_id)
	if not integ:
		raise HTTPException(status_code=404, detail="Integration not found")
	return integ


@router.patch("/{integration_id}", response_model=Integration)
def update_integration(integration_id: str, req: IntegrationUpdateRequest, service: IntegrationService = Depends(_get_service)):
	updates = req.sanitized_updates()
	if not updates:
		raise HTTPException(status_code=400, detail="No update fields provided")
	try:
		integ = service.update_integration(integration_id=integration_id, updates=updates)
		return integ
	except ValueError as ve:
		raise HTTPException(status_code=400, detail=str(ve)) from ve
	except Exception:
		raise HTTPException(status_code=500, detail="Failed to update integration")


# Optional: get by name via query (avoid route conflict with ID by using separate path)
@router.get("/by-name/{name}", response_model=Integration)
def get_integration_by_name(name: str, service: IntegrationService = Depends(_get_service)):
	integ = service.get_integration(name=name)
	if not integ:
		raise HTTPException(status_code=404, detail="Integration not found")
	return integ
