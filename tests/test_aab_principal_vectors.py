"""The broker's `aab-principal-v1` contract vectors, applied to what AgentXDR does with them.

AgentXDR neither signs nor verifies `X-AAB-Principal`: the broker verifies it and
records the outcome as `principal.identity.verified` on each decision, which
AgentXDR then reads from the broker's feed. So the vectors are used here as the
principals a broker decision can carry. A step whose identity did not verify must
never be filed under the agent it names, because anyone can name any agent.

The copy is pinned to the sha256 the broker publishes in
`contracts/aab-principal-v1/SHA256SUMS` (bulletproof-authz-broker 07e41f9). To
update: copy the new `vectors.json` and its `SHA256SUMS` line in the same change.
"""

import hashlib
import json
from pathlib import Path

import httpx
import pytest

from agentxdr.collector.feeds import FeedPuller
from agentxdr.config import Config
from agentxdr.normalizer import from_broker_record
from agentxdr.normalizer.schema import BROKER_BINDING_REASON, BROKER_UNBOUND_DETAILS
from agentxdr.server import Plane

FIXTURES = Path(__file__).parent / "fixtures" / "aab-principal-v1"
PINNED_SHA256 = "64c246b61034fc7a4254ea56e4fab1efcfc90d5de459130f82109b5932819db2"
VECTORS = json.loads((FIXTURES / "vectors.json").read_text())["vectors"]
# The broker refuses these before it records a decision (no principal to record).
NOT_RECORDED = {"missing_header", "malformed_header"}


def broker_decision(seq, principal, verified, reason="ok", verb="read"):
    """A decision record in the broker's shape: the principal minus its proof, plus the outcome."""
    identity = principal["identity"]
    return {"kind": "decision", "seq": seq, "decision_id": f"d{seq}", "ts": f"2026-12-11T00:00:{seq % 60:02d}Z",
            "principal": {"agent_class": principal["agent_class"], "agent_version": principal["agent_version"],
                          "agent_instance": principal["agent_instance"],
                          "identity": {"scheme": identity["scheme"], "subject": identity["subject"],
                                       "verified": verified}},
            "delegation_chain": [], "surface": "a2a", "action": {"capability": "docs", "verb": verb},
            "resource": {"id": "doc:1", "classification": "internal"}, "context": {"amount": None, "tainted": None},
            "decision": "allow" if verified else "deny", "reason": reason if verified else "identity not verified",
            "policy_version": "p1", "mode": "enforce", "pep": "gw"}


def test_vendored_vectors_match_the_pinned_hash():
    data = (FIXTURES / "vectors.json").read_bytes()
    assert hashlib.sha256(data).hexdigest() == PINNED_SHA256
    assert (FIXTURES / "SHA256SUMS").read_text().split() == [PINNED_SHA256, "vectors.json"]
    assert json.loads(data)["contract"] == "aab-principal-v1"
    assert len(VECTORS) == 28


@pytest.mark.parametrize("vector", VECTORS, ids=[v["id"] for v in VECTORS])
def test_a_step_is_filed_under_the_named_agent_only_when_its_identity_verified(vector):
    expect = vector["expect"]
    if vector["principal"] is None:
        assert expect["error"] in NOT_RECORDED
        return
    named = vector["principal"]["agent_instance"]
    event = from_broker_record(broker_decision(1, vector["principal"], verified=expect["valid"]))
    if expect["valid"]:
        assert event.identity.agent_id == named
        assert event.trace_id == f"aab:{named}"
        assert event.fingerprint == f"{vector['principal']['agent_class']}@{vector['principal']['agent_version']}"
    else:
        assert event.identity.agent_id == f"unverified:{named}"
        assert event.trace_id == f"aab:unverified:{named}"
        assert event.fingerprint is None


VALID = next(v for v in VECTORS if v["expect"]["valid"])["principal"]


def binding_deny(seq, principal, detail):
    rec = broker_decision(seq, principal, verified=True)
    rec.update(decision="deny", reason=BROKER_BINDING_REASON, detail=detail)
    return rec


