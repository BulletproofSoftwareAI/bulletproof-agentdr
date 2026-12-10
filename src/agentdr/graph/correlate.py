"""Correlate agent-events into a session + provenance graph.

Phase-0 placeholder: an in-memory adjacency of spans by trace, enough to walk a
session. Phase 1 backs this with Memgraph (from the suite's service stack) and
adds the delegation edges that make A2A cascade attribution possible.
"""

from __future__ import annotations

from collections import defaultdict

from ..models import AgentEvent


class Correlator:
    def __init__(self) -> None:
        self._by_trace: dict[str, list[AgentEvent]] = defaultdict(list)

    def add(self, event: AgentEvent) -> None:
        self._by_trace[event.trace_id].append(event)

    def session(self, trace_id: str) -> list[AgentEvent]:
        return list(self._by_trace.get(trace_id, []))

    # TODO(Phase 1): persist to Memgraph; add delegation edges (principal ->
    # agent -> sub-agent) and provenance edges (tool_result -> later action)
    # so Detect can query cross-agent influence paths.
