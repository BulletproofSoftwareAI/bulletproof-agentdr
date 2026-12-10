# Security — accepted risk

Known limits of the Phase-0 scaffold, to close before production.

- **Single node key, local file.** Fine per node; federation and key rotation
  come with `bulletproof-core`. The same holds for `privacy.key`: rotating it
  breaks digest equality with records written before the rotation.
- **Token changes need a restart.** `tokens.yaml` is read at startup; there is
  no revocation endpoint yet. Remove the entry and restart to revoke.
- **SQLite triggers are a second line, not the first.** The hash chain is what
  makes tampering *detectable*; the triggers only make casual edits fail.
- **The detector is attack surface.** The LLM-judge tier (Phase 1) is itself
  injectable and over-triggers on security vocabulary — run it shadow, judge
  only high-consequence steps, and keep a human on ambiguous calls. It sees
  digests, not content, unless a later phase adds a deliberate, audited path.
- **The ledger self-reports its emitter.** Trust comes from signing at the
  runtime wrapper; an agent must never be the emitter of its own records. An
  `ingest` token proves the caller is a configured collector, not that the
  event it sends is true.
- **Minimization covers `gen_ai.*` only.** Other free-form attributes are not
  carried into the ledger today; any future pass-through must go through
  `agentdr.privacy` first. The typed identity fields (`agent_id`, `principal`,
  `token_id`, `scope`) and `tool` are kept verbatim because identity-bound
  containment needs them — a `principal` may be a person's identifier.

## Closed

- ~~Ingest is unauthenticated.~~ Bearer-token auth with roles (`ingest`,
  `auditor`, `operator`), hashes only, fail-closed without a tokens file —
  `agentdr/auth.py`, `tests/test_auth.py`.
- ~~No PII minimization.~~ Content-bearing `gen_ai.*` attributes are replaced
  by keyed HMAC-SHA256 digests before signing — `agentdr/privacy.py`,
  `tests/test_privacy.py` (asserts plaintext is absent from the ledger file).
