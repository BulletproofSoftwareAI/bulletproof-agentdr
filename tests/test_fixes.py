import httpx
import pytest
from fastapi.testclient import TestClient

from agentdr.auth import add_token
from agentdr.collector.sources import poll_broker_feed
from agentdr.config import Config
from agentdr.server import build_app


def test_broker_poller_uses_after_seq_and_bearer():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"events": [{"category": "agent", "type": "decision", "source": "aab",
                                                     "timestamp": "2026-12-10T00:00:00Z", "payload": {}}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    events = list(poll_broker_feed("http://broker.test", token="t0k", after_seq=42, limit=10, client=client))
    assert len(events) == 1 and events[0].source == "aab"
    q = dict(seen[0].url.params)
    assert q == {"after_seq": "42", "limit": "10"} and "since" not in q
    assert seen[0].headers["authorization"] == "Bearer t0k"


@pytest.fixture
def client(tmp_path):
    cfg = Config(data_dir=tmp_path / "n", mode="shadow", broker_url=None, broker_token=None)
    tok = add_token(cfg.tokens_path, "c", ["ingest"])
    return TestClient(build_app(cfg)), {"Authorization": f"Bearer {tok}"}


@pytest.mark.parametrize("payload", [{"origin": "martians"}, {"consequence": "catastrophic"}])
def test_bad_enum_on_router_is_422(client, payload):
    c, h = client
    body = {"category": "agent", "type": "t", "source": "s", "timestamp": "2026-12-10T00:00:00Z",
            "payload": {"kind": "tool_call", **payload}}
    r = c.post("/v1/ingest/router", json=body, headers=h)
    assert r.status_code == 422 and "martians" not in r.text and "catastrophic" not in r.text


def test_missing_router_field_is_422(client):
    c, h = client
    assert c.post("/v1/ingest/router", json={"category": "agent"}, headers=h).status_code == 422


def test_bad_enum_on_otel_is_422(client):
    c, h = client
    span = {"context": {"trace_id": "t", "span_id": "s"}, "attributes": {"bulletproof.origin": "nope"}}
    assert c.post("/v1/ingest/otel", json=span, headers=h).status_code == 422
