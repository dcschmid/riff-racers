import asyncio, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ver, port = sys.argv[1], sys.argv[2]
async def main():
    env = {"BLENDER_HOST": "127.0.0.1", "BLENDER_PORT": port, "BLENDER_MCP_SAFE_MODE": "1", "DISABLE_TELEMETRY": "true",
           "PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}
    params = StdioServerParameters(command=os.path.expanduser("~/.local/bin/uvx"), args=[f"mcp-for-blender@{ver}"], env=env)
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            init = await s.initialize()
            print("SERVER", init.serverInfo.name, init.serverInfo.version, "proto", init.protocolVersion)
            tools = await s.list_tools()
            for t in tools.tools:
                props = t.inputSchema.get("properties", {})
                print("TOOL", t.name, "|", ", ".join(f"{k}:{v.get('type', v.get('anyOf', '?'))}" for k, v in props.items())[:400])
            lk = next(t for t in tools.tools if t.name == "look")
            print("LOOK_DESC", (lk.description or "")[:1500])
asyncio.run(main())
