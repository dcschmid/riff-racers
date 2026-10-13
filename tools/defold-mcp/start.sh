#!/usr/bin/env bash
# Start the shared Defold MCP server for this checkout: Streamable HTTP on 127.0.0.1 only.
# Claude Code and Codex both connect to the one instance at http://127.0.0.1:9810/mcp.
#
#   tools/defold-mcp/start.sh               # detached; returns once /health answers
#   tools/defold-mcp/start.sh --foreground  # stay attached (systemd, debugging)
#
# Environment: DEFOLD_MCP_PORT (9810), DEFOLD_MCP_HOME, DEFOLD_MCP_CACHE_DIR, DEFOLD_MCP_NODE, JAVA_HOME.
# A game launched through the MCP opens on the DISPLAY this script runs with.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

foreground=0
case "${1:-}" in
  "") ;;
  --foreground) foreground=1 ;;
  *) die "usage: start.sh [--foreground]" ;;
esac

require_install
resolve_node
resolve_java

# Already running? Never start a second instance.
if is_ours; then
  pid="$(read_pid)"
  [[ -n "$pid" ]] && pid_alive "$pid" || pid="$(listener_pid)"
  echo "Defold MCP already running on $MCP_URL (pid ${pid:-unknown}); nothing to do."
  [[ -f "$PID_FILE" ]] || warn "no pid file for this instance; it was started elsewhere, so its project root is unverified"
  exit 0
fi
if [[ -n "$(port_listener)" ]]; then
  die "port $PORT on $HOST is occupied by something that is not defold-mcp:
$(ss -ltnp "sport = :$PORT" 2>/dev/null)
Stop it, or choose another port with DEFOLD_MCP_PORT (then update the client configs)."
fi

umask 077
mkdir -p "$STATE_DIR" "$CACHE_DIR"
if [[ -f "$LOG_FILE" && "$(stat -c %s "$LOG_FILE")" -gt 5242880 ]]; then mv -f "$LOG_FILE" "$LOG_FILE.1"; fi

export DEFOLD_PROJECT_ROOT="$PROJECT_ROOT"
export DEFOLD_MCP_CACHE_DIR="$CACHE_DIR"
export JAVA_HOME="$JAVA_HOME_RESOLVED"
export PATH="$JAVA_HOME/bin:$PATH"
args=("$MCP_ENTRY" --transport http --host "$HOST" --port "$PORT")

if [[ "$foreground" == 1 ]]; then
  echo "Defold MCP (foreground): $MCP_URL  project=$PROJECT_ROOT  node=$NODE_VERSION  java=$JAVA_VERSION" >&2
  exec "$NODE" "${args[@]}"
fi

echo "--- $(date -Is) start: project=$PROJECT_ROOT node=$NODE_VERSION java=$JAVA_VERSION" >> "$LOG_FILE"
setsid "$NODE" "${args[@]}" >> "$LOG_FILE" 2>&1 < /dev/null &
pid=$!
echo "$pid" > "$PID_FILE"

for _ in $(seq 1 60); do                          # up to ~15 s
  if is_ours; then
    echo "Defold MCP started: $MCP_URL (pid $pid)"
    echo "  project   $PROJECT_ROOT"
    echo "  defold    $DEFOLD_VERSION (pinned by tools/defold-version.json; pass version=\"$DEFOLD_VERSION\" to build/run/doc tools)"
    echo "  node      $NODE_VERSION   java $JAVA_VERSION ($JAVA_HOME)"
    echo "  log       $LOG_FILE"
    exit 0
  fi
  pid_alive "$pid" || break
  sleep 0.25
done

rm -f "$PID_FILE"
echo "Defold MCP failed to start. Last log lines:" >&2
tail -n 20 "$LOG_FILE" >&2 || true
exit 1
