from agentxdr._core.crypto import SigningKey
from agentxdr._core.ledger import Ledger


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


def test_concurrent_reads_and_appends_on_shared_connection(tmp_path):
    # The server reads the ledger from several worker threads at once (the
    # console fires its API calls in parallel); reads must not interleave.
    import threading

    key = SigningKey.generate()
    ledger = Ledger(tmp_path / "l.db", key)
    for i in range(200):
        ledger.append("agent_event", {"n": i})
    errors = []

    def reader():
        try:
            for _ in range(40):
                rows = list(ledger)
                assert [r["seq"] for r in rows] == list(range(1, len(rows) + 1))
                assert ledger.get(rows[-1]["record_id"])["seq"] == rows[-1]["seq"]
        except Exception as err:  # collected and asserted below
            errors.append(repr(err))

    def writer():
        for i in range(50):
            ledger.append("agent_event", {"w": i})

    threads = [threading.Thread(target=reader) for _ in range(12)] + [threading.Thread(target=writer)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert ledger.verify(key.public_hex()) is None
