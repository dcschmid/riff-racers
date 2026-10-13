#!/usr/bin/env bash
# Shared helpers for tools/defold-mcp/*.sh (sourced, never executed).
#
# These scripts only MANAGE a machine-local defold-mcp install
# (https://github.com/Fulviuus/defold-mcp); the MCP implementation, node_modules and
# the Defold toolchain cache all live outside this repository. See docs/defold-mcp.md.

DM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"

die()  { echo "defold-mcp: $*" >&2; exit 1; }
warn() { echo "defold-mcp: warning: $*" >&2; }

# --- Repository root: nearest ancestor of this script containing game.project -------------
PROJECT_ROOT="$DM_DIR"
while [[ ! -f "$PROJECT_ROOT/game.project" ]]; do
  [[ "$PROJECT_ROOT" != "/" ]] || die "no game.project found above $DM_DIR"
  PROJECT_ROOT="$(dirname -- "$PROJECT_ROOT")"
done

# --- Settings (environment overrides in parentheses) -------------------------------------
HOST="127.0.0.1"                                                  # loopback only, deliberately not configurable
PORT="${DEFOLD_MCP_PORT:-9810}"
[[ "$PORT" =~ ^[0-9]+$ && "$PORT" -ge 1024 && "$PORT" -le 65535 ]] || die "DEFOLD_MCP_PORT must be 1024..65535 (got '$PORT')"
MCP_HOME="${DEFOLD_MCP_HOME:-$HOME/.local/share/defold-mcp}"      # git clone of defold-mcp
MCP_ENTRY="$MCP_HOME/dist/index.js"
CACHE_DIR="${DEFOLD_MCP_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/defold-mcp}"   # bob.jar, dmengine, API docs
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/defold-mcp"      # pid file + server log
PID_FILE="$STATE_DIR/server-$PORT.pid"
LOG_FILE="$STATE_DIR/server-$PORT.log"
MCP_URL="http://$HOST:$PORT/mcp"
HEALTH_URL="http://$HOST:$PORT/health"

# --- Defold pin: tools/defold-version.json is the single source of truth -----------------
PIN_FILE="$PROJECT_ROOT/tools/defold-version.json"
[[ -f "$PIN_FILE" ]] || die "missing $PIN_FILE"
{ read -r DEFOLD_VERSION; read -r DEFOLD_SHA1; read -r DEFOLD_BOB_SHA256; } < <(python3 - "$PIN_FILE" <<'PY'
import json, sys
pin = json.load(open(sys.argv[1]))
print(pin["version"]); print(pin["sha1"]); print(pin.get("bob_sha256", ""))
PY
)

# --- Resolvers ----------------------------------------------------------------------------
resolve_node() {                                   # sets NODE, NODE_VERSION (needs >= 18)
  NODE="${DEFOLD_MCP_NODE:-$(command -v node || true)}"
  if [[ -z "$NODE" ]]; then                        # non-interactive shells (systemd, cron) may lack nvm on PATH
    NODE="$(compgen -G "$HOME/.nvm/versions/node/v*/bin/node" | sort -V | tail -n 1 || true)"
  fi
  [[ -n "$NODE" && -x "$NODE" ]] || die "node not found (need >= 18); set DEFOLD_MCP_NODE=/path/to/node"
  NODE_VERSION="$("$NODE" --version)"
  [[ "${NODE_VERSION#v}" =~ ^([0-9]+) && "${BASH_REMATCH[1]}" -ge 18 ]] || die "node $NODE_VERSION at $NODE is too old (need >= 18)"
}

resolve_java() {                                   # sets JAVA_HOME_RESOLVED, JAVA_VERSION, JAVA_MAJOR (needs >= 17)
  local home="${JAVA_HOME:-}" java
  if [[ -z "$home" || ! -x "$home/bin/java" ]]; then
    [[ -z "$home" ]] || warn "JAVA_HOME=$home has no bin/java; deriving it from PATH instead"
    java="$(command -v java || true)"
    [[ -n "$java" ]] || die "java not found (need a JDK >= 17; this repo documents Java 25)"
    java="$(readlink -f -- "$java")"
    home="$(dirname -- "$(dirname -- "$java")")"
  fi
  [[ -x "$home/bin/java" ]] || die "cannot locate a JDK (tried $home)"
  JAVA_HOME_RESOLVED="$home"
  JAVA_VERSION="$("$home/bin/java" -version 2>&1 | sed -n 's/.*version "\([^"]*\)".*/\1/p' | head -n 1)"
  JAVA_MAJOR="${JAVA_VERSION%%.*}"
  [[ "$JAVA_MAJOR" =~ ^[0-9]+$ && "$JAVA_MAJOR" -ge 17 ]] || die "Java '$JAVA_VERSION' at $home is too old (need >= 17; repo documents 25)"
}

require_install() {
  [[ -f "$MCP_ENTRY" ]] || die "defold-mcp is not built at $MCP_ENTRY. Install: see docs/defold-mcp.md (git clone, npm ci --ignore-scripts, npm run build)"
}

# --- Server state -------------------------------------------------------------------------
health_json()   { curl -fsS --max-time 3 "$HEALTH_URL" 2>/dev/null; }
is_ours()       { health_json | grep -q '"name":"defold-mcp-server"'; }
port_listener() { ss -H -ltn "sport = :$PORT" 2>/dev/null; }
pid_alive()     { [[ -n "${1:-}" ]] && kill -0 "$1" 2>/dev/null; }
pid_is_server() {                                  # the pid is a node process running OUR defold-mcp entry point
  [[ -r "/proc/${1:-0}/cmdline" ]] && tr '\0' ' ' < "/proc/$1/cmdline" | grep -qF -- "$MCP_ENTRY"
}
read_pid() { [[ -f "$PID_FILE" ]] && tr -dc '0-9' < "$PID_FILE" || true; }
listener_pid() { ss -H -ltnp "sport = :$PORT" 2>/dev/null | sed -n 's/.*pid=\([0-9]*\).*/\1/p' | head -n 1; }
