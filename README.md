# bulletproof-agentdr

The agent detection-and-response control plane (AIEM + ADR) for the Bulletproof
suite — it records every agent interaction as structured, identity-bound,
signed telemetry, detects dangerous behavior across a session, and contains it
by revoking the agent's authority at the broker, not by killing a process.

Sibling to `bulletproof-authz-broker`: the broker is the *hand* (it enforces),
AgentDR is the *brain* (it observes and decides). Containment in AgentDR is a
call to the broker's existing `/v1/freeze`.

## Shape

One repo, five components, each a standalone package over a shared core:

- **collector** — ingest the event-router feed and OTel GenAI spans; persist to a signed ledger. *(Phase 0)*
- **normalizer** — map raw telemetry to the canonical agent-event. *(Phase 0)*
- **graph** — session, provenance and delegation correlation (in-memory, or shared Memgraph). *(Phase 1)*
- **detect** — tiered engine: deterministic policy → session/behavioral → local LLM judge, over a versioned catalog. *(Phase 1)*
- **respond** — graduated, identity-bound response via the broker. *(Phase 2)*

`src/agentdr/_core/` is the proto-`bulletproof-core`: `canonical`, `ids`,
`crypto`, `ledger`, `wire` — vendored from the broker, destined for a shared
package both components depend on.

## Core principles

1. Emit from the runtime, never self-reported by the agent.
2. Provenance is a first-class field — it is what makes injection detectable.
3. Contain by identity, not by process — the broker revokes the capability.
4. Fail-closed on irreversible/financial actions, fail-open on read-only.
5. Shadow by default — detections measure before they act.
6. Standards-native — OTel GenAI on the wire, portable to any backend.

## Quick start

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/agentdr init node       # prints a `collector` and an `operator` token, once
.venv/bin/agentdr serve           # analyst console: http://127.0.0.1:8701/console (paste the operator token)
```

Every `/v1/*` endpoint needs a bearer token; with no tokens file the node
refuses all of them. Ingest one event:

```bash
export INGEST_TOKEN=adr_…    # the collector token from `init node`
export READ_TOKEN=adr_…      # the operator token
curl -s localhost:8701/v1/ingest/router -H "Authorization: Bearer $INGEST_TOKEN" \
  -H 'content-type: application/json' -d '{
  "category":"agent","type":"tool_call","source":"orchestrator",
  "timestamp":"2026-12-10T00:00:00Z","correlation_id":"trc_demo",
  "payload":{"kind":"tool_call","tool":"send_email","consequence":"irreversible","origin":"tool_content"}
}'
curl -s localhost:8701/v1/ledger/verify -H "Authorization: Bearer $READ_TOKEN"
```

## Status

| Phase | What | Where |
| --- | --- | --- |
| 0 | Collector, canonical schema, signed ledger, read-only console, token auth, content minimization — **shipped** | `src/agentdr/` |
| 1 | Correlation graph, tiered detection (3 tiers), 9-behavior catalog, alerting, analyst console — **shipped, shadow-only** | `graph/`, `detect/`, `alerts.py`, `console/` |
| 2 | Response via broker freeze/escalations | `respond/` |
| 3 | A2A/delegation detections, SIEM federation, multi-tenant | — |

Released: **0.2.0** (phases 0 and 1, plus feed pullers for the broker and event-router) — see [CHANGELOG.md](CHANGELOG.md).

Design rationale and the full PRD: the AgentDR PRD doc (see `docs/PRD.md`).

## Tests

```bash
.venv/bin/python -m pytest -q
```
