"""Proto `bulletproof-core`.

These modules are the shared contract and SDK primitives, vendored here so
AgentXDR runs standalone today. They are lifted from `bulletproof-authz-broker`
(canonical, ids, crypto, ledger) and are destined to move into a shared
`bulletproof-core` package that both the broker and AgentXDR depend on.

Contract layer (strict semver when extracted): `canonical`, `wire`, the ledger
record format. SDK layer (looser): `crypto`, `ledger`, `ids`.
"""
