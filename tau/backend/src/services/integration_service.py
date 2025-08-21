"""Integration Service

Provides creation, retrieval, and update functionality for non-contextual
integrations (currently SQL + MCP). Contextual integrations are intentionally
skipped per requirements.

Design notes:
 - Storage: MongoDB collection `integrations` (lazy connection on demand)
 - Retrieval: Delegated to ConfigService for consistency/caching
 - Models: Uses specific model (DatabaseConfig / MCPServer) based on type
 - Skips IntegrationType.CONTEXTUAL for create/update/get (raises ValueError)

Assumptions:
 - A MongoDB connection string is available via env var MONGODB_URI or passed in.
 - ConfigService.get_all_integrations() returns a list[dict] (may be empty / unimplemented).
 - Minimal error handling; can be expanded later.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any, Union
from datetime import datetime
import os

from bson import ObjectId
from pymongo import MongoClient, ReturnDocument
from pymongo.collection import Collection

from tau.backend.api.models.integration import (
	Integration, IntegrationType, IntegrationStatus
)
from tau.backend.api.models.database import DatabaseConfig
from tau.backend.api.models.mcp_server import MCPServer
from tau.backend.src.services.config_service import get_config_service


class IntegrationService:
	"""Service for managing integrations (excluding contextual)."""

	def __init__(
		self,
		mongo_uri: Optional[str] = None,
		db_name: str = "tau_rag",
		collection_name: str = "integrations",
	) -> None:
		self._mongo_uri = mongo_uri or os.getenv("MONGODB_URI", "")
		self._db_name = db_name
		self._collection_name = collection_name
		self._client: Optional[MongoClient] = None
		self._collection: Optional[Collection] = None

	# ----------------------- internal helpers ----------------------- #
	def _ensure_connection(self):
		if not self._collection:
			if not self._mongo_uri:
				raise RuntimeError("MongoDB connection string not provided (MONGODB_URI env var missing)")
			self._client = MongoClient(self._mongo_uri)
			self._collection = self._client[self._db_name][self._collection_name]

	def _now(self) -> datetime:
		return datetime.utcnow()

	def _build_integration_doc(
		self,
		name: str,
		integration_type: IntegrationType,
		config: Dict[str, Any],
		active: bool = True,
	) -> Dict[str, Any]:
		if integration_type == IntegrationType.CONTEXTUAL:
			raise ValueError("Contextual integrations are not supported by this service")

		created_at = self._now()

		# Select proper model for config
		if integration_type == IntegrationType.SQL:
			db_cfg = DatabaseConfig(**config)
			connection_string = db_cfg.connection_string
			stored_config: Union[Dict[str, Any], DatabaseConfig, MCPServer] = db_cfg.model_dump()
		elif integration_type == IntegrationType.MCP:
			# Provide a default name fallback inside MCP config
			mcp_cfg = MCPServer(
				name=config.get("name", name),
				command=config["command"],
				args=config.get("args", []),
				env=config.get("env", {}),
			)
			connection_string = ""  # Not applicable
			# Ensure serializable dict
			stored_config = mcp_cfg.model_dump(by_alias=True)
		else:  # Fallback (should not reach due to enum) 
			raise ValueError(f"Unsupported integration type: {integration_type}")

		return {
			"name": name,
			"type": integration_type.value,
			"connection_string": connection_string,
			"config": stored_config,
			"active": active,
			"status": IntegrationStatus.ACTIVE.value if active else IntegrationStatus.INACTIVE.value,
			"created_at": created_at,
			"updated_at": created_at,
			"version": "1.0",
		}

	# ----------------------- public methods ----------------------- #
	def create_integration(
		self,
		name: str,
		integration_type: IntegrationType,
		config: Dict[str, Any],
		active: bool = True,
		overwrite_if_exists: bool = False,
	) -> Integration:
		"""Create a new integration.

		Args:
			name: Integration name (unique logical key)
			integration_type: Type (SQL / MCP) – contextual rejected
			config: Type-specific config dict
			active: Whether integration starts active
			overwrite_if_exists: If True, update existing by name instead
		Returns:
			Integration model instance
		"""
		if integration_type == IntegrationType.CONTEXTUAL:
			raise ValueError("Contextual integration creation is skipped per requirements")

		self._ensure_connection()

		existing = self._collection.find_one({"name": name, "type": integration_type.value})
		doc = self._build_integration_doc(name, integration_type, config, active)

		if existing:
			if not overwrite_if_exists:
				raise ValueError(f"Integration '{name}' of type '{integration_type.value}' already exists")
			doc["updated_at"] = self._now()
			self._collection.update_one({"_id": existing["_id"]}, {"$set": doc})
			inserted_id = existing["_id"]
			full_doc = self._collection.find_one({"_id": inserted_id})
		else:
			result = self._collection.insert_one(doc)
			inserted_id = result.inserted_id
			full_doc = {**doc, "_id": inserted_id}

		return self._to_model(full_doc)

	def update_integration(
		self,
		integration_id: Optional[str] = None,
		name: Optional[str] = None,
		updates: Optional[Dict[str, Any]] = None,
	) -> Integration:
		"""Update an existing integration (non-contextual).

		Args:
			integration_id: Mongo ObjectId string
			name: Name filter (used if id not provided)
			updates: Fields to update (config merges shallowly)
		"""
		if not integration_id and not name:
			raise ValueError("integration_id or name required")
		updates = updates or {}
		if "type" in updates and updates["type"] == IntegrationType.CONTEXTUAL:
			raise ValueError("Cannot update to contextual integration type")

		self._ensure_connection()
		query: Dict[str, Any] = {}
		if integration_id:
			try:
				query["_id"] = ObjectId(integration_id)
			except Exception:
				raise ValueError("Invalid integration_id")
		if name:
			query["name"] = name

		existing = self._collection.find_one(query)
		if not existing:
			raise ValueError("Integration not found")
		if existing["type"] == IntegrationType.CONTEXTUAL.value:
			raise ValueError("Contextual integrations are skipped by this service")

		set_fields: Dict[str, Any] = {}
		for key in ["name", "connection_string", "active", "status"]:
			if key in updates:
				set_fields[key] = updates[key]
		if "config" in updates and isinstance(updates["config"], dict):
			# shallow merge
			merged = {**existing.get("config", {}), **updates["config"]}
			set_fields["config"] = merged

		set_fields["updated_at"] = self._now()

		full_doc = self._collection.find_one_and_update(
			{"_id": existing["_id"]},
			{"$set": set_fields},
			return_document=ReturnDocument.AFTER,
		)
		return self._to_model(full_doc)

	def get_integration(
		self,
		integration_id: Optional[str] = None,
		name: Optional[str] = None,
	) -> Optional[Integration]:
		"""Retrieve single integration via ConfigService cache (read-only)."""
		if not integration_id and not name:
			raise ValueError("integration_id or name required")

		# Use ConfigService for retrieval
		cfg = get_config_service()
		try:
			items = cfg.get_all_integrations()  # type: ignore[attr-defined]
		except Exception:
			# Fallback: direct collection if config service not implemented
			self._ensure_connection()
			items = list(self._collection.find())

		for raw in items or []:
			if raw.get("type") == IntegrationType.CONTEXTUAL.value:
				continue  # skip contextual
			if integration_id and str(raw.get("_id")) != integration_id:
				continue
			if name and raw.get("name") != name:
				continue
			return self._to_model(raw)
		return None

	def list_integrations(self, include_inactive: bool = True) -> List[Integration]:
		"""List all non-contextual integrations via ConfigService."""
		cfg = get_config_service()
		try:
			items = cfg.get_all_integrations()  # type: ignore[attr-defined]
		except Exception:
			self._ensure_connection()
			items = list(self._collection.find())

		out: List[Integration] = []
		for raw in items or []:
			if raw.get("type") == IntegrationType.CONTEXTUAL.value:
				continue
			if not include_inactive and not raw.get("active", True):
				continue
			out.append(self._to_model(raw))
		return out

	# ----------------------- conversion ----------------------- #
	def _to_model(self, raw: Dict[str, Any]) -> Integration:
		return Integration(
			_id=str(raw.get("_id")) if raw.get("_id") else None,
			name=raw.get("name"),
			type=IntegrationType(raw.get("type")),
			connection_string=raw.get("connection_string", ""),
			config=raw.get("config", {}),
			active=raw.get("active", True),
			status=IntegrationStatus(raw.get("status", IntegrationStatus.ACTIVE.value)),
			created_at=raw.get("created_at", self._now()),
			updated_at=raw.get("updated_at", self._now()),
			version=raw.get("version", "1.0"),
		)


# Singleton-style accessor (optional convenience)
_integration_service: Optional[IntegrationService] = None


def get_integration_service() -> IntegrationService:
	global _integration_service
	if _integration_service is None:
		_integration_service = IntegrationService()
	return _integration_service

    