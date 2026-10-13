#!/usr/bin/env bash
# Diagnose the Defold MCP setup for this checkout. Exit 0 = no failures (warnings are advisory), 1 = failures.
#
#   tools/defold-mcp/doctor.sh           # inspect only
#   tools/defold-mcp/doctor.sh --setup   # additionally run defold_setup for the pinned version (downloads bob/dmengine/docs once)
set -uo pipefail
# shellcheck source=lib.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

run_setup=0
case "${1:-}" in "") ;; --setup) run_setup=1 ;; *) die "usage: doctor.sh [--setup]" ;; esac

fails=0; warns=0
ok()   { printf '  ok    %s\n' "$*"; }
note() { printf '  warn  %s\n' "$*"; warns=$((warns + 1)); }
bad()  { printf '  FAIL  %s\n' "$*"; fails=$((fails + 1)); }

echo "== Project"
ok "root $PROJECT_ROOT (game.project present)"
ok "Defold pin $DEFOLD_VERSION sha1 ${DEFOLD_SHA1:0:8} (tools/defold-version.json)"

echo "== Runtimes"
if (resolve_node) 2>/dev/null; then resolve_node; ok "node $NODE_VERSION at $NODE (needs >= 18)"; else bad "node >= 18 not found (set DEFOLD_MCP_NODE)"; fi
if (resolve_java) 2>/dev/null; then
  resolve_java; ok "java $JAVA_VERSION, JAVA_HOME resolves to $JAVA_HOME_RESOLVED (needs >= 17)"
  [[ "$JAVA_MAJOR" -ge 25 ]] || note "repo documents Java 25+; found $JAVA_MAJOR (tools/defold needs it)"
  [[ -n "${JAVA_HOME:-}" ]] || ok "JAVA_HOME is unset in this shell; start.sh exports the resolved value to the server"
else bad "no usable JDK >= 17 (set JAVA_HOME)"; fi

echo "== Installation"
if [[ -f "$MCP_ENTRY" ]]; then
  rev="$(git -C "$MCP_HOME" describe --tags --always --dirty 2>/dev/null || echo unknown)"
  ok "defold-mcp at $MCP_HOME ($rev, commit $(git -C "$MCP_HOME" rev-parse --short=12 HEAD 2>/dev/null || echo ?))"
  [[ "$rev" != *-dirty ]] || note "install has local modifications"
else bad "defold-mcp not built at $MCP_ENTRY (see docs/defold-mcp.md)"; fi
ok "cache $CACHE_DIR, state $STATE_DIR (both outside the repository)"
case "$CACHE_DIR$STATE_DIR$MCP_HOME" in *"$PROJECT_ROOT"*) bad "an MCP directory lies inside the repository" ;; esac

echo "== Toolchain cache (Defold $DEFOLD_VERSION)"
bob="$CACHE_DIR/bob/$DEFOLD_VERSION/bob.jar"
if [[ -f "$bob" ]]; then
  sum="$(sha256sum "$bob" | cut -d' ' -f1)"
  if [[ -z "$DEFOLD_BOB_SHA256" ]]; then note "no bob_sha256 in the pin file; cannot verify bob.jar"
  elif [[ "$sum" == "$DEFOLD_BOB_SHA256" ]]; then ok "bob.jar sha256 matches the repo pin"
  else bad "bob.jar sha256 $sum differs from the pin $DEFOLD_BOB_SHA256"; fi
else note "bob.jar for $DEFOLD_VERSION not cached yet (run: doctor.sh --setup)"; fi
[[ -x "$CACHE_DIR/engine/$DEFOLD_VERSION/x86_64-linux/dmengine" ]] && ok "dmengine $DEFOLD_VERSION cached" || note "dmengine $DEFOLD_VERSION not cached yet (run: doctor.sh --setup)"
[[ -f "$CACHE_DIR/refdoc/$DEFOLD_VERSION/index.json" ]] && ok "API reference $DEFOLD_VERSION cached" || note "API reference $DEFOLD_VERSION not cached yet (run: doctor.sh --setup)"
stable="$(curl -fsS --max-time 8 https://d.defold.com/stable/info.json 2>/dev/null | python3 -c 'import json,sys; print(json.load(sys.stdin)["version"])' 2>/dev/null || true)"
if [[ -z "$stable" ]]; then note "could not read the Defold stable channel (offline?)"
elif [[ "$stable" == "$DEFOLD_VERSION" ]]; then ok "Defold stable channel is $stable = the pin"
else note "Defold stable is now $stable but the pin is $DEFOLD_VERSION: the MCP's tool default 'stable' no longer matches, so ALWAYS pass version=\"$DEFOLD_VERSION\""; fi

