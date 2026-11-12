#!/usr/bin/env python3
"""Run one code file through the real MCP for Blender server (stdio, same way clients start it) against a test instance port.
  uv run --python 3.12 --with "mcp>=1.26,<2" python mcp_exec.py --server 2.2.0 --port 9877 CODE.py [--safe-mode 0|1]
Prints the tool's text result. Used to test skill snippets under Safe Mode before they are documented."""
import argparse, asyncio, os
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ap = argparse.ArgumentParser(); ap.add_argument("code"); ap.add_argument("--server", default="2.2.0"); ap.add_argument("--port", default="9877"); ap.add_argument("--safe-mode", default="1")
a = ap.parse_args()
async def main():
    env = {"BLENDER_HOST": "127.0.0.1", "BLENDER_PORT": a.port, "BLENDER_MCP_SAFE_MODE": a.safe_mode, "DISABLE_TELEMETRY": "true", "PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}
    async with stdio_client(StdioServerParameters(command=os.path.expanduser("~/.local/bin/uvx"), args=[f"mcp-for-blender@{a.server}"], env=env)) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            res = await s.call_tool("execute_blender_code", {"code": open(a.code).read(), "user_prompt": "skill snippet test"})
            print(("ERROR " if res.isError else "OK ") + "\n".join(c.text for c in res.content if getattr(c, "type", "") == "text"))
asyncio.run(main())
