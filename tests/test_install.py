"""The standalone install: install.sh, compose.yaml and the Dockerfile agree with the package."""

import re
from pathlib import Path

from agentxdr import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_install_embeds_exactly_the_repo_compose_file():
    script = (ROOT / "install.sh").read_text()
    embedded = script.split("cat > compose.yaml <<'COMPOSE'\n", 1)[1].split("\nCOMPOSE\n", 1)[0] + "\n"
    assert embedded == (ROOT / "compose.yaml").read_text()


def test_install_and_compose_pin_the_package_version():
    assert re.search(r"^VERSION=(\S+)$", (ROOT / "install.sh").read_text(), re.M).group(1) == __version__
    assert f"bulletproof-agentxdr:${{AGENTXDR_VERSION:-{__version__}}}" in (ROOT / "compose.yaml").read_text()


def test_install_verifies_the_release_workflow_identity():
    script = (ROOT / "install.sh").read_text()
    assert "cosign verify --certificate-identity-regexp" in script
    assert "bulletproof-agentxdr/\\.github/workflows/release\\.yml@refs/tags/v" in script
    assert (ROOT / ".github/workflows/release.yml").exists()


def test_compose_publishes_on_loopback_only_and_drops_privileges():
    compose = (ROOT / "compose.yaml").read_text()
    assert '"127.0.0.1:${AGENTXDR_PORT:-8701}:8701"' in compose
    assert "read_only: true" in compose and "cap_drop: [ALL]" in compose and "no-new-privileges:true" in compose


def test_image_base_is_pinned_by_digest_and_runs_unprivileged():
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert re.search(r"^FROM \S+@sha256:[0-9a-f]{64}$", dockerfile, re.M)
    assert re.search(r"^USER 10001:10001$", dockerfile, re.M)
    assert "--require-hashes" in dockerfile
