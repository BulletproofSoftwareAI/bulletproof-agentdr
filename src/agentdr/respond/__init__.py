"""Respond: graduated, identity-bound response (ADR).

The containment hand is the broker, not new code: Respond is a thin client of
its already-built endpoints. Phase 2 wires the full playbook ladder (alert ->
step-up -> freeze -> revoke -> rollback -> quarantine); Phase 0 ships the two
calls that matter and runs alert-only until enforce mode is turned on.
"""

from .actions import Responder  # noqa: F401
