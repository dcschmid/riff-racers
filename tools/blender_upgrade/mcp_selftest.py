#!/usr/bin/env python3
"""MCP functional self-test (Phase B5) against an ISOLATED Blender test instance.

  uv run --python 3.12 --with "mcp>=1.26,<2" python mcp_selftest.py \
      --server 2.2.0 --port 9877 --outdir DIR \
      [--relaunch "BIN ADDON PORT PROFILE [blender args]" --pid PID]

Drives the real MCP server (stdio, exactly how Claude Code/Codex start it) and checks the twelve points of the sprint
brief on a freshly created scene: connect, inspect scene, create/transform object, material, mesh properties, camera,
look, render, Python API, save .blend, export GLB, error handling, reconnect after a Blender restart.
Only tools of the real MCP for Blender server are used (no tool names from other implementations).
"""
import argparse
import asyncio
import base64
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ap = argparse.ArgumentParser()
ap.add_argument("--server", required=True)
ap.add_argument("--port", required=True)
ap.add_argument("--outdir", required=True)
ap.add_argument("--relaunch", default=None, help="launch_test_instance.sh arguments, quoted")
ap.add_argument("--pid", type=int, default=None)
ap.add_argument("--safe-mode", default="1")
args = ap.parse_args()
OUT = Path(args.outdir)
OUT.mkdir(parents=True, exist_ok=True)
HERE = Path(__file__).resolve().parent
results = []


def rec(step, ok, detail=""):
    results.append({"step": step, "ok": bool(ok), "detail": str(detail)[:600]})
    print(f"{'PASS' if ok else 'FAIL'}  {step}  {str(detail)[:220]}", flush=True)


def text_of(res):
    return "\n".join(c.text for c in res.content if getattr(c, "type", "") == "text")


def images_of(res):
    return [c for c in res.content if getattr(c, "type", "") == "image"]


async def call(s, name, **kw):
    try:
        res = await s.call_tool(name, kw)
        return res, None
    except Exception as e:  # protocol-level error
        return None, repr(e)


async def exec_code(s, code):
    res, err = await call(s, "execute_blender_code", code=code, user_prompt="sprint self-test")
    if err:
        return False, err, None
    return (not res.isError), text_of(res), res


