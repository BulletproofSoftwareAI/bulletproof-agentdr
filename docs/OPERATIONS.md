# Operations

## Run

```bash
agentdr init node     # creates .agentdr/node.key and .agentdr/ledger.db
agentdr serve --host 0.0.0.0 --port 8701
```

Environment:

| Var | Default | Meaning |
| --- | --- | --- |
| `AGENTDR_DATA_DIR` | `.agentdr` | node key + ledger location |
| `AGENTDR_MODE` | `shadow` | `shadow` records, `enforce` acts |
| `AGENTDR_BROKER_URL` | — | broker base URL for Respond + feed ingest |
| `AGENTDR_BROKER_TOKEN` | — | bearer token for the broker |

## Verify the ledger

```bash
agentdr verify-ledger   # exits non-zero and names the first broken seq if tampered
```

## Rollout

Start in `shadow`. Detections are written to the ledger but nothing acts. Turn
on `enforce` per consequence class only after the shadow record shows the
false-positive rate is acceptable — the same posture as the orchestrator hooks.

## Infra (integrated)

Reuses the memory-mono compose: Postgres (trace store at volume), Memgraph
(graph), Qdrant (baselines), Ollama (local judge), n8n (response playbooks).
