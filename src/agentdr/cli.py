"""AgentDR CLI. Mirrors the broker's `aab` command shape.

    agentdr init node       create the node key and data dir
    agentdr serve           run the collector/control-plane HTTP node
    agentdr verify-ledger   check the signed hash chain
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from ._core.crypto import SigningKey
from ._core.ledger import Ledger
from .config import Config


def _init_node(config: Config) -> int:
    config.data_dir.mkdir(parents=True, exist_ok=True)
    if config.key_path.exists():
        key = SigningKey.load(config.key_path)
        print(f"node key already present at {config.key_path}")
    else:
        key = SigningKey.generate()
        key.save(config.key_path)
        print(f"created node key at {config.key_path}")
    Ledger(config.ledger_path, key)  # creates the ledger schema
    print(f"public key: {key.public_hex()}")
    return 0


def _verify_ledger(config: Config) -> int:
    key = SigningKey.load(config.key_path)
    ledger = Ledger(config.ledger_path, key)
    broken = ledger.verify(key.public_hex())
    if broken is None:
        print("ledger intact")
        return 0
    print(f"ledger BROKEN at seq {broken}", file=sys.stderr)
    return 1


def _serve(config: Config, host: str, port: int) -> int:
    import uvicorn

    from .server import build_app

    uvicorn.run(build_app(config), host=host, port=port)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agentdr", description="AgentDR control plane")
    parser.add_argument("--version", action="version", version=f"agentdr {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="initialize node state")
    p_init.add_argument("what", choices=["node"])

    p_serve = sub.add_parser("serve", help="run the HTTP node")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8701)

    sub.add_parser("verify-ledger", help="verify the signed hash chain")

    args = parser.parse_args(argv)
    config = Config.from_env()

    if args.cmd == "init":
        return _init_node(config)
    if args.cmd == "serve":
        return _serve(config, args.host, args.port)
    if args.cmd == "verify-ledger":
        return _verify_ledger(config)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
