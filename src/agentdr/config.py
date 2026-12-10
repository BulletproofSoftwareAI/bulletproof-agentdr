"""Runtime configuration, from environment with safe defaults.

AGENTDR_DATA_DIR   where the node key and ledger live (default ./.agentdr)
AGENTDR_MODE       shadow | enforce (default shadow)
AGENTDR_BROKER_URL the authz broker base url (for Respond + feed ingest)
AGENTDR_BROKER_TOKEN  bearer token for the broker
AGENTDR_TOKENS_FILE   this node's API tokens (default <data dir>/tokens.yaml)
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
        )
