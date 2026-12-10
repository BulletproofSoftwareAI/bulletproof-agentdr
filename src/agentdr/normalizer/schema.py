"""Map OpenTelemetry GenAI spans and event-router events to AgentEvents.

The OTel GenAI operation name maps to a span kind; the `gen_ai.*` attributes
pass through unchanged on `attrs`. Identity, provenance and consequence are
lifted from the suite's own extension attributes (`bulletproof.*`) when the
emitter sets them, and default conservatively when it does not.
"""

from __future__ import annotations

from typing import Any

from .._core.ids import new_id
from .._core.wire import RouterEvent
from ..models import AgentEvent, Consequence, Identity, Origin, Sensitivity, SinkTrust, SpanKind

# OTel GenAI operation name -> our span kind.
_OTEL_OP_KIND = {
    "chat": SpanKind.llm,
    "text_completion": SpanKind.llm,
    "generate_content": SpanKind.llm,
    "embeddings": SpanKind.retrieval,
    "execute_tool": SpanKind.tool_call,
    "invoke_agent": SpanKind.a2a,
    "create_agent": SpanKind.session,
}


def _identity(attrs: dict[str, Any]) -> Identity:
    return Identity(
        agent_id=str(attrs.get("gen_ai.agent.id") or attrs.get("bulletproof.agent_id") or "unknown"),
        principal=attrs.get("bulletproof.principal"),
        token_id=attrs.get("bulletproof.token_id"),
        scope=attrs.get("bulletproof.scope"),
        delegated_by=attrs.get("bulletproof.delegated_by"),
    )


def _enum_or_none(enum, value):
    try:
        return enum(value) if value is not None else None
    except ValueError:
        return None


def _extensions(attrs: dict[str, Any]) -> dict[str, Any]:
    """The suite's `bulletproof.*` detection fields; unknown values become None."""
    model = attrs.get("gen_ai.response.model") or attrs.get("gen_ai.request.model")
    fingerprint = attrs.get("bulletproof.fingerprint")
    if not fingerprint and model:
        fingerprint = f"{attrs.get('gen_ai.agent.id') or attrs.get('bulletproof.agent_id') or 'unknown'}@{model}"
    return {
        "sink_trust": _enum_or_none(SinkTrust, attrs.get("bulletproof.sink_trust")),
        "data_sensitivity": _enum_or_none(Sensitivity, attrs.get("bulletproof.data_sensitivity")),
        "fingerprint": fingerprint,
    }


def from_otel_span(span: dict[str, Any], emitter: str = "otel") -> AgentEvent:
    """Map one OTel GenAI span (as a dict of name/attributes/context) to an AgentEvent."""
    attrs: dict[str, Any] = dict(span.get("attributes", {}))
    op = attrs.get("gen_ai.operation.name", "")
    kind = _OTEL_OP_KIND.get(op, SpanKind.reason)
    ctx = span.get("context", {})
    return AgentEvent(
        trace_id=str(ctx.get("trace_id") or span.get("trace_id") or new_id("trc")),
        span_id=str(ctx.get("span_id") or span.get("span_id") or new_id("spn")),
        parent_span_id=ctx.get("parent_span_id") or span.get("parent_span_id"),
        ts=str(span.get("start_time") or span.get("timestamp") or ""),
        kind=kind,
        identity=_identity(attrs),
        origin=Origin(attrs.get("bulletproof.origin", "unknown")),
        consequence=Consequence(attrs.get("bulletproof.consequence", "read_only")),
        tool=attrs.get("gen_ai.tool.name"),
        attrs={k: v for k, v in attrs.items() if k.startswith("gen_ai.")},
        emitter=emitter,
        **_extensions(attrs),
    )


def from_router_event(event: RouterEvent) -> AgentEvent:
    """Map a `bulletproof-event-router` event (e.g. from the broker feed) to an AgentEvent."""
    # Router payloads use plain keys (`origin`, `tool`); accept `bulletproof.*`
    # spellings too, with the namespaced key winning when both are present.
    p = {**{f"bulletproof.{k}": v for k, v in event.payload.items()
            if not k.startswith(("bulletproof.", "gen_ai."))}, **event.payload}
    kind_raw = p.get("kind") or p.get("span_kind") or "reason"
    try:
        kind = SpanKind(kind_raw)
    except ValueError:
        kind = SpanKind.reason
    return AgentEvent(
        trace_id=str(event.correlation_id or p.get("trace_id") or new_id("trc")),
        span_id=str(p.get("span_id") or new_id("spn")),
        parent_span_id=p.get("parent_span_id"),
        ts=event.timestamp,
        kind=kind,
        identity=_identity(p),
        origin=Origin(p.get("origin", "unknown")),
        consequence=Consequence(p.get("consequence", "read_only")),
        tool=p.get("tool") or p.get("verb"),
        attrs={k: v for k, v in p.items() if k.startswith("gen_ai.")},
        emitter=event.source,
        **_extensions(p),
    )
