#!/usr/bin/env bash
# Call one tool on the running Defold MCP server over its Streamable HTTP endpoint (no MCP client needed).
# Tools that take a `version` argument get the repo pin (tools/defold-version.json) unless you pass one.
#
#   tools/defold-mcp/call.sh --list
#   tools/defold-mcp/call.sh defold_api_search '{"query":"go.animate"}'
#   tools/defold-mcp/call.sh defold_build '{"archive":true}'
#
# Prints the tool's text output; exits 1 if the tool reports an error. DEFOLD_MCP_CALL_TIMEOUT (seconds, default 1800).
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname -- "${BASH_SOURCE[0]}")/lib.sh"

[[ $# -ge 1 && $# -le 2 ]] || die "usage: call.sh <tool|--list> [json-arguments]"
is_ours || die "no defold-mcp server on $MCP_URL (start it with tools/defold-mcp/start.sh)"

DM_URL="$MCP_URL" DM_PIN="$DEFOLD_VERSION" DM_TIMEOUT="${DEFOLD_MCP_CALL_TIMEOUT:-1800}" \
  python3 - "$1" "${2:-{\}}" <<'PY'
import json, os, sys, urllib.request

tool, raw = sys.argv[1], sys.argv[2]
url, pin, timeout = os.environ["DM_URL"], os.environ["DM_PIN"], float(os.environ["DM_TIMEOUT"])

def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    request = urllib.request.Request(url, body, {"Content-Type": "application/json",
                                                 "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_type, text = response.headers.get("Content-Type", ""), response.read().decode()
    if "text/event-stream" in content_type:       # stateless server answers with a single SSE message
        messages = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
        message = messages[-1] if messages else {}
    else:
        message = json.loads(text)
    if "error" in message:
        sys.exit("MCP error: " + json.dumps(message["error"]))
    return message["result"]

tools = {t["name"]: t for t in rpc("tools/list", {})["tools"]}
if tool == "--list":
    for name in sorted(tools):
        print(name)
    sys.exit(0)
if tool not in tools:
    sys.exit("unknown tool '%s'; try --list" % tool)
try:
    arguments = json.loads(raw)
except json.JSONDecodeError as error:
    sys.exit("arguments are not valid JSON: %s" % error)
if "version" in tools[tool].get("inputSchema", {}).get("properties", {}) and "version" not in arguments:
    arguments["version"] = pin
    print("(call.sh: version=%s from tools/defold-version.json)" % pin, file=sys.stderr)

result = rpc("tools/call", {"name": tool, "arguments": arguments})
for item in result.get("content", []):
    if item.get("type") == "text":
        print(item["text"])
    else:
        print("[%s content, %d bytes base64]" % (item.get("type"), len(item.get("data", ""))))
sys.exit(1 if result.get("isError") else 0)
PY
