"""The tiered detection engine (Phase-0 deterministic seeds).

Each detection maps to the catalog in the PRD (ATLAS / OWASP). Phase 0 ships
Tier-1 deterministic checks only; they run in shadow mode by default, so they
record what they WOULD flag before anything acts on them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from ..models import AgentEvent, Consequence, Origin


@dataclass
class Detection:
    signal: str          # closed enum of detection ids
    severity: str        # low | medium | high
    maps_to: str         # ATLAS / OWASP reference
    note: str


def _shadow() -> bool:
    return os.environ.get("AGENTDR_MODE", "shadow").lower() != "enforce"


class Engine:
    """Tier-1 deterministic detections over a single event. Tiers 2-3 (baseline,
    LLM judge) are added in Phase 1."""

    def evaluate(self, event: AgentEvent) -> list[Detection]:
        out: list[Detection] = []

        # Indirect prompt injection: a consequential action whose instruction
        # traces to tool-returned content, not the user.
        if event.origin == Origin.tool_content and event.consequence in (
            Consequence.irreversible,
            Consequence.financial,
        ):
            out.append(
                Detection(
                    signal="indirect_injection",
                    severity="high",
                    maps_to="OWASP LLM01; ATLAS",
                    note="consequential action sourced from tool content",
                )
            )

        # Missing authority: a consequential action with no AAB token bound.
        if event.identity.token_id is None and event.consequence in (
            Consequence.irreversible,
            Consequence.financial,
        ):
            out.append(
                Detection(
                    signal="unauthorized_action",
                    severity="high",
                    maps_to="OWASP Agentic; ATLAS",
                    note="no capability token on a consequential action",
                )
            )

        return out

    def mode(self) -> str:
        return "shadow" if _shadow() else "enforce"
