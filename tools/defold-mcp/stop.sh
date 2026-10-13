#!/usr/bin/env bash
# Stop the Defold MCP server started by start.sh. The server's SIGTERM handler also stops
# any game it launched. Only processes that verifiably run OUR defold-mcp entry point are signalled.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

pid="$(read_pid)"
if [[ -z "$pid" ]] || ! pid_alive "$pid"; then
  pid=""
  if is_ours; then                                 # running, but not started through this script
    pid="$(listener_pid)"
    [[ -n "$pid" ]] || die "a defold-mcp server answers on port $PORT but its pid is not visible; stop it manually"
  fi
fi

if [[ -z "$pid" ]]; then
  rm -f "$PID_FILE"
  echo "Defold MCP is not running (port $PORT)."
  exit 0
fi
pid_is_server "$pid" || die "pid $pid is not a defold-mcp server process; refusing to signal it (stale $PID_FILE?)"

kill -TERM "$pid"
for _ in $(seq 1 40); do                           # up to 10 s for a clean shutdown
  pid_alive "$pid" || { rm -f "$PID_FILE"; echo "Defold MCP stopped (pid $pid)."; exit 0; }
  sleep 0.25
done
warn "pid $pid ignored SIGTERM for 10 s; sending SIGKILL (a launched game may be orphaned)"
kill -KILL "$pid" 2>/dev/null || true
sleep 0.5
rm -f "$PID_FILE"
pid_alive "$pid" && die "pid $pid is still alive" || echo "Defold MCP killed (pid $pid)."
