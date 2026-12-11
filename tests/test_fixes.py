import httpx
import pytest
from fastapi.testclient import TestClient

from agentxdr.auth import add_token
from agentxdr.config import Config
from agentxdr.server import build_app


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
