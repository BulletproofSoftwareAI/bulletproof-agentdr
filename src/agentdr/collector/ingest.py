"""The ingest path: normalize an incoming event and append it to the ledger."""

from __future__ import annotations

from typing import Any

from .._core.ledger import Ledger
from .._core.wire import RouterEvent
from ..models import AgentEvent
from ..normalizer import from_otel_span, from_router_event


class Collector:
    def __init__(self, ledger: Ledger):
        self._ledger = ledger

    def ingest_event(self, event: AgentEvent) -> dict[str, Any]:
        """Persist an already-canonical AgentEvent; returns the ledger record."""
        return self._ledger.append("agent_event", event.to_canonical())

    def ingest_router(self, raw: dict[str, Any]) -> dict[str, Any]:
        return self.ingest_event(from_router_event(RouterEvent(**raw)))

    def ingest_otel(self, span: dict[str, Any]) -> dict[str, Any]:
        return self.ingest_event(from_otel_span(span))
