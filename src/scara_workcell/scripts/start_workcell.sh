#!/usr/bin/env bash
set -euo pipefail

# Gazebo GUI and server are intentionally launched separately on this laptop.
export GZ_PARTITION="${GZ_PARTITION:-scara_test}"
export GZ_IP="${GZ_IP:-127.0.0.1}"
WORLD="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/worlds/scara_workcell.sdf"
LOG="${HOME}/scara-workcell-server.log"

if pgrep -af '^gz sim -s' >/dev/null; then
  echo 'An existing Gazebo server is running. Close it before starting this workcell.' >&2
  pgrep -af '^gz sim -s' >&2
  exit 1
fi

printf 'Starting Gazebo server: %s\n' "$WORLD"
gz sim -s -r -v 4 "$WORLD" >"$LOG" 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT INT TERM

READY=0
for _ in $(seq 1 30); do
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    echo "Server stopped unexpectedly. Check $LOG" >&2
    tail -n 50 "$LOG" >&2 || true
    exit 1
  fi
  if gz service -l 2>/dev/null | grep -Fxq '/world/scara_workcell/create'; then
    READY=1
    break
  fi
  sleep 1
done
if [[ "$READY" -ne 1 ]]; then
  echo "World services were not advertised. Check $LOG" >&2
  exit 1
fi

echo 'Gazebo world ready. Opening GUI with NVIDIA offload.'
QT_QPA_PLATFORM=xcb \
__NV_PRIME_RENDER_OFFLOAD=1 \
__GLX_VENDOR_LIBRARY_NAME=nvidia \
gz sim -g -v 4