echo "== Server"
if is_ours; then
  ok "healthy at $HEALTH_URL: $(health_json)"
  bind="$(port_listener | awk '{print $4}' | grep -v "^$HOST:$PORT\$" || true)"
  [[ -z "$bind" ]] && ok "listening on $HOST:$PORT only" || bad "listening beyond loopback: $bind"
  pid="$(read_pid)"
  if [[ -n "$pid" ]] && pid_alive "$pid" && pid_is_server "$pid"; then
    env_dump="$(tr '\0' '\n' < "/proc/$pid/environ" 2>/dev/null || true)"
    root_env="$(sed -n 's/^DEFOLD_PROJECT_ROOT=//p' <<< "$env_dump")"
    [[ "$root_env" == "$PROJECT_ROOT" ]] && ok "server DEFOLD_PROJECT_ROOT=$root_env" || bad "server DEFOLD_PROJECT_ROOT is '${root_env:-unset}', expected $PROJECT_ROOT"
    ok "server JAVA_HOME=$(sed -n 's/^JAVA_HOME=//p' <<< "$env_dump")"
  else note "no pid file for the running server (started elsewhere); its environment is unverified"; fi
else
  if [[ -n "$(port_listener)" ]]; then bad "port $PORT is occupied by something that is not defold-mcp"
  else note "server not running (tools/defold-mcp/start.sh); skipping live checks"; fi
fi

if is_ours; then
  if [[ "$run_setup" == 1 ]]; then
    echo "== defold_setup (version $DEFOLD_VERSION)"
    "$DM_DIR/call.sh" defold_setup '{}' 2>&1 | sed 's/^/    /' || bad "defold_setup failed"
  fi
  echo "== Server-side doctor (defold_doctor)"
  "$DM_DIR/call.sh" defold_doctor '{}' 2>&1 | sed 's/^/    /' || bad "defold_doctor failed"
fi

echo "== Client configuration (local, git-ignored files)"
python3 - "$PROJECT_ROOT" "$MCP_URL" <<'PY'
import json, pathlib, sys, tomllib
root, url = pathlib.Path(sys.argv[1]), sys.argv[2]
warnings = 0
def report(level, text):
    global warnings
    warnings += level != "ok"
    print(("  ok    " if level == "ok" else "  warn  ") + text)
try:
    entry = json.loads((root / ".mcp.json").read_text())["mcpServers"]["defold"]
    report("ok" if entry.get("url") == url else "warn", "Claude Code .mcp.json: defold -> %s" % entry.get("url"))
except (OSError, KeyError, ValueError):
    report("warn", "Claude Code: no 'defold' server in .mcp.json")
try:
    entry = tomllib.loads((root / ".codex/config.toml").read_text())["mcp_servers"]["defold"]
    report("ok" if entry.get("url") == url else "warn", "Codex .codex/config.toml: defold -> %s" % entry.get("url"))
    report("ok" if entry.get("tool_timeout_sec", 60) >= 600 and entry.get("startup_timeout_sec", 10) >= 30 else "warn",
           "Codex timeouts: startup %ss, tool %ss (want >= 30 / >= 600)" % (entry.get("startup_timeout_sec", "default 10"), entry.get("tool_timeout_sec", "default 60")))
    report("ok" if "defold_clean" in entry.get("disabled_tools", []) else "warn", "Codex disabled_tools: %s (defold_clean must be listed)" % entry.get("disabled_tools", []))
except (OSError, KeyError, ValueError):
    report("warn", "Codex: no [mcp_servers.defold] in .codex/config.toml")
try:
    deny = json.loads((root / ".claude/settings.local.json").read_text())["permissions"]["deny"]
    report("ok" if "mcp__defold__defold_clean" in deny else "warn", "Claude Code deny rules: %s (mcp__defold__defold_clean must be listed)" % deny)
except (OSError, KeyError, ValueError):
    report("warn", "Claude Code: no deny rule for mcp__defold__defold_clean in .claude/settings.local.json")
sys.exit(warnings)                                # the shell adds this to its warning count
PY
warns=$((warns + $?))

echo
echo "Summary: $fails failure(s), $warns warning(s)"
[[ "$fails" -eq 0 ]]
