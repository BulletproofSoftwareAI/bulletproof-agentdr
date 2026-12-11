from agentxdr._core.canonical import CanonicalError, canonical_bytes, digest
import pytest


def test_sorted_keys_and_compact():
    assert canonical_bytes({"b": 1, "a": 2}) == b'{"a":2,"b":1}'


def test_floats_rejected():
    with pytest.raises(CanonicalError):
        canonical_bytes({"amount": 1.5})


def test_digest_is_stable():
    assert digest({"a": 1, "b": [1, 2]}) == digest({"b": [1, 2], "a": 1})
    assert digest({"a": 1}).startswith("sha256:")
