"""Telemetry sources the collector pulls from.

Two feeds, each read with a cursor so a consumer resumes where it stopped:

- the broker's signed decision feed, ``GET /v1/feed?after_seq=N`` (an auditor
  or operator token), which answers ``{"records": [...], "next_after_seq": N}``;
- event-router's routing log, ``GET /events?after_id=N`` (the router token),
  which answers ``{"events": [...], "count": n}``, oldest first after the cursor.

Both return the raw rows; mapping them to agent-events is the normalizer's job.
"""

from __future__ import annotations

from typing import Any

import httpx

PAGE = 100


def _get(client: httpx.Client, url: str, token: str | None, params: dict[str, Any]) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    resp = client.get(url, params=params, headers=headers)
    resp.raise_for_status()
    body = resp.json()
    if not isinstance(body, dict):
        raise ValueError("feed answered with a non-object body")
    return body


def fetch_broker_feed(client: httpx.Client, base_url: str, token: str | None, after_seq: int,
                      limit: int = PAGE) -> tuple[list[dict[str, Any]], int]:
    """One page of broker ledger records after ``after_seq``, and the next cursor."""
    body = _get(client, f"{base_url.rstrip('/')}/v1/feed", token, {"after_seq": after_seq, "limit": limit})
    records = body.get("records")
    if not isinstance(records, list):
        raise ValueError("broker feed has no records list")
    nxt = max([after_seq] + [r["seq"] for r in records if isinstance(r, dict) and isinstance(r.get("seq"), int)])
    return records, nxt


def fetch_router_log(client: httpx.Client, base_url: str, token: str | None, after_id: int,
                     limit: int = PAGE) -> tuple[list[dict[str, Any]], int]:
    """One page of event-router routing-log rows after ``after_id``, and the next cursor."""
    body = _get(client, f"{base_url.rstrip('/')}/events", token, {"after_id": after_id, "limit": limit})
    rows = body.get("events")
    if not isinstance(rows, list):
        raise ValueError("routing log has no events list")
    nxt = max([after_id] + [r["id"] for r in rows if isinstance(r, dict) and isinstance(r.get("id"), int)])
    return rows, nxt
