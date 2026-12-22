"""MCP server for the Nioh 3 local knowledge assistant."""

from .server import create_server
from .service import KnowledgeService

__all__ = ["KnowledgeService", "create_server"]
