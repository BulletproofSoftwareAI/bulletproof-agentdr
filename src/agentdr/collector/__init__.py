"""Collector: ingest telemetry, normalize, persist to the signed ledger.

Standalone: accept events on `/v1/ingest` and write them to a local ledger.
Integrated: tail the broker's `/v1/feed/stream` and the orchestrator hooks.
"""

from .ingest import Collector  # noqa: F401
