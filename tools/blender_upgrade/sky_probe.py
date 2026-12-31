#!/usr/bin/env python3
"""Sky texture probe for the Blender 5.3 sprint (FR-1: texture profile for the skybox cubemaps).

  sky_probe.py build   --work DIR --name NAME [--profile]   mini project with the game's REAL sky material/shaders/cubemaps, built by bob
  sky_probe.py shoot   --work DIR --name NAME               17 fixed view directions x 6 cubemaps, lossless window grabs (nested Xwayland)
  sky_probe.py compare --work DIR A B [--report out.json]   per-view pixel metrics + amplified difference sheets

What is rendered is the game's sky pass only (sky.vp/sky.fp, default constants: no weather, no atmosphere, no menu overlay, no post
processing), sampled exactly as in the race: texture(cubemap, ray) with the cubemap's own filtering. Therefore every pixel difference between
two builds is caused by the cubemap data (compression) and by nothing else. Needs: Pillow, numpy, java, Xwayland, xprop, ImageMagick `import`.
Data and engine come from one bob run with the game's desktop.appmanifest (Vulkan + OpenGL), like the game's own build.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
import defold_output  # noqa: E402

BOB = Path(os.environ.get("DEFOLD_BOB", "/home/danielschmid/dev/github/riff-racers/.cache/defold/bob.jar"))
CUBES = ["iron-day", "iron-night", "razorline-dusk", "cathedral-vault", "frostfire-dual", "thunder-storm"]
VIEWS = ([(yaw, 0) for yaw in range(0, 360, 60)] + [(yaw, 35) for yaw in range(30, 360, 60)] + [(yaw, -35) for yaw in (0, 120, 240)]
         + [(0, 90), (0, -90)])
SETTLE = 0.8        # seconds a view is displayed before it is reported; the engine then waits for the grabber's acknowledgement
WIDTH, HEIGHT = 1280, 720

RENDER_SCRIPT_TEMPLATE = r'''
function init(self)
    self.preds = {}
    for i = 0, %(last)d do self.preds[i] = render.predicate({"sky_" .. i}) end
    self.active = 0
    self.shot = 0
    self.marker = render.predicate({"marker"})
    self.view = vmath.matrix4()
    self.fov = math.rad(100)
end
function update(self)
    local w, h = render.get_window_width(), render.get_window_height()
    render.set_viewport(0, 0, w, h)
    render.set_depth_mask(true)
    render.clear({[graphics.BUFFER_TYPE_COLOR0_BIT] = vmath.vector4(0.5, 0, 0.5, 1), [graphics.BUFFER_TYPE_DEPTH_BIT] = 1})
    render.disable_state(graphics.STATE_DEPTH_TEST); render.disable_state(graphics.STATE_CULL_FACE)
    render.disable_state(graphics.STATE_BLEND); render.set_depth_mask(false)
    local proj = vmath.matrix4_perspective(self.fov, w / h, 0.1, 100)
    local c = render.constant_buffer()
    c.sky_inverse_view = vmath.inv(self.view)
    c.sky_inverse_projection = vmath.inv(proj)
    render.draw(self.preds[self.active], {constants = c})
    -- shot counter, 8 bits as 16x16 px black/white cells in the top-left corner: lets the grabber prove which state a grab shows
    for bit = 0, 7 do
        local on = math.floor(self.shot / (2 ^ bit)) %% 2 == 1
        local mc = render.constant_buffer()
        mc.marker_color = on and vmath.vector4(1, 1, 1, 1) or vmath.vector4(0, 0, 0, 1)
        render.set_viewport(bit * 16, h - 16, 16, 16)
        render.draw(self.marker, {constants = mc})
    end
end
function on_message(self, message_id, message)
    if message_id == hash("set_cube") then
        self.active = message.index
    elseif message_id == hash("set_shot") then
        self.shot = message.n
    elseif message_id == hash("set_view") then
        self.view = vmath.matrix4_look_at(vmath.vector3(0, 0, 0), message.dir, message.up)
    end
end
'''

PROBE_SCRIPT_TEMPLATE = r'''
local cubes = %(cubes)s
local views = %(views)s
-- Handshake: the engine holds each view until the grabber has written <probe.ack>.<n>, so grabs can never drift against the views.
function init(self)
    self.ack = sys.get_config_string("probe.ack", "")
    self.ci, self.vi, self.n, self.phase, self.t = 1, 0, 0, "advance", -0.5
end
function update(self, dt)
    self.t = self.t + dt
    if self.phase == "advance" then
        if self.t < 0 then return end
        self.vi = self.vi + 1
        if self.vi > #views then self.vi = 1; self.ci = self.ci + 1 end
        if self.ci > #cubes then print("SKYPROBE_DONE"); sys.exit(0); return end
        self.n = self.n + 1
        msg.post("@render:", "set_cube", {index = self.ci - 1})
        msg.post("@render:", "set_shot", {n = self.n})
        local yaw, pitch = math.rad(views[self.vi][1]), math.rad(views[self.vi][2])
        local dir = vmath.vector3(math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch))
        local up = vmath.vector3(0, 1, 0)
        if views[self.vi][2] >= 89 then up = vmath.vector3(0, 0, -1) elseif views[self.vi][2] <= -89 then up = vmath.vector3(0, 0, 1) end
        msg.post("@render:", "set_view", {dir = dir, up = up})
        self.phase = "settle"; self.t = 0
    elseif self.phase == "settle" then
        if self.t >= %(settle)s then
            print(string.format("SKYSHOT %%d %%d %%s %%d %%d %%d", self.ci, self.vi, cubes[self.ci], views[self.vi][1], views[self.vi][2], self.n))
            self.phase = "wait"; self.t = 0
        end
    elseif self.phase == "wait" then
        local f = io.open(self.ack .. "." .. self.n, "r")
        if f then f:close(); self.phase = "advance"; self.t = 0 end
        if self.t > 60 then print("SKYPROBE_TIMEOUT " .. self.n); sys.exit(3) end
    end
end
'''


def write_project(project, profile, profile_file=None):
    shutil.rmtree(project, ignore_errors=True)
    for d in ("probe", "game/render", "game/ui/showcase", "assets/processed/metal", "input"):
        (project / d).mkdir(parents=True, exist_ok=True)
    (project / "input/game.input_binding").write_text("")          # bob requires the default binding file to exist
    for name in ("sky.vp", "sky.fp", "sky.material", "atmosphere.glsl", "desktop.appmanifest"):
        shutil.copy2(REPO / "game/render" / name, project / "game/render" / name)          # the manifest makes bob emit the Vulkan (SPIR-V) shaders
    shutil.copy2(Path(profile_file) if profile_file else Path(__file__).with_name("skybox.texture_profiles"),
                 project / "game/render/skybox.texture_profiles")   # the profile under test (default: the one in the opt-in patch)
    shutil.copy2(REPO / "game/ui/showcase/menu_sky.glsl", project / "game/ui/showcase/menu_sky.glsl")
    shutil.copy2(REPO / "assets/processed/metal/night-sky.glb", project / "assets/processed/metal/night-sky.glb")
    shutil.copytree(REPO / "assets/processed/metal/skybox", project / "assets/processed/metal/skybox")
    sky_material = (REPO / "game/render/sky.material").read_text()
    assert sky_material.count('tags: "sky"') == 1
    for i, cube in enumerate(CUBES):
        shutil.copy2(REPO / "game/render" / (cube + ".cubemap"), project / "game/render" / (cube + ".cubemap"))
        (project / "probe" / ("sky_%d.material" % i)).write_text(sky_material.replace('tags: "sky"', 'tags: "sky_%d"' % i))
        (project / "probe" / (cube + ".model")).write_text(
            'mesh: "/assets/processed/metal/night-sky.glb"\nmaterials {\n  name: "Surface"\n  material: "/probe/sky_%d.material"\n' % i +
            '  textures {\n    sampler: "iron_night"\n    texture: "/game/render/%s.cubemap"\n  }\n}\n' % cube)
    (project / "probe/marker.vp").write_text("#version 140\nin highp vec4 position;\nvoid main() { gl_Position = vec4(position.xy, 0.5, 1.0); }\n")
    (project / "probe/marker.fp").write_text("#version 140\nuniform marker_fs { mediump vec4 marker_color; };\nout vec4 out_fragColor;\nvoid main() { out_fragColor = vec4(marker_color.rgb, 1.0); }\n")
    (project / "probe/marker.material").write_text('name: "marker"\ntags: "marker"\nvertex_program: "/probe/marker.vp"\nfragment_program: "/probe/marker.fp"\nvertex_space: VERTEX_SPACE_LOCAL\n'
                                                   'fragment_constants { name: "marker_color" type: CONSTANT_TYPE_USER value { x: 1 y: 1 z: 1 w: 1 } }\n')
    (project / "probe/marker.model").write_text('mesh: "/assets/processed/metal/night-sky.glb"\nmaterials {\n  name: "Surface"\n  material: "/probe/marker.material"\n}\n')
    comps = "".join('components {\n  id: "m_%s"\n  component: "/probe/%s.model"\n}\n' % (c.replace("-", "_"), c) for c in CUBES)
    (project / "probe/probe.go").write_text('components {\n  id: "script"\n  component: "/probe/probe.script"\n}\ncomponents {\n  id: "marker"\n  component: "/probe/marker.model"\n}\n' + comps)
    (project / "probe/probe.script").write_text(PROBE_SCRIPT_TEMPLATE % {
        "cubes": "{" + ",".join('"%s"' % c for c in CUBES) + "}",
        "views": "{" + ",".join("{%d,%d}" % v for v in VIEWS) + "}", "settle": SETTLE})
    (project / "probe/main.collection").write_text('name: "main"\ninstances {\n  id: "probe"\n  prototype: "/probe/probe.go"\n}\nscale_along_z: 0\n')
    (project / "probe/probe.render").write_text('script: "/probe/probe.render_script"\n')
    (project / "probe/probe.render_script").write_text(RENDER_SCRIPT_TEMPLATE % {"last": len(CUBES) - 1})
    graphics = "\n[graphics]\ntexture_profiles = /game/render/skybox.texture_profiles\n" if profile else ""
    (project / "game.project").write_text(
        "[project]\ntitle = RIFF RACERS sky probe\nversion = 1.0\n\n[native_extension]\napp_manifest = /game/render/desktop.appmanifest\n\n"
        "[bootstrap]\nmain_collection = /probe/main.collectionc\n"
        "render = /probe/probe.renderc\n\n[display]\nwidth = %d\nheight = %d\nhigh_dpi = 0\nfullscreen = 0\nvsync = 0\n\n"
        "[model]\nmax_count = 16\n\n[sound]\nmax_component_count = 1\n%s" % (WIDTH, HEIGHT, graphics))


def cmd_build(a):
    work = Path(a.work).resolve() / a.name
    work.mkdir(parents=True, exist_ok=True)
    project = work / "project"
    write_project(project, a.profile, a.profile_file)
    t = time.perf_counter()
    args = ["java", "-jar", str(BOB), "--root", str(project), "--platform", "x86_64-linux", "--variant", "debug",
            "--binary-output", str(project / "build/engine"), "--output", "build/out"]
    if a.profile:
        args += ["--texture-compression", "true"]
    r = subprocess.run(args + ["resolve", "build"], cwd=project, capture_output=True, text=True)
    (work / "bob.log").write_text(r.stdout + r.stderr)
    if r.returncode:
        sys.exit("bob failed:\n" + (r.stdout + r.stderr)[-2500:])
    sizes = {p.name: p.stat().st_size for p in (project / "build/out/game/render").glob("*.texturec")}
    report = {"name": a.name, "profile": a.profile, "bob_seconds": round(time.perf_counter() - t, 1), "texturec_bytes": sizes,
              "archive_bytes": defold_output.size(project / "build/out")}
    (work / "build.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


MARKER_BITS, MARKER_CELL = 8, 16


def read_marker(im):
    """Shot number encoded by the 8 black/white corner cells of a grab."""
    value = 0
    for bit in range(MARKER_BITS):
        r, g, b = im.getpixel((bit * MARKER_CELL + MARKER_CELL // 2, MARKER_CELL // 2))
        value |= (1 if (r + g + b) / 3 > 127 else 0) << bit
    return value


def grab(env, path, expected):
    """Lossless grab of the private display's root window (the probe window fills that 1280x720 display; no window manager, no decorations).
    A grab counts only when (1) the corner counter shows the expected shot number, i.e. the frame belongs to this view and is not a stale one,
    and (2) two consecutive grabs are identical. Anything else is retried for ~20 s and then an error, never a silent result."""
    from PIL import Image, ImageChops
    previous, deadline, wrong = None, time.time() + 20, None
    while time.time() < deadline:
        subprocess.run(["import", "-window", "root", str(path)], env=env, check=True, timeout=30)
        im = Image.open(path).convert("RGB")
        if im.size != (WIDTH, HEIGHT) or im.getextrema() == ((0, 0), (0, 0), (0, 0)):
            raise RuntimeError("bad grab %s: size %s extrema %s" % (path, im.size, im.getextrema()))
        seen = read_marker(im)
        if seen == expected % 256:
            if previous is not None and ImageChops.difference(previous, im).getbbox() is None:
                return
            previous = im
        else:
            previous, wrong = None, seen
        time.sleep(0.15)
    raise RuntimeError("no verified frame for shot %d (%s): marker showed %s" % (expected, path.name, wrong))


def cmd_shoot(a):
    work = Path(a.work).resolve() / a.name
    project = work / "project"
    shots = work / "shots"
    shutil.rmtree(shots, ignore_errors=True)
    shots.mkdir(parents=True)
    n = 300 + os.getpid() % 500
    while Path("/tmp/.X11-unix/X%d" % n).exists():
        n += 1
    x = subprocess.Popen(["Xwayland", ":%d" % n, "-geometry", "%dx%d" % (WIDTH, HEIGHT), "-noreset", "-ac"], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if Path("/tmp/.X11-unix/X%d" % n).exists():
            break
        time.sleep(0.1)
    env = {**os.environ, "DISPLAY": ":%d" % n, "ALSOFT_DRIVERS": "null", "DM_SERVICE_PORT": "dynamic"}
    env.pop("WAYLAND_DISPLAY", None)
    log = work / "engine.log"
    engine = project / "build/engine/x86_64-linux/dmengine"
    engine.chmod(0o755)                                  # bob writes the engine without the execute bit
    ack = work / "ack"
    for old in work.glob("ack.*"):
        old.unlink()
    cmd = [str(engine), "--graphics-adapter=vulkan", "--config=resource.profile=1", "--config=probe.ack=" + str(ack), str(project / "build/out/game.projectc")]
    done = 0
    try:
        with log.open("w") as stream:
            proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env, cwd=project, start_new_session=True)
            seen = 0
            t0 = time.time()
            while proc.poll() is None and time.time() - t0 < 600:
                time.sleep(0.1)
                lines = log.read_text(errors="replace").splitlines()
                for line in lines[seen:]:
                    m = re.search(r"SKYSHOT (\d+) (\d+) (\S+) (-?\d+) (-?\d+) (\d+)", line)
                    if m:
                        grab(env, shots / ("%s_v%02d.png" % (m.group(3), int(m.group(2)))), int(m.group(6)))
                        Path("%s.%s" % (ack, m.group(6))).write_text("ok")
                        done += 1
                seen = len(lines)
                if any("SKYPROBE_DONE" in l for l in lines[-5:]):
                    break
            proc.wait(timeout=20)
    finally:
        try:
            os.killpg(proc.pid, 15)
        except (ProcessLookupError, UnboundLocalError):
            pass
        x.terminate()
    text = log.read_text(errors="replace")
    errors = [l for l in text.splitlines() if re.search(r"ERROR|FATAL|Failed|failed|WARNING:(?!INPUT)|SKYPROBE_TIMEOUT", l)][:10]
    device = next((l.split("Vulkan device selected:")[1].strip() for l in text.splitlines() if "Vulkan device selected" in l), None)
    res = [l.split("INFO:RESOURCE:", 1)[1].strip() for l in text.splitlines()
           if "INFO:RESOURCE:" in l and ("cubemap" in l.lower() or "texturec" in l)]
    report = {"name": a.name, "shots": done, "expected": len(CUBES) * len(VIEWS), "errors": errors, "vulkan_device": device, "cubemap_resource_lines": res[:40]}
    (work / "shoot.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ("name", "shots", "expected", "errors", "vulkan_device")}, indent=1))
    return 0 if done == len(CUBES) * len(VIEWS) and not errors else 1


def cmd_compare(a):
    import numpy as np
    from PIL import Image
    work = Path(a.work).resolve()
    out = work / ("compare_%s_vs_%s" % (a.a, a.b))
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    rows = []
    worst = []
    for fa in sorted((work / a.a / "shots").glob("*.png")):
        fb = work / a.b / "shots" / fa.name
        if not fb.exists():
            rows.append({"view": fa.stem, "error": "missing in " + a.b})
            continue
        A = np.asarray(Image.open(fa).convert("RGB"), dtype=np.int16).copy()
        B = np.asarray(Image.open(fb).convert("RGB"), dtype=np.int16).copy()
        A[:MARKER_CELL, :MARKER_BITS * MARKER_CELL] = 0                   # the shot counter differs between runs by design
        B[:MARKER_CELL, :MARKER_BITS * MARKER_CELL] = 0
        d = np.abs(A - B)
        mse = float((d.astype(np.float64) ** 2).mean())
        psnr = 99.0 if mse == 0 else 10 * math.log10(255 * 255 / mse)
        luma = d.max(axis=2)
        row = {"view": fa.stem, "max_diff": int(d.max()), "mean_diff": round(float(d.mean()), 4), "psnr_db": round(psnr, 2),
               "pct_gt1": round(100 * float((luma > 1).mean()), 4), "pct_gt3": round(100 * float((luma > 3).mean()), 4),
               "pct_gt8": round(100 * float((luma > 8).mean()), 4), "pct_gt16": round(100 * float((luma > 16).mean()), 4)}
        rows.append(row)
        worst.append((row["max_diff"], row["pct_gt3"], fa))
    ok = [r for r in rows if "max_diff" in r]
    summary = {"a": a.a, "b": a.b, "views": len(ok), "missing": len(rows) - len(ok), "max_diff": max((r["max_diff"] for r in ok), default=None),
               "mean_diff_avg": round(sum(r["mean_diff"] for r in ok) / max(len(ok), 1), 4), "psnr_min_db": min((r["psnr_db"] for r in ok), default=None),
               "pct_gt3_max": max((r["pct_gt3"] for r in ok), default=None), "pct_gt8_max": max((r["pct_gt8"] for r in ok), default=None),
               "pct_gt16_max": max((r["pct_gt16"] for r in ok), default=None)}
    # amplified difference sheets for the five worst views: A | B | |A-B| x16
    for _, _, fa in sorted(worst, key=lambda w: (-w[0], -w[1]))[:5]:
        A = Image.open(fa).convert("RGB")
        B = Image.open(work / a.b / "shots" / fa.name).convert("RGB")
        diff = np.clip(np.abs(np.asarray(A, dtype=np.int16) - np.asarray(B, dtype=np.int16)) * 16, 0, 255).astype(np.uint8)
        sheet = Image.new("RGB", (A.width * 3 // 2, A.height // 2))
        for i, im in enumerate((A, B, Image.fromarray(diff))):
            sheet.paste(im.resize((A.width // 2, A.height // 2)), (i * A.width // 2, 0))
        sheet.save(out / (fa.stem + "_A_B_diffx16.png"))
    result = {"summary": summary, "views": rows}
    (out / "metrics.json").write_text(json.dumps(result, indent=1))
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(result, indent=1))
    print(json.dumps(summary, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--work", required=True); b.add_argument("--name", required=True); b.add_argument("--profile", action="store_true")
    b.add_argument("--profile-file", help="texture profile to test instead of tools/blender_upgrade/skybox.texture_profiles")
    s = sub.add_parser("shoot"); s.add_argument("--work", required=True); s.add_argument("--name", required=True)
    c = sub.add_parser("compare"); c.add_argument("--work", required=True); c.add_argument("a"); c.add_argument("b"); c.add_argument("--report")
    a = ap.parse_args()
    sys.exit(cmd_build(a) or 0) if a.cmd == "build" else sys.exit(cmd_shoot(a)) if a.cmd == "shoot" else cmd_compare(a)


if __name__ == "__main__":
    main()
