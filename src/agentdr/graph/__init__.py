"""Graph: session, provenance and delegation correlation.

Standalone: an in-memory session graph. Integrated: shared Memgraph, so a
multi-agent cascade can be traced and attributed across the delegation chain.
Phase 1.
"""

from .correlate import Correlator  # noqa: F401
