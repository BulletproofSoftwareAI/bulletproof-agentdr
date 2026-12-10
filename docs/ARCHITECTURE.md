# Architecture

Telemetry flows up from the agents into the plane; the plane's verdict flows
back to the broker, which contains the agent by revoking its capability.

```
agents/frameworks ──signed telemetry──▶ collector ─▶ normalizer ─▶ ledger
                                                         │
                                            graph ◀──────┤
                                            detect ◀─────┘
                                            respond ──freeze/escalate──▶ broker
```

- **collector** — HTTP ingest (`/v1/ingest/*`) and, integrated, a tail of the
  broker's `/v1/feed/stream` and the orchestrator hooks.
- **normalizer** — OTel GenAI spans and event-router events → `AgentEvent`.
- **ledger** — signed, hash-chained, append-only (`_core/ledger.py`).
- **graph** — session/provenance/delegation correlation (Memgraph, Phase 1).
- **detect** — tiered engine, shadow-by-default (Phase 1 fills baseline + judge).
- **respond** — thin client over the broker's `/v1/freeze` and `/v1/escalations`.

## The shared core

`_core/` is the proto-`bulletproof-core`. Contract layer (strict semver when
extracted): `canonical`, `wire`, the ledger record format. SDK layer (looser):
`crypto`, `ledger`, `ids`. The broker and AgentDR both depend on it; neither
depends on the other's internals.
