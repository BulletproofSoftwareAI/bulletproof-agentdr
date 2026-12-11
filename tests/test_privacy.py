import json

import pytest
from fastapi.testclient import TestClient

from agentxdr.auth import add_token
from agentxdr.config import Config
from agentxdr.privacy import DIGEST_PREFIX, ContentHasher
from agentxdr.server import build_app

SECRET_PROMPT = "patient Jane Roe, DOB 1970-01-01, asks about her biopsy"
SECRET_RESULT = "wire 40000 to account 12345678"


@pytest.fixture
def node(tmp_path):
    cfg = Config(data_dir=tmp_path / "node", mode="shadow", broker_url=None, broker_token=None)
    ingest = add_token(cfg.tokens_path, "collector", ["ingest"])
    reader = add_token(cfg.tokens_path, "audit", ["auditor"])
    return cfg, TestClient(build_app(cfg)), {"Authorization": f"Bearer {ingest}"}, {"Authorization": f"Bearer {reader}"}


def _otel_span():
    return {
        "context": {"trace_id": "trc_priv", "span_id": "spn_1"},
        "start_time": "2026-12-10T00:00:00Z",
        "attributes": {
            "gen_ai.operation.name": "chat",
            "gen_ai.request.model": "local-model",
            "gen_ai.usage.input_tokens": 42,
            "gen_ai.input.messages": [{"role": "user", "content": SECRET_PROMPT}],
            "gen_ai.output.messages": [{"role": "assistant", "content": "noted"}],
            "gen_ai.system_instructions": "you are a clinic assistant",
            "gen_ai.tool.call.result": SECRET_RESULT,
            "gen_ai.some_future_content_field": SECRET_PROMPT,
        },
    }


def test_plaintext_never_reaches_the_ledger_file(node):
    cfg, client, ingest, _ = node
    assert client.post("/v1/ingest/otel", json=_otel_span(), headers=ingest).status_code == 200
    router = {
        "category": "agent", "type": "tool_call", "source": "orchestrator",
        "timestamp": "2026-12-10T00:00:01Z", "correlation_id": "trc_priv",
        "payload": {"kind": "tool_call", "tool": "send_email", "consequence": "irreversible",
                    "origin": "tool_content", "gen_ai.tool.call.arguments": SECRET_RESULT},
    }
    assert client.post("/v1/ingest/router", json=router, headers=ingest).status_code == 200
    raw = b"".join(p.read_bytes() for p in cfg.data_dir.glob("ledger.db*"))
    for secret in (SECRET_PROMPT, SECRET_RESULT, "clinic assistant", "Jane Roe", "12345678"):
        assert secret.encode() not in raw, f"plaintext {secret!r} found in the ledger"


def test_metadata_kept_and_content_digested(node):
    _, client, ingest, reader = node
    rid = client.post("/v1/ingest/otel", json=_otel_span(), headers=ingest).json()["record_id"]
    body = client.get(f"/v1/records/{rid}", headers=reader).json()["body"]
    attrs = json.loads(body)["payload"]["attrs"]
    assert attrs["gen_ai.operation.name"] == "chat"
    assert attrs["gen_ai.request.model"] == "local-model"
    assert attrs["gen_ai.usage.input_tokens"] == 42
    for k in ("gen_ai.input.messages", "gen_ai.output.messages", "gen_ai.system_instructions",
              "gen_ai.tool.call.result", "gen_ai.some_future_content_field"):
        assert attrs[k].startswith(DIGEST_PREFIX), k


def test_digest_is_stable_per_node_and_differs_across_nodes(tmp_path):
    a = ContentHasher.load_or_create(tmp_path / "a.key")
    b = ContentHasher.load_or_create(tmp_path / "b.key")
    again = ContentHasher.load_or_create(tmp_path / "a.key")
    assert a.digest(SECRET_PROMPT) == again.digest(SECRET_PROMPT)
    assert a.digest(SECRET_PROMPT) != b.digest(SECRET_PROMPT)
    assert a.digest(SECRET_PROMPT) != a.digest(SECRET_RESULT)
    assert (tmp_path / "a.key").stat().st_mode & 0o777 == 0o600


def test_short_key_rejected():
    with pytest.raises(ValueError):
        ContentHasher(b"short")
