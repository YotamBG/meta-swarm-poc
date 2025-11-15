"""Thread-safe in-memory tool registry."""

from __future__ import annotations

from threading import Lock
from typing import Dict, List, Optional
from datetime import datetime


class ToolRegistry:
    """Simple tool registry with basic CRUD operations."""

    def __init__(self) -> None:
        self._tools: Dict[str, dict] = {}
        self._lock = Lock()

    def register(self, name: str, tool_data: dict) -> None:
        """Register or update a tool."""

        with self._lock:
            self._tools[name] = {
                **tool_data,
                "name": name,
                "registered_at": datetime.utcnow().isoformat(),
            }

    def get(self, name: str) -> Optional[dict]:
        with self._lock:
            return self._tools.get(name)

    def unregister(self, name: str) -> None:
        with self._lock:
            self._tools.pop(name, None)

    def list_all(self) -> List[dict]:
        with self._lock:
            return list(self._tools.values())
