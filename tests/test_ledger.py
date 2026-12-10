from agentdr._core.crypto import SigningKey
from agentdr._core.ledger import Ledger


def test_append_and_verify_intact(tmp_path):
    key = SigningKey.generate()
    ledger = Ledger(tmp_path / "l.db", key)
    for i in range(5):
        ledger.append("agent_event", {"n": i, "trace": "trc_x"})
    assert ledger.verify(key.public_hex()) is None


def test_tamper_is_detected(tmp_path):
    key = SigningKey.generate()
    path = tmp_path / "l.db"
    ledger = Ledger(path, key)
    r = ledger.append("agent_event", {"n": 1})
    ledger.append("agent_event", {"n": 2})

    # Tamper directly in SQLite, bypassing the append-only triggers.
    import sqlite3
    raw = sqlite3.connect(str(path))
    raw.execute("DROP TRIGGER records_no_update")
    raw.execute("UPDATE records SET body = replace(body, '\"n\":1', '\"n\":999') WHERE seq = 1")
    raw.commit()
    raw.close()

    assert ledger.verify(key.public_hex()) == 1
