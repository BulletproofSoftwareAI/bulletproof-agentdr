"""Telemetry sources the collector can pull from.

Phase 0 ships the broker-feed poller: the broker already emits exactly the
events AgentDR wants on `/v1/feed`, so dogfooding needs no new instrumentation.
The orchestrator-hook tap (emit canonical events straight from the Claude Code
hooks) lands next to it.
"""

from __future__ import annotations

from typing import Iterator

import httpx

from .._core.wire import RouterEvent


def poll_broker_feed(base_url: str, token: str | None = None, after_seq: int = 0, limit: int = 100,
                     client: httpx.Client | None = None) -> Iterator[RouterEvent]:
    """Yield RouterEvents from the broker's `/v1/feed` after a sequence cursor.

    A thin poller to start; swap for the `/v1/feed/stream` SSE endpoint once the
    collector runs as a long-lived service.
    """
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    get = client.get if client else httpx.get
    resp = get(f"{base_url}/v1/feed", params={"after_seq": after_seq, "limit": limit}, headers=headers, timeout=5.0)
    resp.raise_for_status()
    for row in resp.json().get("events", []):
        yield RouterEvent(**row)
