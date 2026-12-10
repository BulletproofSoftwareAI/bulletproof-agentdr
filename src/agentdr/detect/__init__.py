"""Detect: the tiered detection engine.

Tier 1 deterministic policy (cheap, inline), Tier 2 behavioral baseline, Tier 3
LLM judge (local, via Ollama). Shadow-by-default and fail-open, matching the
orchestrator hooks: detections generate measurements before they generate
verdicts. Phase 1 fills the baseline and judge tiers; Phase 0 ships the
deterministic seeds below.
"""

from .engine import Detection, Engine  # noqa: F401