def test_the_binding_strings_are_the_brokers():
    """authz-broker `attribution.BINDING_REASON` / `UNBOUND_DETAILS` (identical in v0.1.0 through main)."""
    assert BROKER_BINDING_REASON == "identity not bound to agent class"
    assert BROKER_UNBOUND_DETAILS == ("agent class is not enrolled in policy",
                                      "verified identity is not bound to this agent class",
                                      "agent card attests a different agent class")


@pytest.mark.parametrize("detail", BROKER_UNBOUND_DETAILS)
def test_a_verified_identity_not_bound_to_its_class_is_not_the_agent_it_names(detail):
    """Anyone can mint a did:key and sign a valid proof naming any agent: verified, but not bound."""
    event = from_broker_record(binding_deny(1, VALID, detail))
    assert event.identity.agent_id == f"unverified:{VALID['agent_instance']}"
    assert event.fingerprint is None


@pytest.mark.parametrize("detail", ["agent version is not pinned in policy",
                                    "agent card attests a different agent version"])
def test_a_bound_identity_denied_only_for_its_version_keeps_its_instance_but_no_fingerprint(detail):
    event = from_broker_record(binding_deny(1, VALID, detail))
    assert event.identity.agent_id == VALID["agent_instance"]
    assert event.fingerprint is None


def test_an_unverified_label_is_never_prefixed_twice():
    p = dict(VALID, agent_instance="unverified:inv-1")
    assert from_broker_record(broker_decision(1, p, verified=False)).identity.agent_id == "unverified:inv-1"


def test_a_record_without_the_verified_flag_keeps_the_named_agent():
    """Older or other emitters that do not say: nothing to go on, so the claim is used as before."""
    valid = next(v for v in VECTORS if v["expect"]["valid"])
    rec = broker_decision(1, valid["principal"], verified=True)
    del rec["principal"]["identity"]["verified"]
    assert from_broker_record(rec).identity.agent_id == valid["principal"]["agent_instance"]


@pytest.mark.parametrize("principal", ["nhi_vector_1", ["nhi_vector_1"], 7])
def test_a_principal_that_is_not_an_object_is_unmappable(principal):
    rec = broker_decision(1, next(v for v in VECTORS if v["expect"]["valid"])["principal"], verified=True)
    rec["principal"] = principal
    with pytest.raises(ValueError):
        from_broker_record(rec)


FORGED = next(v for v in VECTORS if v["expect"].get("error") == "bad_signature")["principal"]


@pytest.mark.parametrize("make", [lambda i: broker_decision(i, FORGED, verified=False),
                                  lambda i: binding_deny(i, VALID, BROKER_UNBOUND_DETAILS[1])],
                         ids=["bad-signature", "unbound-did-key"])
def test_forged_decisions_do_not_land_in_the_named_agents_session(tmp_path, make):
    """Six forged calls naming a real agent: the loop is detected, on the forger's bucket, not the agent."""
    records = [make(i) for i in range(1, 7)]
    named = records[0]["principal"]["agent_instance"]

    def handler(request):
        after = int(request.url.params["after_seq"])
        page = [r for r in records if r["seq"] > after]
        return httpx.Response(200, json={"records": page, "next_after_seq": page[-1]["seq"] if page else after})

    plane = Plane(Config(data_dir=tmp_path / "n", mode="shadow", broker_url=None, broker_token=None))
    puller = FeedPuller(plane.ingest, tmp_path / "feeds.json")
    puller.add_broker(httpx.Client(transport=httpx.MockTransport(handler)), "http://broker.test", "b")
    puller.run_once()
    assert puller.stats()["broker"]["ingested"] == 6

    bodies = [json.loads(r["body"]) for r in plane.ledger]
    agents = {b["payload"]["identity"]["agent_id"] for b in bodies if b["kind"] == "agent_event"}
    assert agents == {f"unverified:{named}"}
    dets = [d for b in bodies if b["kind"] == "detections" for d in b["payload"]["detections"]]
    assert any(d["signal"] == "runaway_loop" for d in dets)
    assert plane.ledger.verify(plane.key.public_hex()) is None
