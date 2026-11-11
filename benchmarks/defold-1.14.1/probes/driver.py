#!/usr/bin/env python3
"""Defold 1.14.1 feature probes (D4-D8) in an isolated project - the game's game.project is never touched.

Usage:
  driver.py WORKDIR --phase {audio,fonts,recorder,debugger,profile,release,all} [--engine-141 PATH] [--engine-140 PATH]
            [--bob-141 JAR] [--bob-140 JAR] [--out DIR] [--display :N]

Engines are the stock debug/release engines of the pinned sha1 (https://d.defold.com/archive/<sha1>/engine/x86_64-linux/).
Everything the probes assert is printed by the probe scripts as PROBE_* lines or measured from the outside (WAV output of
OpenAL Soft's wave backend, X11 screenshots of a nested Xwayland, ffprobe of the MP4, a DAP socket client).
"""
import argparse, json, math, os, re, shutil, socket, struct, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
PROJECT_SRC = HERE / 'feature-probe'


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


# ----------------------------------------------------------------------------------------------- staging / build
def write_tone(path, seconds=3.0, freq=440.0, amp=0.5, rate=44100):
    import array
    n = int(seconds * rate)
    data = array.array('h')
    for i in range(n):
        env = min(1.0, i / (0.01 * rate), (n - i) / (0.01 * rate))
        data.append(int(32767 * amp * env * math.sin(2 * math.pi * freq * i / rate)))
    with path.open('wb') as f:
        f.write(b'RIFF' + struct.pack('<I', 36 + len(data) * 2) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, rate, rate * 2, 2, 16))
        f.write(b'data' + struct.pack('<I', len(data) * 2))
        f.write(data.tobytes())


ROWS = [  # font size, node scale, text - identical strings for the SDF column (left) and the vector column (right)
    (22, 1.0, 'LAP 3/5   P4/12   GAP +0.482   BEST 1:23.456'),
    (22, 1.0, 'Pit window open  Medium > Hard  \u25cf \u25cb \u00d7 \u2014 \u2022'),
    (22, 0.75, 'Tyres 92%  Fuel 41.7 kg  Rival: Nia Solara  +0.9s'),
    (22, 1.5, 'Weather: Heavy rain  Grip 0.82'),
    (56, 1.0, 'P4   1:23.456'),
    (56, 0.5, 'P4   1:23.456'),
    (56, 1.5, 'LAP 3'),
]


def gui_nodes():
    """.gui text nodes: the vector column gets the node's Font Size (the 1.14.1 way to size vector text), SDF is sized by its .font."""
    out, y = [], 740.0
    for index, (size, scale, text) in enumerate(ROWS):
        for column, x in (('sdf', 20.0), ('vec', 660.0)):
            vec = column == 'vec'
            out.append('nodes {\n  position { x: %.1f y: %.1f z: 0.0 w: 1.0 }\n  rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }\n'
                       '  scale { x: %.2f y: %.2f z: 1.0 w: 1.0 }\n  size { x: 600.0 y: 60.0 z: 0.0 w: 1.0 }\n  color { x: 1.0 y: 1.0 z: 1.0 w: 1.0 }\n'
                       '  type: TYPE_TEXT\n  blend_mode: BLEND_MODE_ALPHA\n  text: "%s"\n  font: "%s%d"\n  id: "%s_%d"\n'
                       '  pivot: PIVOT_W\n  outline { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }\n  adjust_mode: ADJUST_MODE_FIT\n  line_break: false\n%s}\n'
                       % (x, y, scale, scale, text.encode('unicode_escape').decode().replace('\\u', '\\u') if False else text,
                          column, size, column, index, ('  font_size: %d.0\n' % size) if vec else ''))
        y -= (110 if size == 56 else 60) * max(scale, 0.8 if size == 22 else 0.7)
    return ''.join(out)


