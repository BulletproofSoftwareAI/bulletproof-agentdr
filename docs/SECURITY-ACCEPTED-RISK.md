# Security — accepted risk

Known limits of the Phase-0 scaffold, to close before production.

- **Ingest is unauthenticated.** `/v1/ingest/*` takes any caller. Add the
  broker's token auth (`auth.py` pattern) before exposing the node.
- **Single node key, local file.** Fine per node; federation and key rotation
  come with `bulletproof-core`.
- **SQLite triggers are a second line, not the first.** The hash chain is what
  makes tampering *detectable*; the triggers only make casual edits fail.
- **The detector is attack surface.** The LLM-judge tier (Phase 1) is itself
  injectable and over-triggers on security vocabulary — run it shadow, judge
  only high-consequence steps, and keep a human on ambiguous calls.
- **The ledger self-reports its emitter.** Trust comes from signing at the
  runtime wrapper; an agent must never be the emitter of its own records.
- **No PII minimization yet.** Adopt the orchestrator's privacy posture (hash,
  never log prompt plaintext) before ingesting real sessions.
