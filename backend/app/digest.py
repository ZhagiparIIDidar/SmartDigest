"""Backward-compatible import for the core digest service."""

from backend.app.core.digest import DigestService, IMPORTANCE_ORDER

__all__ = ["DigestService", "IMPORTANCE_ORDER"]
