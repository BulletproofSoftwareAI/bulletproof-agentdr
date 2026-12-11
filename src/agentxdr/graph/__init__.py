"""Graph: session, provenance and delegation correlation.

Standalone: an in-memory graph (``InMemoryGraph``). Integrated: a shared
Memgraph (``graph.memgraph.MemgraphGraph``) when ``AGENTXDR_MEMGRAPH_URI`` is
set, so a multi-agent cascade can be traced across the delegation chain.
"""

from .correlate import Correlator, GraphStore, InMemoryGraph  # noqa: F401
