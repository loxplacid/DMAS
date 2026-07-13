"""Context cache — loads project context files once and serves them to all agents.

Prevents every agent from re-reading the same architecture.md, coding_rules.md,
database.md, and decisions.md on each pipeline tick.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, Optional

from AI.runtime.file_loader import FileLoader, FileLoaderError

logger = logging.getLogger("AI.Runtime.Cache")


class ContextCache:
    """Loads and caches project context documents.

    Usage::

        cache = ContextCache(loader)
        arch = cache.get("architecture.md")   # loaded once, cached forever
    """

    # These files are loaded once and never reloaded (stable reference docs).
    STABLE_DOCS = [
        "project.md",
        "architecture.md",
        "database.md",
        "coding_rules.md",
        "ui_guidelines.md",
        "decisions.md",
        "api_connectors.md",
    ]

    def __init__(self, loader: FileLoader) -> None:
        self._loader = loader
        self._cache: Dict[str, str] = {}

    def get(self, filename: str) -> Optional[str]:
        """Return cached content for *filename*, loading it on first access.

        Args:
            filename: e.g. ``"architecture.md"``.

        Returns:
            The file contents, or ``None`` if the file does not exist.
        """
        if filename not in self._cache:
            try:
                content = self._loader.load_context(filename)
                self._cache[filename] = content
                logger.debug("Cached context: %s (%d chars)", filename, len(content))
            except FileLoaderError:
                logger.warning("Context file not found (skipped): %s", filename)
                self._cache[filename] = ""
        return self._cache[filename] or None

    def get_all(self) -> Dict[str, str]:
        """Return a dict of *all* stable context documents."""
        return {doc: self.get(doc) or "" for doc in self.STABLE_DOCS}

    def invalidate(self, filename: str) -> None:
        """Remove a cached entry so it is re-loaded on next access."""
        self._cache.pop(filename, None)
        logger.debug("Invalidated cache for: %s", filename)

    def clear(self) -> None:
        """Clear the entire cache."""
        self._cache.clear()
        logger.debug("Context cache cleared")
