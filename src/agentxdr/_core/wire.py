"""The `bulletproof-event-router` wire shape.

The cross-component event contract already used across the suite (the broker's
`siem.py` emits it; the a2a-gateway POSTs to it): one envelope with
``category``, ``type``, ``source``, ``timestamp``, ``correlation_id`` and a
free-form ``payload``. AgentXDR conforms to this shape on the wire and maps it
to/from the canonical agent-event internally.

This module is contract-layer: change it only additively, under strict semver,
once it moves into `bulletproof-core`.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class RouterEvent(BaseModel):
    category: str
    type: str
    source: str
    timestamp: str
    correlation_id: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)
