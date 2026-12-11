"""Runtime configuration, from environment with safe defaults.

AGENTDR_DATA_DIR   where the node key and ledger live (default ./.agentdr)
AGENTDR_MODE       shadow | enforce (default shadow)
AGENTDR_BROKER_URL the authz broker base url (for Respond + feed ingest)
AGENTDR_BROKER_TOKEN  bearer token for the broker (auditor role, to read its feed)
AGENTDR_ROUTER_URL    event-router base url; set it to pull the routing log
AGENTDR_ROUTER_TOKEN  bearer token for event-router
AGENTDR_FEED_INTERVAL_S  seconds between feed pulls (default 5)
AGENTDR_TOKENS_FILE   this node's API tokens (default <data dir>/tokens.yaml)
AGENTDR_JUDGE_URL     Ollama base url for the tier-3 judge (unset = judge off)
AGENTDR_JUDGE_MODEL   model the judge uses (default llama3.2)
AGENTDR_JUDGE_TIMEOUT_S  seconds per judge call (default 20)
AGENTDR_MEMGRAPH_URI  bolt url of a shared Memgraph (unset = in-memory graph)
AGENTDR_MEMGRAPH_USER / AGENTDR_MEMGRAPH_PASSWORD  Memgraph auth, if enabled
AGENTDR_ALERT_THRESHOLD  low | medium | high (default high)
AGENTDR_ALERT_WEBHOOK    POST alerts here in the event-router wire shape
AGENTDR_ALERT_WEBHOOK_TOKEN  bearer token for that webhook
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Config:
    data_dir: Path
    mode: str
    broker_url: str | None
    broker_token: str | None
    tokens_file: Path | None = None
    judge_url: str | None = None
    judge_model: str = "llama3.2"
    judge_timeout_s: float = 20.0
    memgraph_uri: str | None = None
    memgraph_user: str | None = None
    memgraph_password: str | None = None
    alert_threshold: str = "high"
    alert_webhook: str | None = None
    alert_webhook_token: str | None = None
    router_url: str | None = None
    router_token: str | None = None
    feed_interval_s: float = 5.0

    @property
    def feeds_path(self) -> Path:
        return self.data_dir / "feeds.json"

    @property
    def key_path(self) -> Path:
        return self.data_dir / "node.key"

    @property
    def ledger_path(self) -> Path:
        return self.data_dir / "ledger.db"

    @property
    def privacy_key_path(self) -> Path:
        return self.data_dir / "privacy.key"

    @property
    def tokens_path(self) -> Path:
        return self.tokens_file or self.data_dir / "tokens.yaml"

    @classmethod
    def from_env(cls) -> "Config":
        data_dir = Path(os.environ.get("AGENTDR_DATA_DIR", ".agentdr"))
        tokens_file = os.environ.get("AGENTDR_TOKENS_FILE")
        return cls(
            data_dir=data_dir,
            mode=os.environ.get("AGENTDR_MODE", "shadow"),
            broker_url=os.environ.get("AGENTDR_BROKER_URL"),
            broker_token=os.environ.get("AGENTDR_BROKER_TOKEN"),
            tokens_file=Path(tokens_file) if tokens_file else None,
            judge_url=os.environ.get("AGENTDR_JUDGE_URL") or None,
            judge_model=os.environ.get("AGENTDR_JUDGE_MODEL", "llama3.2"),
            judge_timeout_s=float(os.environ.get("AGENTDR_JUDGE_TIMEOUT_S", "20")),
            memgraph_uri=os.environ.get("AGENTDR_MEMGRAPH_URI") or None,
            memgraph_user=os.environ.get("AGENTDR_MEMGRAPH_USER") or None,
            memgraph_password=os.environ.get("AGENTDR_MEMGRAPH_PASSWORD") or None,
            alert_threshold=os.environ.get("AGENTDR_ALERT_THRESHOLD", "high"),
            alert_webhook=os.environ.get("AGENTDR_ALERT_WEBHOOK") or None,
            alert_webhook_token=os.environ.get("AGENTDR_ALERT_WEBHOOK_TOKEN") or None,
            router_url=os.environ.get("AGENTDR_ROUTER_URL") or None,
            router_token=os.environ.get("AGENTDR_ROUTER_TOKEN") or None,
            feed_interval_s=float(os.environ.get("AGENTDR_FEED_INTERVAL_S", "5")),
        )