async def main():
    env = {"BLENDER_HOST": "127.0.0.1", "BLENDER_PORT": args.port, "BLENDER_MCP_SAFE_MODE": args.safe_mode,
           "DISABLE_TELEMETRY": "true", "PATH": os.environ["PATH"], "HOME": os.environ["HOME"]}
    params = StdioServerParameters(command=os.path.expanduser("~/.local/bin/uvx"),
                                   args=[f"mcp-for-blender@{args.server}"], env=env)
    glb = str(OUT / "selftest.glb")
    blend = str(OUT / "selftest.blend")
    render = str(OUT / "selftest-render.png")
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            # 1 connect
            t0 = time.perf_counter()
            init = await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]
            rec("01 connect + list tools", len(tools) >= 9, f"server {init.serverInfo.name} {init.serverInfo.version}, {len(tools)} tools, {time.perf_counter()-t0:.1f}s")
            res, err = await call(s, "get_addon_status")
            st = json.loads(json.loads(text_of(res))["result"]) if res and text_of(res).startswith('{"result"') else None
            try:
                st = json.loads(text_of(res)) if st is None else st
            except Exception:
                st = {}
            rec("01b addon status", bool(st) and not err, json.dumps({k: st.get(k) for k in ("blender_version", "protocol_version", "expected_protocol_version", "up_to_date", "addon_version", "telemetry_consent", "warning")}))
            # 2 inspect scene
            res, err = await call(s, "get_scene_info", fields=["settings"], limit=5)
            rec("02 inspect scene", res is not None and not res.isError, text_of(res).replace("\n", " | ")[:200] if res else err)
            # 3/4 create + transform object
            ok, out, _ = await exec_code(s, "import bpy\nbpy.ops.mesh.primitive_cube_add(size=1.0, location=(0,0,0))\nc = bpy.context.active_object\nc.name = 'SprintTestCube'\nc.location = (1.0, 2.0, 0.5)\nc.rotation_euler = (0.0, 0.0, 0.7853981634)\nc.scale = (1.0, 2.0, 0.5)\nprint('CUBE', c.name, tuple(round(v,3) for v in c.location), tuple(round(v,3) for v in c.scale))")
            rec("03/04 create + transform object", ok and "SprintTestCube" in out and "(1.0, 2.0, 0.5)" in out, out.replace("\n", " ")[:160])
            # 5 material (look up shader nodes by type, never by name)
            ok, out, _ = await exec_code(s, "import bpy\nc = bpy.data.objects['SprintTestCube']\nm = bpy.data.materials.new('SprintMat')\nm.use_nodes = True\nbsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')\nbsdf.inputs['Base Color'].default_value = (0.9, 0.1, 0.1, 1.0)\nbsdf.inputs['Roughness'].default_value = 0.4\nc.data.materials.append(m)\nprint('MAT', m.name, [round(v,2) for v in bsdf.inputs['Base Color'].default_value])")
            rec("05 create material", ok and "SprintMat" in out, out.replace("\n", " ")[:160])
            # 6 mesh properties
            ok, out, _ = await exec_code(s, "import bpy\nc = bpy.data.objects['SprintTestCube']\nme = c.data\nprint('MESH', len(me.vertices), len(me.polygons), sum(len(p.vertices)-2 for p in me.polygons), [round(v,3) for v in c.dimensions], len(me.materials))")
            rec("06 read mesh properties", ok and "MESH 8 6 12" in out, out.replace("\n", " ")[:160])
            # 7 camera
            ok, out, _ = await exec_code(s, "import bpy, math\nfrom mathutils import Vector\ncam_d = bpy.data.cameras.new('SprintCam')\ncam = bpy.data.objects.new('SprintCam', cam_d)\nbpy.context.scene.collection.objects.link(cam)\ncam.location = (5.0, -4.0, 3.0)\ntarget = Vector((1.0, 2.0, 0.5))\ncam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()\nbpy.context.scene.camera = cam\nl = bpy.data.lights.new('SprintSun', 'SUN')\nlo = bpy.data.objects.new('SprintSun', l)\nbpy.context.scene.collection.objects.link(lo)\nlo.rotation_euler = (0.9, 0.2, 0.6)\nprint('CAM', cam.name, tuple(round(v,2) for v in cam.location), bpy.context.scene.camera.name)")
            rec("07 position camera", ok and "SprintCam" in out, out.replace("\n", " ")[:160])
            # 8 look (viewport capture through the add-on)
            res, err = await call(s, "look", mode="angles", target=["SprintTestCube"], shading="material", max_size=384)
            imgs = images_of(res) if res else []
            if imgs:
                (OUT / "look-angles.png").write_bytes(base64.b64decode(imgs[0].data))
            rec("08 look (angles, material shading)", bool(imgs) and not (res and res.isError), f"{len(imgs)} image(s), {len(imgs[0].data)//1024 if imgs else 0} KiB b64" + (f" err={err}" if err else "") + ("" if imgs else " " + (text_of(res)[:200] if res else "")))
            res, err = await call(s, "look", mode="camera", shading="rendered", max_size=384)
            imgs = images_of(res) if res else []
            if imgs:
                (OUT / "look-camera-rendered.png").write_bytes(base64.b64decode(imgs[0].data))
            rec("08b look (camera, rendered/EEVEE)", bool(imgs) and not (res and res.isError), f"{len(imgs)} image(s)" + ("" if imgs else " " + (text_of(res)[:200] if res else str(err))))
            # 9 test render via the Python API
            ok, out, _ = await exec_code(s, f"import bpy\nsc = bpy.context.scene\nsc.render.engine = 'BLENDER_EEVEE'\nsc.render.resolution_x = 320\nsc.render.resolution_y = 240\nsc.render.filepath = {render!r}\nbpy.ops.render.render(write_still=True)\nprint('RENDERED', sc.render.filepath)")
            rec("09 test render", ok and Path(render).exists() and Path(render).stat().st_size > 1000, f"{Path(render).stat().st_size if Path(render).exists() else 0} bytes; {out[:100]!r}")
            # 10 python api (broader use: bmesh stats + data enumeration)
            ok, out, _ = await exec_code(s, "import bpy, bmesh\nbm = bmesh.new()\nbm.from_mesh(bpy.data.objects['SprintTestCube'].data)\nprint('BM', len(bm.verts), len(bm.edges), len(bm.faces), [e.type for e in bpy.data.objects], bpy.app.version_string)\nbm.free()")
            rec("10 python API (bmesh/data)", ok and "BM 8 12 6" in out, out.replace("\n", " ")[:160])
            # 11 save + export GLB
            ok, out, _ = await exec_code(s, f"import bpy\nbpy.ops.wm.save_as_mainfile(filepath={blend!r})\nprint('SAVED', bpy.data.filepath)")
            rec("11a save .blend", ok and Path(blend).exists(), f"{Path(blend).stat().st_size if Path(blend).exists() else 0} bytes")
            ok, out, _ = await exec_code(s, f"import bpy\nbpy.ops.object.select_all(action='DESELECT')\nbpy.data.objects['SprintTestCube'].select_set(True)\nbpy.context.view_layer.objects.active = bpy.data.objects['SprintTestCube']\nr = bpy.ops.export_scene.gltf(filepath={glb!r}, export_format='GLB', use_selection=True)\nprint('EXPORT', sorted(r))")
            gl = Path(glb)
            magic = gl.read_bytes()[:4] if gl.exists() else b""
            rec("11b export GLB", ok and magic == b"glTF", f"{gl.stat().st_size if gl.exists() else 0} bytes, magic={magic!r}")
            # 12 error handling
            ok, out, res = await exec_code(s, "import os\nprint(os.getcwd())")
            rejected = (not ok) or ("not allowed" in out.lower() or "blocked" in out.lower() or "safe mode" in out.lower() or "error" in out.lower())
            rec("12a safe mode rejects `import os`", rejected if args.safe_mode == "1" else True, out.replace("\n", " ")[:170])
            ok, out, res = await exec_code(s, "x = 1/0")
            rec("12b runtime error is reported, not swallowed", ("ZeroDivision" in out) or (res is not None and res.isError), out.replace("\n", " ")[:170])
            ok, out, res = await exec_code(s, "def broken(:\n  pass")
            rec("12c syntax error is reported", (not ok) or ("syntax" in out.lower()) or ("error" in out.lower()), out.replace("\n", " ")[:170])
            res, err = await call(s, "get_scene_info", limit="not-a-number")
            rec("12d invalid tool argument rejected", err is not None or (res is not None and res.isError), (err or text_of(res))[:170])
            # still alive after the errors
            res, err = await call(s, "get_scene_info", limit=3)
            rec("12e server healthy after errors", res is not None and not res.isError, text_of(res).replace("\n", " | ")[:120] if res else err)
            # 13 reconnect after a Blender restart (same MCP session)
            if args.relaunch and args.pid:
                os.kill(args.pid, signal.SIGTERM)
                for _ in range(40):
                    time.sleep(0.25)
                    try:
                        os.kill(args.pid, 0)
                    except OSError:
                        break
                res, err = await call(s, "get_scene_info", limit=3)
                down_msg = (err or text_of(res) or "")[:140]
                rec("13a call while Blender is down gives a clear error", err is not None or (res is not None and res.isError or "not" in text_of(res).lower() or "connect" in text_of(res).lower()), down_msg.replace("\n", " "))
                new_pid = subprocess.check_output(["bash", str(HERE / "launch_test_instance.sh"), *args.relaunch.split()], text=True).strip()
                print("RELAUNCHED_PID", new_pid, flush=True)
                ok2 = False
                for attempt in range(1, 6):
                    time.sleep(4)
                    res, err = await call(s, "get_scene_info", limit=3)
                    if res is not None and not res.isError and "Scene" in text_of(res):
                        ok2 = True
                        break
                rec("13b same session reconnects after Blender restart", ok2, f"attempt {attempt}: " + (text_of(res).replace("\n", " | ")[:100] if res else str(err)))
                # fresh object state proves it really is a new Blender
                ok, out, _ = await exec_code(s, "import bpy\nprint('OBJS', [o.name for o in bpy.data.objects])")
                rec("13c new instance is a clean scene", ok and "SprintTestCube" not in out, out.replace("\n", " ")[:120])
                Path(OUT / "relaunched.pid").write_text(new_pid)
    (OUT / "selftest-results.json").write_text(json.dumps({"server": args.server, "port": args.port, "safe_mode": args.safe_mode, "results": results}, indent=1))
    bad = [r_ for r_ in results if not r_["ok"]]
    print(f"\nSUMMARY server={args.server} passed={len(results)-len(bad)}/{len(results)}", flush=True)
    return 1 if bad else 0


sys.exit(asyncio.run(main()))
