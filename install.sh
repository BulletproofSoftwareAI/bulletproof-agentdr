#!/bin/sh
# AgentDR one-command install: sh install.sh
#
# Writes compose.yaml into $AGENTDR_HOME (default ~/agentdr), verifies the image's
# signature when cosign is installed, pulls the image, initializes the node once
# (the first collector and operator tokens are printed ONCE, here), starts it and
# waits until GET /health answers. Re-running it upgrades in place and keeps the
# data volume. Needs Docker with the compose plugin.
set -eu

VERSION=0.3.0
IMAGE=ghcr.io/bulletproofsoftwareai/bulletproof-agentdr:$VERSION
IDENTITY='^https://github.com/BulletproofSoftwareAI/bulletproof-agentdr/\.github/workflows/release\.yml@refs/tags/v'
ISSUER=https://token.actions.githubusercontent.com
HOME_DIR=${AGENTDR_HOME:-$HOME/agentdr}
PORT=${AGENTDR_PORT:-8701}

die() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }
command -v docker >/dev/null 2>&1 || die "docker is not installed"
docker compose version >/dev/null 2>&1 || die "the docker compose plugin is not installed"

mkdir -p "$HOME_DIR"
cd "$HOME_DIR"
cat > compose.yaml <<'COMPOSE'
# AgentDR, standalone. `sh install.sh` writes this file and runs it; or by hand:
#   docker compose run --rm agentdr init node   # once: keys, ledger, first tokens (printed once)
#   docker compose up -d                        # console: http://127.0.0.1:8701/console
# Optional settings go in a .env file beside this one (see docs/OPERATIONS.md):
#   AGENTDR_JUDGE_URL, AGENTDR_BROKER_URL / _TOKEN, AGENTDR_ROUTER_URL / _TOKEN, ...
# AgentDR runs alone: with none of them set it ingests over its own API only.
name: agentdr
services:
  agentdr:
    image: ghcr.io/bulletproofsoftwareai/bulletproof-agentdr:${AGENTDR_VERSION:-0.3.0}
    restart: unless-stopped
    ports:
      - "127.0.0.1:${AGENTDR_PORT:-8701}:8701"
    volumes:
      - agentdr-data:/data
    environment:
      AGENTDR_JUDGE_URL: ${AGENTDR_JUDGE_URL:-}
      AGENTDR_JUDGE_MODEL: ${AGENTDR_JUDGE_MODEL:-llama3.2}
      AGENTDR_BROKER_URL: ${AGENTDR_BROKER_URL:-}
      AGENTDR_BROKER_TOKEN: ${AGENTDR_BROKER_TOKEN:-}
      AGENTDR_ROUTER_URL: ${AGENTDR_ROUTER_URL:-}
      AGENTDR_ROUTER_TOKEN: ${AGENTDR_ROUTER_TOKEN:-}
      AGENTDR_ALERT_THRESHOLD: ${AGENTDR_ALERT_THRESHOLD:-high}
      AGENTDR_ALERT_WEBHOOK: ${AGENTDR_ALERT_WEBHOOK:-}
      AGENTDR_ALERT_WEBHOOK_TOKEN: ${AGENTDR_ALERT_WEBHOOK_TOKEN:-}
    read_only: true
    tmpfs:
      - /tmp
    cap_drop: [ALL]
    security_opt:
      - no-new-privileges:true
volumes:
  agentdr-data:
COMPOSE
export AGENTDR_VERSION="$VERSION" AGENTDR_PORT="$PORT"

if [ "${AGENTDR_SKIP_VERIFY:-}" = 1 ]; then
  printf 'AGENTDR_SKIP_VERIFY=1: not checking the image signature.\n'
elif command -v cosign >/dev/null 2>&1; then
  printf 'Verifying the image signature with cosign...\n'
  cosign verify --certificate-identity-regexp "$IDENTITY" --certificate-oidc-issuer "$ISSUER" "$IMAGE" >/dev/null \
    || die "signature check failed for $IMAGE; not installing"
  printf 'Signature OK: built by the bulletproof-agentdr release workflow.\n'
else
  printf 'cosign not found: skipping the signature check. To check it yourself:\n'
  printf "  cosign verify --certificate-identity-regexp '%s' --certificate-oidc-issuer %s %s\n" "$IDENTITY" "$ISSUER" "$IMAGE"
fi

[ "${AGENTDR_NO_PULL:-}" = 1 ] || docker compose pull --quiet
if docker compose run --rm --no-deps --entrypoint sh agentdr -c 'test -f /data/node.key'; then
  printf 'Existing node found: keeping its keys, tokens and ledger.\n'
else
  printf '\nFirst start. These tokens are shown ONCE; store them now.\n'
  docker compose run --rm --no-deps agentdr init node
fi
docker compose up -d

i=0
until curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; do
  i=$((i + 1))
  [ "$i" -lt 60 ] || die "AgentDR did not answer on port $PORT within 60 s; see: docker compose -f $HOME_DIR/compose.yaml logs"
  sleep 1
done
printf '\nAgentDR %s is running.\n' "$VERSION"
printf '  Console: http://127.0.0.1:%s/console (sign in with the operator token)\n' "$PORT"
printf '  Health:  curl -s http://127.0.0.1:%s/health\n' "$PORT"
printf '  Files:   %s (optional settings go in a .env file there)\n' "$HOME_DIR"