def stage(work):
    dst = work / 'project'
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(PROJECT_SRC, dst)
    for name in ('Lato-Bold.ttf', 'Lato-BlackItalic.ttf'):
        shutil.copy2(REPO / 'game/ui/fonts' / name, dst / name)
    write_tone(dst / 'tone.wav')
    gui = (dst / 'probe.gui').read_text().replace('font_size: 22\n', '').replace('font_size: 56\n', '')
    (dst / 'probe.gui').write_text(gui + gui_nodes(), encoding='utf8')
    return dst


def bob_build(bob, project, variant, output):
    """Data archive plus the matching Extender-built engine (same app manifest as the game: Vulkan next to OpenGL).
    Returns (game.projectc, dmengine). Data and engine always come from the same Bob run."""
    engine_dir = project / 'build' / ('engine_' + Path(output).name)
    result = sh(['java', '-jar', str(bob), '--root', str(project), '--platform', 'x86_64-linux', '--variant', variant,
                 '--output', output, '--binary-output', str(engine_dir), '--archive', 'resolve', 'build'], cwd=project)
    if result.returncode:
        raise RuntimeError('bob failed:\n' + (result.stdout + result.stderr)[-2500:])
    engine = engine_dir / 'x86_64-linux/dmengine'
    engine.chmod(0o755)
    return project / output / 'game.projectc', engine


