"""
Memanto memory adapters for BugProof Coder.

Supports:
- ``LiveAdapter``: Real Memanto SDK (requires MOORCHEH_API_KEY)
- ``OfflineAdapter``: JSON-backed mock for review / CI / no-key demos
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class OfflineAdapter:
    """JSON-file-backed adapter that mirrors the SdkClient memory API."""

    def __init__(self, storage_path: str = "/tmp/bugproof-memanto-offline.json"):
        self._path = Path(storage_path)
        self._memories: list[dict[str, Any]] = []
        self._agent_id: str = ""
        self._load()

    # ------------------------------------------------------------------
    # File I/O
    # ------------------------------------------------------------------
    def _load(self) -> None:
        if self._path.exists():
            try:
                self._memories = json.loads(self._path.read_text())
            except (json.JSONDecodeError, OSError):
                self._memories = []

    def _save(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(self._memories, indent=2, default=str))

    # ------------------------------------------------------------------
    # Agent management
    # ------------------------------------------------------------------
    def create_agent(self, agent_id: str, **kwargs: Any) -> dict[str, Any]:
        self._agent_id = agent_id
        return {"agent_id": agent_id, "namespace": f"ns-{agent_id}", "pattern": "tool"}

    def activate_agent(self, agent_id: str, **kwargs: Any) -> dict[str, Any]:
        self._agent_id = agent_id
        return {
            "session_token": f"offline-token-{agent_id}",
            "session_id": f"offline-session-{agent_id}",
            "agent_id": agent_id,
            "namespace": f"ns-{agent_id}",
            "expires_at": "2099-12-31T23:59:59",
        }

    # ------------------------------------------------------------------
    # Memory operations
    # ------------------------------------------------------------------
    def remember(
        self,
        agent_id: str,
        memory_type: str = "fact",
        title: str = "",
        content: str = "",
        confidence: float = 0.8,
        tags: list[str] | None = None,
        source: str = "user",
        provenance: str = "explicit_statement",
    ) -> dict[str, Any]:
        mem_id = f"mem-{len(self._memories):04d}"
        memory = {
            "id": mem_id,
            "agent_id": agent_id,
            "type": memory_type,
            "title": title,
            "content": content,
            "confidence": confidence,
            "tags": tags or [],
            "source": source,
            "provenance": provenance,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._memories.append(memory)
        self._save()
        return {
            "memory_id": mem_id,
            "agent_id": agent_id,
            "namespace": f"ns-{agent_id}",
            "status": "stored",
            "confidence": confidence,
        }

    def recall(
        self,
        agent_id: str,
        query: str,
        limit: int = 10,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Word-level keyword-match recall (offline fallback)."""
        query_words = set(query.lower().split())
        matched = [
            m
            for m in self._memories
            if m.get("agent_id") == agent_id
            and (
                any(
                    w in m.get("title", "").lower()
                    or w in m.get("content", "").lower()
                    or any(w in t.lower() for t in m.get("tags", []))
                    for w in query_words
                )
            )
        ]
        return {
            "agent_id": agent_id,
            "query": query,
            "memories": matched[:limit],
            "count": len(matched),
        }

    # ------------------------------------------------------------------
    # Reset for clean demo runs
    # ------------------------------------------------------------------
    def reset(self) -> None:
        self._memories = []
        self._save()


def get_adapter(offline: bool = True, **kwargs: Any):
    """
    Factory: return OfflineAdapter or LiveAdapter.
    """
    if offline:
        return OfflineAdapter(**kwargs)

    # Live path — requires MOORCHEH_API_KEY
    from memanto.cli.client.sdk_client import SdkClient

    api_key = kwargs.get("api_key") or _read_env_key()
    if not api_key:
        raise ValueError(
            "MOORCHEH_API_KEY required for live mode. "
            "Set it in the environment or pass api_key=..."
        )
    return SdkClient(api_key=api_key)


def _read_env_key() -> str | None:
    import os

    from pathlib import Path

    # Try .env in current dir, then project root
    for candidate in [Path.cwd() / ".env"]:
        if candidate.exists():
            for line in candidate.read_text().splitlines():
                if line.strip().startswith("MOORCHEH_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("MOORCHEH_API_KEY")
