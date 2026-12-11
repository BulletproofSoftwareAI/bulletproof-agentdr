"""Response actions: thin client over the broker's existing control plane.

Contain-by-identity is the broker's `/v1/freeze`; human step-up is its
`/v1/escalations`. AgentXDR does not re-implement enforcement — it decides, and
calls these.
"""

from __future__ import annotations

from typing import Any, Optional

import httpx


class Responder:
    def __init__(self, broker_url: str, token: Optional[str] = None, enforce: bool = False):
        self._url = broker_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"} if token else {}
        self._enforce = enforce

    def contain(self, principal: str, reason: str) -> dict[str, Any]:
        """Freeze a principal at the broker (the identity-bound kill switch).

        In shadow mode, records the intent without calling the broker.
        """
        action = {"action": "freeze", "principal": principal, "reason": reason}
        if not self._enforce:
            return {"shadow": True, **action}
        resp = httpx.post(f"{self._url}/v1/freeze", json={"principal": principal, "reason": reason},
                          headers=self._headers, timeout=5.0)
        resp.raise_for_status()
        return {"shadow": False, **action, "broker": resp.json()}

    def step_up(self, principal: str, request: dict[str, Any]) -> dict[str, Any]:
        """Open a broker escalation for a human to approve or reject."""
        action = {"action": "escalate", "principal": principal, "request": request}
        if not self._enforce:
            return {"shadow": True, **action}
        resp = httpx.post(f"{self._url}/v1/escalations", json={"principal": principal, "request": request},
                          headers=self._headers, timeout=5.0)
        resp.raise_for_status()
        return {"shadow": False, **action, "broker": resp.json()}
