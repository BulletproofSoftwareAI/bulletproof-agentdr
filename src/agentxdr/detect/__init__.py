"""Detect: the tiered detection engine.

Tier 1 deterministic policy (cheap, inline), Tier 2 session correlation and
behavioral thresholds, Tier 3 local LLM judge (Ollama), risk-triggered.
Shadow-by-default and fail-open, matching the orchestrator hooks: detections
generate measurements before they generate verdicts. Detection content lives in
the versioned ``catalog.yaml``.
"""

from .catalog import Catalog, CatalogError  # noqa: F401
from .engine import Detection, Engine, Evaluation, detection_dict  # noqa: F401
from .judge import Judge, Objectives, Verdict  # noqa: F401
