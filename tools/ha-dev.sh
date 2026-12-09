#!/usr/bin/env bash
# Starts a local Home Assistant in Docker with this integration mounted, for manual testing.
#
#   tools/ha-dev.sh            # http://localhost:8123 (only reachable from this machine)
#   HA_PORT=8124 HA_IMAGE=ghcr.io/home-assistant/home-assistant:2024.11.0 tools/ha-dev.sh
#
# The HA config (onboarding, users, config entries incl. tokens) is kept in .ha-dev/
# (git ignored) and survives restarts. The integration is mounted read-only from
# custom_components/einskomma5grad: restart HA (or this script) to pick up code changes.
# The script follows the logs while the container runs; Ctrl+C stops the container.
set -euo pipefail

cd "$(dirname "$0")/.."

NAME="${HA_CONTAINER:-ha-1komma5grad-dev}"
IMAGE="${HA_IMAGE:-ghcr.io/home-assistant/home-assistant:stable}"
PORT="${HA_PORT:-8123}"
CONFIG_DIR="$PWD/.ha-dev"
INTEGRATION_DIR="$PWD/custom_components/einskomma5grad"

mkdir -p "$CONFIG_DIR"
if [ ! -f "$CONFIG_DIR/configuration.yaml" ]; then
  cat > "$CONFIG_DIR/configuration.yaml" <<'EOF'
default_config:

logger:
  default: warning
  logs:
    custom_components.einskomma5grad: debug
EOF
fi

# A container left over from an earlier run (e.g. after a crash) would block the name.
if docker container inspect "$NAME" >/dev/null 2>&1; then
  echo "Removing old container $NAME..."
  docker rm -f "$NAME" >/dev/null
fi

CONTAINER_ID=""
LOGS_PID=""
stopping=0
cleanup() {
  [ "$stopping" = 1 ] && return
  stopping=1
  trap - INT TERM EXIT
  echo
  # By id: a newer run may already use the same name.
  if [ -n "$CONTAINER_ID" ]; then
    echo "Stopping $NAME..."
    docker stop -t 30 "$CONTAINER_ID" >/dev/null 2>&1 || true
  fi
  [ -n "$LOGS_PID" ] && kill "$LOGS_PID" 2>/dev/null || true
}
trap 'cleanup; exit 130' INT TERM
trap cleanup EXIT

echo "Starting $IMAGE as $NAME on http://localhost:$PORT (config in $CONFIG_DIR)"
# Bound to loopback: a fresh instance lets the first visitor create the admin account.
CONTAINER_ID=$(docker run -d --rm \
  --name "$NAME" \
  -p "127.0.0.1:$PORT:8123" \
  -e TZ="${TZ:-Europe/Berlin}" \
  -v "$CONFIG_DIR:/config" \
  -v "$INTEGRATION_DIR:/config/custom_components/einskomma5grad:ro" \
  "$IMAGE")

docker logs -f "$CONTAINER_ID" &
LOGS_PID=$!

# Blocks as long as the container runs; Ctrl+C ends it via the trap above.
if ! status=$(docker wait "$CONTAINER_ID" 2>/dev/null); then
  echo "Container $NAME is gone (removed by another run?)."
  exit 1
fi
CONTAINER_ID=""  # stopped already, nothing to clean up
echo "Container $NAME has stopped with status $status."
exit "$status"
