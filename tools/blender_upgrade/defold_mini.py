#!/usr/bin/env python3
"""Mini Defold 1.14.1 test project for the Blender 5.3 sprint: loads GLB variants through Bob and the real engine.

  defold_mini.py --work DIR --variants-json spec.json [--run] [--bob PATH]

spec.json: {"variants": {"NAME": {"kind": "mesh"|"skinned"|"crate", "glb": "...", "clip": "...glb", "cam": "driver"|"kart"|"crate",
                                   "tex": {"sampler": "virtual image path", ...}}}}
Everything lives below DIR (scratch). Data and engine come from the same Bob run (Extender engine with the project's Vulkan app
manifest, as the earlier 1.14.1 probes). Each variant is started in its own engine process inside a private nested Xwayland (never on the
desktop), with resource.profile=1, records 2 s of MP4 (debug engine), and is sampled for RSS/PSS and DRM memory.
Evidence per variant: engine exit code, error lines, RESOURCE profile lines, MP4 frame PNG, Bob output file sizes.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BOB = Path("/home/danielschmid/dev/github/riff-racers/.cache/defold/bob.jar")
MANIFEST = REPO / "benchmarks/defold-1.14.1/probes/feature-probe/desktop.appmanifest"


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


CAMS = {  # position, yaw (deg about Y), pitch (deg about X); camera looks down -Z by default
    "driver": ((0.0, 1.0, 4.4), 0.0, 0.0),
    "kart": ((3.4, 1.7, 4.6), 36.0, -14.0),
    "crate": ((1.6, 1.3, 2.4), 33.0, -20.0),
}


def quat(yaw_deg, pitch_deg):
    import math
    cy, sy = math.cos(math.radians(yaw_deg) / 2), math.sin(math.radians(yaw_deg) / 2)
    cp, sp = math.cos(math.radians(pitch_deg) / 2), math.sin(math.radians(pitch_deg) / 2)
    # q = qy * qx
    return (cy * sp, sy * cp, -sy * sp, cy * cp)


MAIN_SCRIPT = r'''
local function emit(tag, t) print("PROBE_" .. tag .. " " .. json.encode(t or {})) end
function init(self)
    self.v = sys.get_config_string("probe.variant", "A")
    self.t0 = socket.gettime()
    msg.post("@render:", "clear_color", { color = vmath.vector4(0.30, 0.34, 0.42, 1) })
    msg.post("proxies#p_" .. self.v, "load")
    emit("START", { variant = self.v })
end
function on_message(self, message_id, message, sender)
    if message_id == hash("proxy_loaded") then
        emit("LOADED", { variant = self.v, seconds = socket.gettime() - self.t0 })
        msg.post(sender, "init"); msg.post(sender, "enable")
        msg.post("V_" .. self.v .. ":/cam#camera", "acquire_camera_focus")
        timer.delay(1.2, false, function()
            local path = sys.get_config_string("probe.record_path", "/tmp/probe.mp4")
            local ok, err = recorder.start({ path = path, fps = 30, audio = false }, function(_, event, result)
                if event == recorder.EVENT_STARTED then
                    timer.delay(1.6, false, function() recorder.stop() end)
                elseif event == recorder.EVENT_STOPPED or event == recorder.EVENT_ERROR then
                    emit("RECORDED", { event = event == recorder.EVENT_ERROR and "error" or "stopped" })
                    timer.delay(0.3, false, function() sys.exit(0) end)
                end
            end)
            if not ok then emit("RECORDER_FAIL", { err = err }); sys.exit(2) end
        end)
    end
end
'''


def write_project(work, spec):
    p = work / "project"
    shutil.rmtree(p, ignore_errors=True)
    for d in ("main", "v", "assets", "input"):
        (p / d).mkdir(parents=True)
    shutil.copy2(MANIFEST, p / "desktop.appmanifest")
    (p / "input/game.input_binding").write_text("")
    from PIL import Image
    Image.new("RGB", (4, 4), (255, 255, 255)).save(p / "assets/white.png")
    (p / "game.project").write_text(
        "[project]\ntitle = Blender sprint mini probe\nversion = 1.0\n\n[native_extension]\napp_manifest = /desktop.appmanifest\n\n"
        "[bootstrap]\nmain_collection = /main/main.collectionc\n\n[display]\nwidth = 960\nheight = 540\nhigh_dpi = 0\nfullscreen = 0\nvsync = 0\n\n"
        "[input]\ngame_binding = /input/game.input_bindingc\n\n[collection_proxy]\nmax_count = 48\n\n[model]\nmax_count = 64\n\n[sound]\nmax_component_count = 1\n")
    (p / "main/ctrl.script").write_text(MAIN_SCRIPT)
    (p / "v/anim.script").write_text('function init(self)\n    local clip = sys.get_config_string("probe.clip", "")\n    if clip ~= "" then model.play_anim("#model", hash(clip), go.PLAYBACK_LOOP_FORWARD); print("PROBE_PLAY " .. clip) end\nend\n')
    (p / "main/ctrl.go").write_text('components {\n  id: "script"\n  component: "/main/ctrl.script"\n}\n')
    # main collection with one embedded proxy per variant
    comps = "".join(
        'embedded_components {\n  id: "p_%s"\n  type: "collectionproxy"\n  data: "%s"\n}\n' % (n, esc('collection: "/v/%s.collection"\nexclude: false\n' % n))
        for n in spec["variants"])
    (p / "main/main.collection").write_text(
        'name: "main"\ninstances {\n  id: "ctrl"\n  prototype: "/main/ctrl.go"\n}\nembedded_instances {\n  id: "proxies"\n  data: "%s"\n}\nscale_along_z: 0\n' % esc(comps))
    (p / "main/cam.camera").write_text("aspect_ratio: 1.7777778\nfov: 0.7853982\nnear_z: 0.1\nfar_z: 60.0\nauto_aspect_ratio: 1\n")
    (p / "main/cam.go").write_text('components {\n  id: "camera"\n  component: "/main/cam.camera"\n}\n')
    for n, v in spec["variants"].items():
        shutil.copy2(v["glb"], p / "assets" / (n + ".glb"))
        clip_line = ""
        if v.get("clip"):
            (p / "assets" / (n + "_clips")).mkdir(exist_ok=True)
            shutil.copy2(v["clip"], p / "assets" / (n + "_clips") / (v.get("clip_name", "clip") + ".glb"))   # Defold takes the animation id from the file name
            (p / "v" / (n + ".animationset")).write_text('animations {\n  animation: "/assets/%s_clips/%s.glb"\n}\n' % (n, v.get("clip_name", "clip")))
            clip_line = 'skeleton: "/assets/%s.glb"\nanimations: "/v/%s.animationset"\ndefault_animation: "%s"\n' % (n, n, v.get("clip_name", "clip"))
        mat_name = v.get("mat", "Surface")
        tex = "".join('  textures { sampler: "%s" texture: "%s" }\n' % (s, t) for s, t in (v.get("tex") or {"tex0": "/assets/white.png"}).items())
        material = v.get("material_path", "/builtins/materials/model.material")
        if v.get("material_path"):
            tex = "".join('  textures { sampler: "%s" texture: "%s" }\n' % (s, tp) for s, tp in v.get("texmap", {}).items())   # explicit bindings (what the editor's Auto Fill writes)
        (p / "v" / (n + ".model")).write_text('mesh: "/assets/%s.glb"\n%smaterials {\n  name: "%s"\n  material: "%s"\n%s}\n' % (n, clip_line, mat_name, material, tex))
        (p / "v" / (n + ".go")).write_text('components {\n  id: "model"\n  component: "/v/%s.model"\n}\ncomponents {\n  id: "anim"\n  component: "/v/anim.script"\n}\n' % n)
        pos, yaw, pitch = CAMS[v.get("cam", "driver")]
        qx, qy, qz, qw = quat(yaw, pitch)
        (p / "v" / (n + ".collection")).write_text(
            'name: "V_%s"\ninstances {\n  id: "m"\n  prototype: "/v/%s.go"\n}\ninstances {\n  id: "cam"\n  prototype: "/main/cam.go"\n  position {\n    x: %s\n    y: %s\n    z: %s\n  }\n  rotation {\n    x: %s\n    y: %s\n    z: %s\n    w: %s\n  }\n}\nscale_along_z: 0\n'
            % (n, n, pos[0], pos[1], pos[2], qx, qy, qz, qw))
    return p


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def bob_build(project, output="build/out"):
    engine_dir = project / "build" / "engine"
    t = time.perf_counter()
    r = sh(["java", "-jar", str(BOB), "--root", str(project), "--platform", "x86_64-linux", "--variant", "debug", "--output", output,
            "--binary-output", str(engine_dir), "--archive", "resolve", "build"], cwd=project)
    dt = time.perf_counter() - t
    log = r.stdout + r.stderr
    (project / "bob.log").write_text(log)
    if r.returncode:
        raise RuntimeError("bob failed:\n" + log[-3000:])
    eng = engine_dir / "x86_64-linux/dmengine"
    eng.chmod(0o755)
    return project / output / "game.projectc", eng, dt, log


class NestedX:
    def __init__(self, geometry="1280x800"):
        n = 200 + (os.getpid() % 700)
        while Path("/tmp/.X11-unix/X%d" % n).exists():
            n += 1
        self.display = ":%d" % n
        self.proc = subprocess.Popen(["Xwayland", self.display, "-geometry", geometry, "-noreset", "-ac"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            if Path("/tmp/.X11-unix/X%d" % n).exists():
                break
            time.sleep(.1)

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def mem_of(pid):
    out = {}
    try:
        for line in Path("/proc/%d/smaps_rollup" % pid).read_text().splitlines():
            m = re.match(r"(Rss|Pss|Pss_Anon|Pss_File|Pss_Shmem):\s+(\d+) kB", line)
            if m:
                out[m.group(1).lower() + "_mib"] = round(int(m.group(2)) / 1024, 1)
        for fd in Path("/proc/%d/fdinfo" % pid).iterdir():
            txt = fd.read_text()
            if "drm-driver" in txt:
                for k in ("drm-memory-vram", "drm-memory-gtt", "drm-resident-vram", "drm-resident-gtt"):
                    mm = re.search(k + r":\s+(\d+) KiB", txt)
                    if mm:
                        out[k] = max(out.get(k, 0), round(int(mm.group(1)) / 1024, 1))
    except OSError:
        pass
    return out


def run_variant(name, projectc, engine, project, outdir, display, backend="vulkan", clip=""):
    mp4 = outdir / (name + ".mp4")
    log = outdir / (name + ".log")
    mp4.unlink(missing_ok=True)
    env = {**os.environ, "DISPLAY": display, "ALSOFT_DRIVERS": "null", "DM_SERVICE_PORT": "dynamic"}
    env.pop("WAYLAND_DISPLAY", None)
    cmd = [str(engine), "--graphics-adapter=" + backend, "--config=probe.variant=" + name, "--config=probe.record_path=" + str(mp4),
           "--config=resource.profile=1", "--config=probe.clip=" + clip, str(projectc)]
    t0 = time.perf_counter()
    with log.open("w") as stream:
        proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env, cwd=project, start_new_session=True)
        mem = {}
        time.sleep(2.4)
        mem = mem_of(proc.pid)
        try:
            proc.wait(timeout=40)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
    text = log.read_text(errors="replace")
    res = {"name": name, "exit": proc.returncode, "seconds": round(time.perf_counter() - t0, 2), "mem_at_2.4s": mem,
           "errors": [l for l in text.splitlines() if re.search(r"ERROR|WARNING:|FATAL|Failed|failed", l)][:8],
           "loaded_s": None}
    m = re.search(r'PROBE_LOADED (\{.*\})', text)
    if m:
        res["loaded_s"] = round(json.loads(m.group(1))["seconds"], 4)
    res["resource_lines"] = [l.split("INFO:RESOURCE:", 1)[1].strip() for l in text.splitlines() if "INFO:RESOURCE:" in l][:200]
    res["vulkan_device"] = next((l.split("Vulkan device selected:")[1].strip() for l in text.splitlines() if "Vulkan device selected" in l), None)
    frame = outdir / (name + ".png")
    frame.unlink(missing_ok=True)
    if mp4.exists():
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "0.9", "-i", str(mp4), "-frames:v", "1", str(frame)])
        sh(["ffmpeg", "-v", "error", "-y", "-ss", "0.25", "-i", str(mp4), "-frames:v", "1", str(outdir / (name + "_t0.png"))])
        res["mp4_bytes"] = mp4.stat().st_size
        mp4.unlink()
    res["frame"] = frame.name if frame.exists() else None
    return res


def output_sizes(project, output="build/out"):
    sizes = {}
    base = project / output
    for f in base.rglob("*"):
        if f.is_file() and f.suffix in (".modelc", ".meshsetc", ".skeletonc", ".animationsetc", ".texturec", ".materialc", ".collectionc", ".goc"):
            sizes.setdefault(f.suffix, []).append((str(f.relative_to(base)), f.stat().st_size))
    return sizes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--repeat", type=int, default=1)
    a = ap.parse_args()
    work = Path(a.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    spec = json.loads(Path(a.spec).read_text())
    project = write_project(work, spec)
    projectc, engine, dt, log = bob_build(project)
    report = {"bob_seconds": round(dt, 1), "bob_warnings": [l for l in log.splitlines() if re.search(r"WARN|ERROR|warning", l)][:12],
              "sizes": output_sizes(project), "variants": {}}
    print("BOB OK %.1fs; warnings %d" % (dt, len(report["bob_warnings"])), flush=True)
    if a.run:
        x = NestedX()
        try:
            outdir = work / "run"
            outdir.mkdir(exist_ok=True)
            names = a.only.split(",") if a.only else list(spec["variants"])
            for n in names:
                runs = [run_variant(n, projectc, engine, project, outdir, x.display, clip=spec["variants"][n].get("clip_name", "") if spec["variants"][n].get("clip") else "") for _ in range(a.repeat)]
                report["variants"][n] = runs[-1] | ({"loaded_s_all": [r["loaded_s"] for r in runs]} if a.repeat > 1 else {})
                v = report["variants"][n]
                print("RUN %-14s exit=%s loaded=%ss frame=%s errors=%d dev=%s" % (n, v["exit"], v["loaded_s"], v["frame"], len(v["errors"]), v["vulkan_device"]), flush=True)
        finally:
            x.close()
    (work / "report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
