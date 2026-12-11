"""The ingest path: normalize an incoming event and append it to the ledger.

Every path into the ledger goes through `ingest_event`, which minimizes
content first (see `agentxdr.privacy`): prompt and completion text is digested
before it is signed, so it never lands in the append-only record.
"""

from __future__ import annotations

from typing import Any

from .._core.ledger import Ledger
from .._core.wire import RouterEvent
from ..models import AgentEvent
from ..normalizer import from_otel_span, from_router_event
from ..privacy import ContentHasher


class Collector:
    def __init__(self, ledger: Ledger, hasher: ContentHasher):
        self._ledger = ledger
        self._hasher = hasher

    def ingest_event(self, event: AgentEvent) -> tuple[AgentEvent, dict[str, Any]]:
        """Minimize and persist an AgentEvent; returns (the stored event, its ledger record)."""
        stored = event.model_copy(update={"attrs": self._hasher.minimize(event.attrs)})
        return stored, self._ledger.append("agent_event", stored.to_canonical())

    def ingest_router(self, raw: dict[str, Any]) -> tuple[AgentEvent, dict[str, Any]]:
        return self.ingest_event(from_router_event(RouterEvent(**raw)))

    def ingest_otel(self, span: dict[str, Any]) -> tuple[AgentEvent, dict[str, Any]]:
        return self.ingest_event(from_otel_span(span))
