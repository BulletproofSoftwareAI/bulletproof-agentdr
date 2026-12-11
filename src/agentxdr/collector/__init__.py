"""Collector: ingest telemetry, normalize, persist to the signed ledger.

Standalone: accept events on `/v1/ingest` and write them to a local ledger.
Integrated: pull the broker's decision feed and event-router's routing log
(`collector.feeds`), each from a saved cursor.
"""

from .ingest import Collector  # noqa: F401
