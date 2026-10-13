#!/usr/bin/env bash
# Report whether the shared Defold MCP server is up. Exit 0 = running and healthy, 3 = not running, 1 = problem.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

echo "project    $PROJECT_ROOT"
echo "defold     $DEFOLD_VERSION (tools/defold-version.json)"
echo "endpoint   $MCP_URL"

if ! is_ours; then
  if [[ -n "$(port_listener)" ]]; then
    echo "state      port $PORT is in use by something that is not defold-mcp" >&2
    exit 1
  fi
  echo "state      stopped  (start with tools/defold-mcp/start.sh)"
  exit 3
fi

pid="$(read_pid)"
[[ -n "$pid" ]] && pid_alive "$pid" || pid="$(listener_pid)"
echo "state      running  pid ${pid:-unknown}"
echo "health     $(health_json)"
echo "log        $LOG_FILE"

# The endpoint must never be reachable beyond loopback.
bad="$(port_listener | awk '{print $4}' | grep -v "^$HOST:$PORT\$" || true)"
if [[ -n "$bad" ]]; then
  echo "binding    NOT loopback-only: $bad" >&2
  exit 1
fi
echo "binding    $HOST:$PORT only"
