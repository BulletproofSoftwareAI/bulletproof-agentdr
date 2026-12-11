import re
from pathlib import Path

from fastapi.testclient import TestClient

from agentxdr.config import Config
from agentxdr.server import build_app

CONSOLE = Path(__file__).resolve().parents[1] / "src" / "agentxdr" / "console"


def _client(tmp_path):
    cfg = Config(data_dir=tmp_path / "n", mode="shadow", broker_url=None, broker_token=None)
    return TestClient(build_app(cfg))


def test_console_and_assets_served_with_strict_csp(tmp_path):
    c = _client(tmp_path)
    for path, ctype in [("/console", "text/html"), ("/console/app.js", "text/javascript"),
                        ("/console/console.css", "text/css")]:
        r = c.get(path)
        assert r.status_code == 200 and r.headers["content-type"].startswith(ctype)
        csp = r.headers["content-security-policy"]
        assert "script-src 'self'" in csp and "unsafe-inline" not in csp and "frame-ancestors 'none'" in csp
        assert r.headers["x-content-type-options"] == "nosniff"


def test_console_rejects_other_assets(tmp_path):
    c = _client(tmp_path)
    for path in ["/console/index.html", "/console/..%2Fserver.py", "/console/evil.js"]:
        assert c.get(path).status_code == 404


def test_console_has_no_inline_script_or_style():
    html = (CONSOLE / "index.html").read_text()
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "inline <script> would be blocked by the CSP"
    assert "<style" not in html and " style=" not in html and not re.search(r"\son[a-z]+=", html)


def test_console_never_uses_html_sinks():
    js = (CONSOLE / "app.js").read_text()
    for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
        assert sink not in js, sink


def test_console_calls_only_existing_read_endpoints(tmp_path):
    js = (CONSOLE / "app.js").read_text()
    called = {p.split("?")[0] for p in re.findall(r"['`](/(?:v1|health)[^'`$]*)", js)}
    routes = {r.path for r in _client(tmp_path).app.routes}
    assert called and called <= routes, called - routes
    assert not any("ingest" in p for p in called)
