"""
API route modules
"""

from .indexing import router as indexing_router
from .database import router as database_router
from .document_management import router as document_management_router
from .integrations import router as integrations_router

__all__ = [
	"indexing_router",
	"database_router",
	"document_management_router",
	"integrations_router",
]