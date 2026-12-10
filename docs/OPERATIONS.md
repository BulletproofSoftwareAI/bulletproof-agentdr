# Operations

## Run

```bash
agentdr init node     # node key, privacy key, ledger, and a first collector + operator token
agentdr serve --host 0.0.0.0 --port 8701
```

`init node` writes, under the data dir: `node.key` (Ed25519 ledger signing
key), `privacy.key` (HMAC key for content digests), `ledger.db`, and
`tokens.yaml` (token hashes). All key files are created 0600; keep the data dir
out of version control and backups that leave the host.

Environment:

| Var | Default | Meaning |
| --- | --- | --- |
| `AGENTDR_DATA_DIR` | `.agentdr` | node key, privacy key, tokens + ledger location |
| `AGENTDR_TOKENS_FILE` | `<data dir>/tokens.yaml` | this node's API tokens: `{tokens: [{name, sha256, roles}]}` |
| `AGENTDR_MODE` | `shadow` | `shadow` records, `enforce` acts |
| `AGENTDR_BROKER_URL` | — | broker base URL for Respond + feed ingest |
| `AGENTDR_BROKER_TOKEN` | — | bearer token for the broker |

## Tokens

Same model as the broker: bearer tokens, stored only as SHA-256 hashes,
compared in constant time. With no tokens file every protected endpoint answers
401 (fail-closed).

| Role | Can |
| --- | --- |
| `ingest` | `POST /v1/ingest/router`, `POST /v1/ingest/otel` |
| `auditor` | `GET /v1/feed`, `GET /v1/records/{id}`, `GET /v1/ledger/verify` |
| `operator` | everything `auditor` can (response actions arrive in Phase 2) |

```bash
agentdr token create --name orchestrator-hooks --role ingest   # printed once
```

Restart `agentdr serve` after adding a token. `/health`,
`/.well-known/agentdr-node.json` and the `/console` page itself stay public; the
console asks for an auditor or operator token and keeps it only in that tab.

## Content minimization

Prompt and completion text never reaches the ledger. Before an event is
signed, every `gen_ai.*` attribute outside a metadata allowlist (operation,
provider, model, token usage, tool name, ids) is replaced by
`hmac-sha256:<hex>`, keyed by `privacy.key`. Equal content gives an equal digest
on one node, so repeats stay detectable; digests do not correlate across nodes.
Unknown `gen_ai.*` attributes are digested by default. See `agentdr/privacy.py`.

## Verify the ledger

```bash
agentdr verify-ledger   # exits non-zero and names the first broken seq if tampered
```

## Rollout

Start in `shadow`. Detections are written to the ledger but nothing acts. Turn
on `enforce` per consequence class only after the shadow record shows the
false-positive rate is acceptable — the same posture as the orchestrator hooks.

## Infra (integrated)

Reuses the suite's service stack: Postgres (trace store at volume), Memgraph
(graph), Qdrant (baselines), Ollama (local judge), n8n (response playbooks).