# ----------------------------------------------------------------------------------------------- X / engine helpers
class NestedX:
    def __init__(self, geometry='1280x800'):
        n = 100
        while Path('/tmp/.X11-unix/X%d' % n).exists():
            n += 1
        self.display = ':%d' % n
        self.proc = subprocess.Popen(['Xwayland', self.display, '-geometry', geometry, '-noreset', '-ac'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            if Path('/tmp/.X11-unix/X%d' % n).exists():
                break
            time.sleep(.1)

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def engine_env(display, extra=None):
    env = {**os.environ, 'DISPLAY': display, 'ALSOFT_DRIVERS': 'null', 'DM_SERVICE_PORT': 'dynamic'}
    env.pop('WAYLAND_DISPLAY', None)
    env.update(extra or {})
    return env


def run_engine(engine, projectc, configs, env, log, timeout=60, cwd=None):
    cmd = [str(engine), '--graphics-adapter=vulkan', *['--config=' + c for c in configs], str(projectc)]
    with Path(log).open('w') as stream:
        proc = subprocess.Popen(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env, cwd=cwd, start_new_session=True)
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
            return -999
    return proc.returncode


def probe_lines(log):
    out = {}
    for line in Path(log).read_text(errors='replace').splitlines():
        m = re.search(r'PROBE_([A-Z_0-9]+) (\{.*\})', line)
        if m:
            out.setdefault(m[1], []).append(json.loads(m[2]))
    return out


# ----------------------------------------------------------------------------------------------- D5 audio
def read_wav(path):
    import numpy as np
    raw = Path(path).read_bytes()
    pos, fmt, data = 12, None, None
    while pos + 8 <= len(raw):
        cid, size = raw[pos:pos + 4], struct.unpack('<I', raw[pos + 4:pos + 8])[0]
        body = raw[pos + 8:pos + 8 + size]
        if cid == b'fmt ':
            tag, ch, rate, _, _, bits = struct.unpack('<HHIIHH', body[:16])
            if tag == 0xFFFE:
                tag = struct.unpack('<H', body[24:26])[0]
            fmt = (tag, ch, rate, bits)
        elif cid == b'data':
            data = body if size != 0xFFFFFFFF and size else raw[pos + 8:]
            break
        pos += 8 + size + (size & 1)
    tag, ch, rate, bits = fmt
    if tag == 3:
        arr = np.frombuffer(data[:len(data) // 4 * 4], dtype='<f4')
    else:
        arr = np.frombuffer(data[:len(data) // 2 * 2], dtype='<i2').astype('float32') / 32768.0
    return arr.reshape(-1, ch), rate


def analyse_audio(wav):
    import numpy as np
    samples, rate = read_wav(wav)
    win = int(rate * 0.05)
    n = len(samples) // win
    env = np.sqrt((samples[:n * win].reshape(n, win, -1) ** 2).mean(axis=1))        # (n, ch)
    active = env.max(axis=1) > 0.004
    segments, start = [], None
    for i, flag in enumerate(active):
        if flag and start is None:
            start = i
        if not flag and start is not None:
            segments.append([start, i]); start = None
    if start is not None:
        segments.append([start, n])
    merged = []
    for s in segments:                      # merge gaps shorter than 0.4 s
        if merged and (s[0] - merged[-1][1]) * 0.05 < 0.4:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    result = []
    for s, e in merged:
        if (e - s) * 0.05 < 1.0:
            continue
        a, b = s + 8, e - 8                 # trim 0.4 s on both sides (ramps, scheduling)
        if b <= a:
            continue
        lo, hi = a * win, b * win
        l = float(np.sqrt((samples[lo:hi, 0] ** 2).mean()))
        r = float(np.sqrt((samples[lo:hi, 1] ** 2).mean())) if samples.shape[1] > 1 else l
        db = lambda v: round(20 * math.log10(max(v, 1e-9)), 2)
        result.append(dict(start_s=round(s * 0.05, 2), end_s=round(e * 0.05, 2), left_rms=round(l, 5), right_rms=round(r, 5),
                           left_db=db(l), right_db=db(r)))
    return dict(rate=rate, channels=int(samples.shape[1]), duration_s=round(len(samples) / rate, 2), segments=result)


def phase_audio(work, out, engine, bob, label, display):
    project = work / 'project'
    if label == '140':                       # 1.14.0 Bob does not know vector fonts: the audio probe does not need them
        for size in ('22', '56'):
            shutil.copy2(project / 'fonts' / ('sdf%s.font' % size), project / 'fonts' / ('vec%s.font' % size))
    projectc, engine = bob_build(bob, project, 'debug', 'build/%s' % label)
    wav = out / ('audio_%s.wav' % label)
    conf = work / ('alsoft_%s.conf' % label)
    conf.write_text('[general]\ndrivers=wave\n\n[wave]\nfile=%s\n' % wav)
    log = out / ('audio_%s.log' % label)
    env = engine_env(display, {'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)})
    code = run_engine(engine, projectc, ['probe.phase=audio'], env, log, timeout=60, cwd=project)
    lines = probe_lines(log)
    result = dict(label=label, engine_exit=code, boot=(lines.get('BOOT') or [{}])[0], calls=lines.get('AUDIO'), done='AUDIO_DONE' in lines)
    if wav.exists():
        analysis = analyse_audio(wav)
        result['analysis'] = analysis
        seg = analysis['segments']
        if len(seg) >= 3:
            s1, s2, s3 = seg[0], seg[1], seg[2]
            result['checks'] = dict(
                seg1_right_only=bool(s1['right_db'] - s1['left_db'] > 30),
                seg2_left_only=bool(s2['left_db'] - s2['right_db'] > 30),
                seg3_left_matches_voice_a_db_diff=round(s3['left_db'] - s2['left_db'], 2),
                seg3_right_matches_voice_b_db_diff=round(s3['right_db'] - s1['right_db'], 2))
            c = result['checks']
            c['voices_independent'] = bool(abs(c['seg3_left_matches_voice_a_db_diff']) < 1.5 and abs(c['seg3_right_matches_voice_b_db_diff']) < 1.5
                                           and s3['left_db'] - s3['right_db'] < -3)
        else:
            result['checks'] = dict(error='expected 3 audible segments, found %d' % len(seg))
        wav.unlink()                        # keep the evidence small: numbers are in the JSON
    return result


# ----------------------------------------------------------------------------------------------- D4 fonts
def proc_memory(pid):
    sys.path.insert(0, str(HERE.parent))
    import importlib.util
    spec = importlib.util.spec_from_file_location('rb', HERE.parent / 'run-benchmark.py')
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    smaps = rb.smaps_rollup(pid)
    drm = rb.drm_fdinfo(pid) or {}
    return dict(rss_kb=rb.status_kb(pid, 'VmRSS'), pss_kb=smaps.get('Pss'), drm_vram_kib=drm.get('vram_kib'), drm_gtt_kib=drm.get('gtt_kib'))


def phase_fonts(work, out, engine, bob, display):
    import numpy as np
    from PIL import Image
    project = work / 'project'
    projectc, engine = bob_build(bob, project, 'debug', 'build/fonts')
    sizes = {}
    for p in sorted((project / 'build/fonts').rglob('*')):
        if p.is_file() and p.suffix in ('.fontc', '.glyph_bankc', '.texturec'):
            sizes[str(p.relative_to(project / 'build/fonts'))] = p.stat().st_size
    result = dict(compiled_font_resources_bytes=sizes, runs={})
    for width, height in ((1280, 800), (1280, 720)):
        log = out / ('fonts_%dx%d.log' % (width, height))
        shot = out / ('fonts_%dx%d.png' % (width, height))
        env = engine_env(display)
        proc = subprocess.Popen([str(engine), '--graphics-adapter=vulkan', '--config=probe.phase=idle', '--config=probe.hold=9',
                                 '--config=display.width=%d' % width, '--config=display.height=%d' % height,
                                 str(projectc)], stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=env, cwd=project, start_new_session=True)
        time.sleep(5.0)
        memory = proc_memory(proc.pid)
        sh(['import', '-window', 'root', '-crop', '%dx%d+0+0' % (width, height), '+repage', str(shot)], env=env)
        proc.wait(timeout=30)
        result['runs']['%dx%d' % (width, height)] = dict(memory=memory, screenshot=shot.name, exit=proc.returncode)
        if shot.exists():
            img = np.asarray(Image.open(shot).convert('L'), dtype='float32')
            h, w = img.shape
            gy, gx = np.gradient(img)
            grad = np.hypot(gx, gy)
            half = 640
            for name, sl in (('sdf', (slice(0, h), slice(0, half))), ('vector', (slice(0, h), slice(half, w)))):
                region, g = img[sl], grad[sl]
                ink = region > 40
                result['runs']['%dx%d' % (width, height)][name] = dict(
                    ink_pixels=int(ink.sum()), mean_luma_on_ink=round(float(region[ink].mean()), 2) if ink.any() else None,
                    mean_edge_gradient=round(float(g[g > 8].mean()), 2) if (g > 8).any() else None,
                    edge_pixels=int((g > 8).sum()))
    # OpenGL rescue path of the game (vector fonts need RGBA16F + R32UI textures; there is no automatic SDF fallback)
    log = out / 'fonts_opengl.log'
    shot = out / 'fonts_opengl_1280x800.png'
    env = engine_env(display)
    proc = subprocess.Popen([str(engine), '--graphics-adapter=opengl', '--config=probe.phase=idle', '--config=probe.hold=9', str(projectc)],
                            stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=env, cwd=project, start_new_session=True)
    time.sleep(5.0)
    sh(['import', '-window', 'root', '-crop', '1280x800+0+0', '+repage', str(shot)], env=env)
    proc.wait(timeout=30)
    text = log.read_text(errors='replace')
    entry = dict(exit=proc.returncode, screenshot=shot.name, error_lines=[l for l in text.splitlines() if 'ERROR' in l][:8],
                 adapter_line=next((l for l in text.splitlines() if 'Installed graphics device' in l or 'Device:' in l), None))
    if shot.exists():
        img = np.asarray(Image.open(shot).convert('L'), dtype='float32')
        g = np.hypot(*np.gradient(img))
        entry['vector'] = dict(ink_pixels=int((img[:, 640:] > 40).sum()), mean_edge_gradient=round(float(g[:, 640:][g[:, 640:] > 8].mean()), 2))
        entry['sdf'] = dict(ink_pixels=int((img[:, :640] > 40).sum()), mean_edge_gradient=round(float(g[:, :640][g[:, :640] > 8].mean()), 2))
    result['opengl_rescue_path'] = entry
    return result


# ----------------------------------------------------------------------------------------------- D8 recorder
def phase_recorder(work, out, engine, bob, display, label='debug'):
    project = work / 'project'
    projectc, engine = bob_build(bob, project, 'debug' if label == 'debug' else 'release', 'build/rec_' + label)
    mp4 = out / ('record_%s.mp4' % label)
    mp4.unlink(missing_ok=True)
    log = out / ('recorder_%s.log' % label)
    code = run_engine(engine, projectc, ['probe.phase=recorder', 'probe.record_path=%s' % mp4], engine_env(display), log, timeout=60, cwd=project)
    lines = probe_lines(log)
    result = dict(label=label, engine_exit=code, api=lines.get('RECORDER_API'), start_call=lines.get('RECORDER_START_CALL'),
                  events=lines.get('RECORDER_EVENT'), stop_call=lines.get('RECORDER_STOP_CALL'))
    if mp4.exists():
        probe = sh(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate,nb_frames,duration:format=duration,size',
                    '-of', 'json', str(mp4)])
        try:
            result['ffprobe'] = json.loads(probe.stdout)
        except ValueError:
            result['ffprobe'] = probe.stdout + probe.stderr
        result['mp4_bytes'] = mp4.stat().st_size
        frame = out / ('record_%s_frame.png' % label)
        sh(['ffmpeg', '-v', 'error', '-y', '-ss', '1.0', '-i', str(mp4), '-frames:v', '1', str(frame)])
        if frame.exists():
            from PIL import Image
            import numpy as np
            arr = np.asarray(Image.open(frame).convert('L'), dtype='float32')
            result['frame'] = dict(mean_luma=round(float(arr.mean()), 2), non_black_fraction=round(float((arr > 20).mean()), 4), file=frame.name)
        mp4.unlink()                         # video is only a test artefact; the numbers above are the evidence
    return result


# ----------------------------------------------------------------------------------------------- D6 DAP
class DAPClient:
    def __init__(self, port, transcript):
        self.sock = None
        deadline = time.time() + 40
        while time.time() < deadline:
            try:
                self.sock = socket.create_connection(('127.0.0.1', port), timeout=2)
                break
            except OSError:
                time.sleep(0.3)
        if not self.sock:
            raise RuntimeError('DAP port %d never accepted a connection' % port)
        self.sock.settimeout(1.0)
        self.buf = b''
        self.seq = 0
        self.events = []
        self.log = transcript

    def send(self, command, arguments=None):
        self.seq += 1
        body = json.dumps(dict(seq=self.seq, type='request', command=command, arguments=arguments or {})).encode()
        self.sock.sendall(b'Content-Length: %d\r\n\r\n' % len(body) + body)
        self.log.append(('>>', json.loads(body)))
        return self.seq

    def read(self, timeout=5.0):
        end = time.time() + timeout
        while time.time() < end:
            m = re.match(rb'Content-Length: (\d+)\r\n\r\n', self.buf)
            if m and len(self.buf) >= m.end() + int(m[1]):
                body = self.buf[m.end():m.end() + int(m[1])]
                self.buf = self.buf[m.end() + int(m[1]):]
                msg = json.loads(body)
                self.log.append(('<<', msg))
                return msg
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    return None
                self.buf += chunk
            except socket.timeout:
                continue
        return None

    def request(self, command, arguments=None, timeout=8.0, expect_response=True):
        seq = self.send(command, arguments)
        if not expect_response:
            return None
        end = time.time() + timeout
        while time.time() < end:
            msg = self.read(max(0.2, end - time.time()))
            if msg is None:
                continue
            if msg.get('type') == 'response' and msg.get('request_seq') == seq:
                return msg
            if msg.get('type') == 'event':
                self.events.append(msg)
        return None

    def wait_event(self, name, timeout=15.0):
        for i, e in enumerate(self.events):
            if e.get('event') == name:
                return self.events.pop(i)
        end = time.time() + timeout
        while time.time() < end:
            msg = self.read(max(0.2, end - time.time()))
            if msg and msg.get('type') == 'event':
                if msg.get('event') == name:
                    return msg
                self.events.append(msg)
        return None


def find_line(path, marker):
    for i, line in enumerate(Path(path).read_text().splitlines(), 1):
        if marker in line:
            return i
    raise RuntimeError('marker %s not found in %s' % (marker, path))


def phase_debugger(work, out, engine, bob, display, variant='debug'):
    project = work / 'project'
    projectc, engine = bob_build(bob, project, variant, 'build/dbg_' + variant)
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    log = out / ('debugger_%s.log' % variant)
    transcript = []
    lines = dict(probe=find_line(project / 'probe.script', 'BREAKPOINT_HERE'), coroutine=find_line(project / 'probe.script', 'COROUTINE_BREAKPOINT'),
                 gui=find_line(project / 'probe.gui_script', 'GUI_BREAKPOINT'))
    cmd = [str(engine), '--graphics-adapter=vulkan', '--config=probe.phase=debugger', '--config=debugger.enabled=1',
           '--config=debugger.address=127.0.0.1', '--config=debugger.port=%d' % port, '--config=debugger.wait=1', str(projectc)]
    result = dict(port=port, lines=lines, variant=variant, steps={})
    proc = subprocess.Popen(cmd, stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=engine_env(display), cwd=project, start_new_session=True)
    try:
        time.sleep(2.0)
        text = log.read_text(errors='replace')
        result['engine_says_listening'] = bool(re.search(r'Lua DAP debugger listening on 127\.0\.0\.1:%d' % port, text))
        listeners = sh(['ss', '-ltnH', 'sport = :%d' % port]).stdout.strip()
        result['listening_socket'] = listeners
        if variant == 'release' or not result['engine_says_listening']:
            result['steps']['note'] = 'no DAP listener (expected for the release engine)' if variant == 'release' else 'engine did not announce a listener'
            return result
        dap = DAPClient(port, transcript)
        init = dap.request('initialize', dict(clientID='riff-probe', adapterID='defold', linesStartAt1=True, columnsStartAt1=True, pathFormat='path'))
        result['steps']['initialize'] = bool(init and init.get('success'))
        result['capabilities'] = (init or {}).get('body')
        dap.send('attach', dict())                      # the adapter wants attach before anything else; its response follows configurationDone
        result['steps']['initialized_event'] = bool(dap.wait_event('initialized', timeout=8))
        sets = {}
        for source, keys in (('/probe.script', ('probe', 'coroutine')), ('/probe.gui_script', ('gui',))):
            resp = dap.request('setBreakpoints', dict(source=dict(path=source), breakpoints=[dict(line=lines[k]) for k in keys]))
            sets[source] = dict(success=(resp or {}).get('success'), message=(resp or {}).get('message'), body=(resp or {}).get('body'))
        result['steps']['setBreakpoints'] = sets
        cfg = dap.request('configurationDone')
        result['steps']['configurationDone'] = bool(cfg and cfg.get('success'))
        hits = []
        for _ in range(4):
            stopped = dap.wait_event('stopped', timeout=15)
            if not stopped:
                break
            tid = stopped['body'].get('threadId')
            trace = dap.request('stackTrace', dict(threadId=tid, startFrame=0, levels=8))
            frames = ((trace or {}).get('body') or {}).get('stackFrames') or []
            top = frames[0] if frames else {}
            variables = {}
            if top:
                scopes = dap.request('scopes', dict(frameId=top['id']))
                for sc in ((scopes or {}).get('body') or {}).get('scopes', [])[:3]:
                    v = dap.request('variables', dict(variablesReference=sc['variablesReference']))
                    variables[sc.get('name')] = [(x.get('name'), x.get('value')) for x in ((v or {}).get('body') or {}).get('variables', [])[:12]]
            hits.append(dict(reason=stopped['body'].get('reason'), thread=tid, top_frame=dict(name=top.get('name'), line=top.get('line'),
                             source=(top.get('source') or {}).get('path') or (top.get('source') or {}).get('name')),
                             frames=[(f.get('name'), f.get('line')) for f in frames], variables=variables))
            dap.request('continue', dict(threadId=tid), expect_response=False)
            dap.wait_event('continued', timeout=0.5)
        result['breakpoint_hits'] = hits
        result['evaluate'] = None
        dap.send('disconnect', dict())
    except Exception as error:               # noqa: BLE001 - the transcript below is the evidence
        result['error'] = repr(error)
    finally:
        try:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
        except Exception:                    # noqa: BLE001
            pass
        (out / ('debugger_%s_dap_transcript.json' % variant)).write_text(json.dumps(transcript[:400], indent=1))
    return result


# ----------------------------------------------------------------------------------------------- D7 profile
def phase_profile(work, out, engine, bob, display):
    project = work / 'project'
    projectc, engine = bob_build(bob, project, 'debug', 'build/profile')
    result = {}
    for flag in ('0', '1'):
        log = out / ('profile_%s.log' % flag)
        code = run_engine(engine, projectc, ['probe.phase=idle', 'probe.hold=2', 'resource.profile=' + flag], engine_env(display), log, timeout=60, cwd=project)
        text = log.read_text(errors='replace')
        lines = [l for l in text.splitlines() if re.search(r'(?i)profile|resource.*(load|time)|loading', l)]
        result['profile_' + flag] = dict(exit=code, matching_lines=lines[:40], total_lines=len(text.splitlines()))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('workdir')
    p.add_argument('--phase', default='all')
    p.add_argument('--engine-141', required=True)
    p.add_argument('--engine-141-release')
    p.add_argument('--engine-140')
    p.add_argument('--bob-141', required=True)
    p.add_argument('--bob-140')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    work, out = Path(a.workdir).resolve(), Path(a.out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    stage(work)
    x = NestedX()
    results = {}
    try:
        phases = ['audio', 'fonts', 'recorder', 'debugger', 'profile', 'release'] if a.phase == 'all' else [a.phase]
        for phase in phases:
            stage(work)
            if phase == 'audio':
                results['audio_1.14.1'] = phase_audio(work, out, a.engine_141, a.bob_141, '141', x.display)
                if a.engine_140 and a.bob_140:
                    results['audio_1.14.0'] = phase_audio(work, out, a.engine_140, a.bob_140, '140', x.display)
            elif phase == 'fonts':
                results['fonts'] = phase_fonts(work, out, a.engine_141, a.bob_141, x.display)
            elif phase == 'recorder':
                results['recorder_debug'] = phase_recorder(work, out, a.engine_141, a.bob_141, x.display, 'debug')
            elif phase == 'debugger':
                results['debugger_debug'] = phase_debugger(work, out, a.engine_141, a.bob_141, x.display, 'debug')
            elif phase == 'profile':
                results['profile'] = phase_profile(work, out, a.engine_141, a.bob_141, x.display)
            elif phase == 'release':
                rel = a.engine_141_release
                if rel:
                    results['recorder_release'] = phase_recorder(work, out, rel, a.bob_141, x.display, 'release')
                    results['debugger_release'] = phase_debugger(work, out, rel, a.bob_141, x.display, 'release')
    finally:
        x.close()
    (out / ('probe-results-%s.json' % a.phase)).write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps(results, indent=2)[:6000])


if __name__ == '__main__':
    main()
