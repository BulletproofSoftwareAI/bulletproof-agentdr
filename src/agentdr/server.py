"""The AgentDR node: a FastAPI control plane mirroring the broker's shape.

Phase 0 surface:
  GET  /health
  GET  /.well-known/agentdr-node.json
  POST /v1/ingest/router      ingest one bulletproof-event-router event
  POST /v1/ingest/otel        ingest one OTel GenAI span
  GET  /v1/records/{id}       read one signed ledger record
  GET  /v1/ledger/verify      verify the hash chain
  GET  /v1/feed               recent agent-events
  GET  /console               read-only viewer
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

from . import __version__
from ._core.crypto import SigningKey
from ._core.ledger import Ledger
from .collector import Collector
from .config import Config
from .detect import Engine
from .graph import Correlator
from .normalizer import from_otel_span, from_router_event
from ._core.wire import RouterEvent


class Plane:
    """Holds the node's ledger, collector, detection engine and correlator."""

    def __init__(self, config: Config):
        self.config = config
        config.data_dir.mkdir(parents=True, exist_ok=True)
        if config.key_path.exists():
            self.key = SigningKey.load(config.key_path)
        else:
            self.key = SigningKey.generate()
            self.key.save(config.key_path)
        self.ledger = Ledger(config.ledger_path, self.key)
        self.collector = Collector(self.ledger)
        self.engine = Engine()
        self.correlator = Correlator()

    def ingest(self, event) -> dict[str, Any]:
        record = self.collector.ingest_event(event)
        self.correlator.add(event)
        detections = [d.__dict__ for d in self.engine.evaluate(event)]
        if detections:
            # Shadow by default: detections are recorded, not acted on.
            self.ledger.append("detections", {"record_id": record["record_id"],
                                               "mode": self.engine.mode(),
                                               "detections": detections})
        return {"record_id": record["record_id"], "seq": record["seq"], "detections": detections}


def build_app(config: Config | None = None) -> FastAPI:
    config = config or Config.from_env()
    plane = Plane(config)
    app = FastAPI(title="AgentDR", version=__version__)

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "version": __version__, "mode": plane.engine.mode()}

    @app.get("/.well-known/agentdr-node.json")
    def node() -> dict[str, Any]:
        return {"component": "agentdr", "version": __version__, "public_key": plane.key.public_hex()}

    @app.post("/v1/ingest/router")
    def ingest_router(body: dict) -> dict[str, Any]:
        return plane.ingest(from_router_event(RouterEvent(**body)))

    @app.post("/v1/ingest/otel")
    def ingest_otel(body: dict) -> dict[str, Any]:
        return plane.ingest(from_otel_span(body))

    @app.get("/v1/records/{record_id}")
    def record(record_id: str):
        rec = plane.ledger.get(record_id)
        return rec or JSONResponse({"error": "not_found"}, status_code=404)

    @app.get("/v1/ledger/verify")
    def verify() -> dict[str, Any]:
        broken = plane.ledger.verify(plane.key.public_hex())
        return {"intact": broken is None, "first_broken_seq": broken}

    @app.get("/v1/feed")
    def feed(limit: int = 100) -> dict[str, Any]:
        rows = [dict(r) for r in plane.ledger][-limit:]
        return {"events": rows}

    @app.get("/console", include_in_schema=False)
    def console():
        return FileResponse(Path(__file__).parent / "console" / "index.html")

    return app
