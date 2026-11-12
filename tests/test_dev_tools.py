"""Sprint 6 developer tools: bug report packages, MP4 evidence, the HTTP recording client against a protocol-faithful fake service, and the
DAP client framing. No engine is started here (tools/dev against a real engine is the runtime evidence, docs/engineering/sprint-6/11-test-results.md);
the fake service is a simulation of the documented contract and is never presented as engine proof."""
import hashlib
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import bugreport, capture_studio, common, dap, lua_scenarios, media, perf, release_check  # noqa: E402
from dev_lib.recording import RecordingClient, RecordingError  # noqa: E402

LOG = '''INFO:ENGINE: Target listening with name: secret-host.example - ::1 - Linux
INFO:GRAPHICS: Installed graphics device 'ADAPTER_FAMILY_VULKAN'
INFO:ENGINE: Defold Engine 1.14.1 (ee283d4)
INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)
DEBUG:SCRIPT: RIFF_BUILD version=0.1.0 channel=dev platform=Linux build=0.1.0-dev-abc dirty=false
DEBUG:SCRIPT: RR_EV {"event":"session","track":"iron_chorus","driver":"mika_blaze","seed":731,"t":0,"w":1.5}
DEBUG:SCRIPT: RR_EV {"event":"marker","id":1,"note":"key","t":4.2,"w":9.1}
DEBUG:SCRIPT: RR_CTX {"track":"iron_chorus","lap":1,"marker":1,"t":4.2,"w":9.1}
DEBUG:SCRIPT: loaded /home/someone/dev/x token=abc123 mail me@example.org
WARNING:RESOURCE: texture missing
ERROR:DLIB: socket_posix.cpp( 266 ): SOCKET: Unknown result code 19
'''


class BugReportTests(unittest.TestCase):
    def test_package_is_complete_sanitised_and_checksummed(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = bugreport.create('Pit exit stalls', LOG, out_root=tmp, launch_configs=['racing.track=iron_chorus', 'racing.cookie=token=zzz'],
                                   steps=['start race', 'pit'], expected='car leaves', actual='car stops', seed=731, classification='reproducible')
            self.assertEqual(out.name, 'RR-BUG-0001')
            names = sorted(p.name for p in out.iterdir())
            self.assertEqual(names, ['checksums.sha256', 'engine.log', 'environment.json', 'events.json', 'reproduction.md'])
            self.assertNotIn('recording.mp4', names, 'no recording means no recording file and no placeholder')
            text = (out / 'engine.log').read_text()
            for secret in ('secret-host.example', '/home/someone', 'abc123', 'me@example.org'):
                self.assertNotIn(secret, text)
            events = json.loads((out / 'events.json').read_text())
            self.assertEqual([e['tag'] for e in events], ['RR_EV', 'RR_EV', 'RR_CTX'])
            env = json.loads((out / 'environment.json').read_text())
            self.assertEqual(env['gpu'], 'AMD Radeon 890M Graphics (RADV STRIX1)')
            self.assertEqual(env['graphics_backend'], 'vulkan')
            self.assertEqual(env['engine_version'], '1.14.1')
            self.assertNotIn('zzz', json.dumps(env))
            md = (out / 'reproduction.md').read_text()
            self.assertIn('Determinism is NOT claimed', md)
            self.assertIn('No recording available', md)
            self.assertIn('WARNING:RESOURCE: texture missing', md)
            self.assertNotIn('Unknown result code 19', md)
            self.assertEqual(bugreport.verify(out)['verdict'], 'PASS')
            self.assertEqual(bugreport.next_id(Path(tmp)), 'RR-BUG-0002')

    def test_tampering_and_placeholders_are_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = bugreport.create('t', LOG, out_root=tmp)
            (out / 'engine.log').write_text('changed')
            self.assertEqual(bugreport.verify(out)['verdict'], 'FAIL')
            out2 = bugreport.create('t', LOG, out_root=tmp)
            (out2 / 'empty.txt').write_text('')
            self.assertIn('empty placeholder file: empty.txt', bugreport.verify(out2)['problems'])

    def test_recording_is_copied_only_when_it_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / 'v.mp4'
            video.write_bytes(b'not really video')
            out = bugreport.create('t', LOG, out_root=Path(tmp) / 'r', recording=video, profile='bug (30 fps)')
            self.assertTrue((out / 'recording.mp4').is_file())
            gone = bugreport.create('t', LOG, out_root=Path(tmp) / 'r', recording=Path(tmp) / 'missing.mp4')
            self.assertFalse((gone / 'recording.mp4').exists())


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg/ffprobe not installed')
class MediaTests(unittest.TestCase):
    def make(self, tmp, fps=30, seconds=2, size='320x180'):
        target = Path(tmp) / 'clip.mp4'
        for encoder in ('libx264', 'libopenh264'):      # whichever H.264 encoder this ffmpeg build ships (Fedora's has OpenH264)
            result = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=%s:rate=%d' % (size, fps), '-t', str(seconds), '-c:v', encoder,
                                     '-pix_fmt', 'yuv420p', str(target)], capture_output=True)
            if result.returncode == 0:
                return target
        self.skipTest('no H.264 encoder in ffmpeg: ' + result.stderr.decode()[:100])

    def test_good_file_passes_with_measured_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = media.verify(self.make(tmp), expect_fps=30, expect_size=(320, 180))
            self.assertEqual(report['verdict'], 'PASS', report['checks'])
            self.assertEqual(report['probe']['codec'], 'h264')
            self.assertAlmostEqual(report['timing']['effective_fps'], 30, delta=1)
            self.assertEqual(report['frames']['decoded_frames'], 60)
            self.assertGreater(report['frames']['unique_ratio'], 0.9)

    def test_wrong_expectations_and_corruption_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = self.make(tmp)
            self.assertEqual(media.verify(clip, expect_fps=60)['checks']['effective_fps'][:4], 'FAIL')
            self.assertEqual(media.verify(clip, expect_size=(640, 360))['checks']['resolution'][:4], 'FAIL')
            clip.write_bytes(clip.read_bytes()[:1500])
            self.assertEqual(media.verify(clip)['verdict'], 'FAIL')
            self.assertEqual(media.verify(Path(tmp) / 'nothing.mp4')['verdict'], 'FAIL')


class FakeService:
    """The documented engine contract (Defold 1.14.1 /openapi.json) as a small HTTP server; `mode` injects the failure cases."""

    def __init__(self):
        self.instance, self.op, self.state, self.file, self.mode = 'inst-1', 0, 'idle', None, 'ok'
        self.payload = b'FAKE-MP4-BYTES' * 100
        self.server = HTTPServer(('127.0.0.1', 0), self.handler())
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def status(self):
        pending = self.state in ('starting', 'stopping')
        done = self.state == 'complete'
        file = None
        if self.file:
            file = dict(self.file)
            if self.mode == 'file_pending':
                file.update(state='pending', sha256='')
        return {'instance_id': self.instance, 'operation_id': self.op, 'state': self.state, 'pending': pending, 'supported': True,
                'active': self.state == 'recording', 'finalized': done, 'audio': False, 'backend': 'openh264', 'format': 'mp4', 'codec': 'h264',
                'failure': '', 'width': 1280, 'height': 720, 'fps': 30, 'file': file}

    def handler(self):
        svc = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass

            def send(self, code, body=None, raw=None):
                data = raw if raw is not None else json.dumps(body if body is not None else {}).encode()
                self.send_response(code)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def error(self, code, name):
                self.send(code, {'error': {'code': name, 'message': name}})

            def body(self):
                n = int(self.headers.get('Content-Length', 0))
                return json.loads(self.rfile.read(n)) if n else {}

            def mutating_ok(self):
                if 'X-Recording-Instance' not in self.headers:
                    self.error(400, 'missing_instance');return False
                if self.headers['X-Recording-Instance'] != svc.instance:
                    self.error(410, 'stale_instance');return False
                return True

            def do_GET(self):
                if self.path == '/recording/capabilities':
                    self.send(200, {'version': 1, 'instance_id': svc.instance, 'supported': True, 'audio': False, 'backend': 'openh264', 'format': 'mp4', 'codec': 'h264',
                                    'minimum_platform_version': '', 'unsupported_reason': '', 'max_fps': 60})
                elif self.path == '/recording/status':
                    self.send(200, svc.status())
                elif self.path.startswith('/recording/files/'):
                    data = svc.payload if svc.mode != 'corrupt' else b'X' * len(svc.payload)
                    self.send(200, raw=data)
                else:
                    self.error(404, 'not_found')

            def do_POST(self):
                if not self.mutating_ok():
                    return
                body = self.body()
                if self.path == '/recording/start':
                    if svc.state in ('starting', 'recording', 'stopping'):
                        return self.error(409, 'busy')
                    svc.op += 1;svc.state = 'recording';svc.file = None
                    st = svc.status();st['state'] = 'starting';st['pending'] = True
                    self.send(202, st)
                elif self.path == '/recording/stop':
                    if body.get('operation_id') != svc.op:
                        return self.error(410, 'stale_operation')
                    svc.state = 'complete'
                    svc.file = {'id': 'f%d' % svc.op, 'url': '/recording/files/f%d' % svc.op, 'state': 'complete', 'size': len(svc.payload),
                                'sha256': hashlib.sha256(svc.payload).hexdigest()}
                    self.send(202, svc.status())

            def do_DELETE(self):
                if not self.mutating_ok():
                    return
                svc.file = None
                self.send(204, raw=b'')

        return H


class RecordingClientTests(unittest.TestCase):
    def setUp(self):
        self.svc = FakeService()
        self.client = RecordingClient(self.svc.port)
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.svc.server.shutdown()
        self.tmp.cleanup()

    def test_full_cycle_downloads_only_after_finalization_and_verifies(self):
        self.client.capabilities()
        op = self.client.start(fps=30)['operation_id']
        self.client.wait_active(op)
        self.client.stop(op)
        done = self.client.wait_finalized(op)
        receipt = self.client.download(done, Path(self.tmp.name) / 'a.mp4')
        self.assertTrue(receipt['verified'] and receipt['released'])
        self.assertEqual(hashlib.sha256((Path(self.tmp.name) / 'a.mp4').read_bytes()).hexdigest(), done['file']['sha256'])
        self.assertIsNone(self.svc.file, 'the service copy is released after verification')

    def test_mutation_needs_the_instance_header_and_a_current_one(self):
        with self.assertRaises(RecordingError):
            self.client.start()
        self.client.capabilities()
        self.svc.instance = 'inst-2'      # engine restarted: stale identity must not be reused
        with self.assertRaises(RecordingError) as caught:
            self.client.start()
        self.assertEqual(caught.exception.http, 410)

    def test_second_start_is_refused_and_never_stops_the_first(self):
        self.client.capabilities()
        op = self.client.start()['operation_id']
        with self.assertRaises(RecordingError) as caught:
            self.client.start()
        self.assertEqual(caught.exception.http, 409)
        self.assertEqual(self.client.status()['operation_id'], op)
        self.assertTrue(self.client.status()['active'])

    def test_stale_operation_stop_is_rejected(self):
        self.client.capabilities()
        op = self.client.start()['operation_id']
        with self.assertRaises(RecordingError) as caught:
            self.client.stop(op + 5)
        self.assertEqual(caught.exception.http, 410)

    def test_corrupt_download_is_rejected_and_quarantined(self):
        self.client.capabilities()
        op = self.client.start()['operation_id']
        self.client.stop(op)
        done = self.client.wait_finalized(op)
        self.svc.mode = 'corrupt'
        with self.assertRaises(RecordingError):
            self.client.download(done, Path(self.tmp.name) / 'b.mp4')
        self.assertFalse((Path(self.tmp.name) / 'b.mp4').exists())
        self.assertTrue((Path(self.tmp.name) / 'b.mp4.corrupt').exists())
        self.assertIsNotNone(self.svc.file, 'the service copy stays when verification failed')

    def test_state_complete_alone_is_not_a_finished_file(self):
        self.client.capabilities()
        op = self.client.start()['operation_id']
        self.client.stop(op)
        self.svc.mode = 'file_pending'
        with self.assertRaises(RecordingError):
            self.client.wait_finalized(op, timeout=.6)
        with self.assertRaises(RecordingError):
            self.client.download(self.client.status(), Path(self.tmp.name) / 'c.mp4')

    def test_fps_range_is_enforced_locally(self):
        self.client.capabilities()
        for bad in (0, 61):
            with self.assertRaises(ValueError):
                self.client.start(fps=bad)


class DapFramingTests(unittest.TestCase):
    def test_requests_events_and_split_frames(self):
        server = socket.socket()
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        port = server.getsockname()[1]

        def frame(message):
            body = json.dumps(message).encode()
            return b'Content-Length: %d\r\n\r\n' % len(body) + body

        def serve():
            conn, _ = server.accept()
            buf = b''
            while b'\r\n\r\n' not in buf:
                buf += conn.recv(4096)
            head, _, rest = buf.partition(b'\r\n\r\n')
            length = int(head.split(b':')[1])
            while len(rest) < length:
                rest += conn.recv(4096)
            request = json.loads(rest)
            event = frame({'type': 'event', 'event': 'output', 'body': {'output': 'hi'}})
            response = frame({'type': 'response', 'request_seq': request['seq'], 'success': True, 'command': request['command'], 'body': {'ok': 1}})
            conn.sendall(event + response[:7])       # an event first, the response split across two packets
            threading.Event().wait(.1)
            conn.sendall(response[7:])
            conn.close()

        threading.Thread(target=serve, daemon=True).start()
        client = dap.DapClient(port, connect_timeout=3)
        self.assertEqual(client.request('threads'), {'ok': 1})
        self.assertEqual(client.events[0]['event'], 'output')
        server.close()

    def test_failed_response_raises(self):
        server = socket.socket()
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        port = server.getsockname()[1]

        def serve():
            conn, _ = server.accept()
            buf = conn.recv(4096)
            seq = json.loads(buf.split(b'\r\n\r\n', 1)[1])['seq']
            body = json.dumps({'type': 'response', 'request_seq': seq, 'success': False, 'message': 'nope'}).encode()
            conn.sendall(b'Content-Length: %d\r\n\r\n' % len(body) + body)

        threading.Thread(target=serve, daemon=True).start()
        with self.assertRaises(dap.DapError):
            dap.DapClient(port, connect_timeout=3).request('evaluate')
        server.close()


class HelperTests(unittest.TestCase):
    def test_frame_summary_uses_window_medians(self):
        rows = [{'frames': 300, 'span_s': 5.0, 'p50_ms': 10.0, 'p95_ms': 14.0, 'p99_ms': 20.0, 'max_ms': 30.0},
                {'frames': 250, 'span_s': 5.0, 'p50_ms': 12.0, 'p95_ms': 18.0, 'p99_ms': 40.0, 'max_ms': 90.0},
                {'frames': 300, 'span_s': 5.0, 'p50_ms': 11.0, 'p95_ms': 15.0, 'p99_ms': 22.0, 'max_ms': 35.0}]
        summary = perf.summarize_frames(rows)
        self.assertEqual(summary['frames'], 850)
        self.assertAlmostEqual(summary['avg_fps'], 56.67, places=2)
        self.assertEqual(summary['median_frametime_ms'], 11.0)
        self.assertEqual(summary['worst_window_p99_ms'], 40.0)
        self.assertEqual(summary['max_frame_ms'], 90.0)
        self.assertIn('NOT MEASURED', perf.summarize_frames([])['note'])

    def test_perf_windows_select_by_wall_time(self):
        log = '\n'.join('DEBUG:SCRIPT: RR_PERF {"window":%d,"frames":5,"span_s":5.0,"p50_ms":1,"p95_ms":1,"p99_ms":1,"max_ms":1,"w":%d}' % (i, 100 + 5 * i) for i in range(1, 6))
        rows = perf.perf_windows(log, 110, 120)
        self.assertEqual([r['window'] for r in rows], [3, 4])

    def test_log_problems_ignore_only_the_known_socket_noise(self):
        text = 'ERROR:DLIB: x SOCKET: Unknown result code 19\nERROR:SCRIPT: boom\nWARNING:INPUT: no map\nINFO:ENGINE: ok'
        self.assertEqual(common.log_problems(text), ['ERROR:SCRIPT: boom', 'WARNING:INPUT: no map'])

    def test_rr_lines_parse_and_skip_garbage(self):
        log = 'DEBUG:SCRIPT: RR_REC {"event":"state","state":"STARTING"}\nDEBUG:SCRIPT: RR_REC {broken\nDEBUG:SCRIPT: RR_REC {"event":"state","state":"RECORDING"}'
        self.assertEqual([r['state'] for r in lua_scenarios.rr(log)], ['STARTING', 'RECORDING'])

    def test_release_string_counter(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / 'engine'
            binary.write_bytes(b'xx recording/start yy recording/start zz')
            self.assertEqual(release_check.strings_count(binary, 'recording/start'), 2)
            self.assertEqual(release_check.strings_count(binary, 'openh264'), 0)

    def test_capture_scenarios_cover_the_eight_briefs_and_state_their_limits(self):
        self.assertEqual(sorted(capture_studio.SCENARIOS), ['CAP-0%d' % i for i in range(1, 9)])
        cfg = capture_studio.configs_for(capture_studio.SCENARIOS['CAP-05'])
        self.assertIn('racing.weather_preset=snow', cfg)
        self.assertIn('racing.track=frostfire_run', cfg)
        self.assertTrue(any(c.startswith('racing.cap_plan=') for c in cfg))
        self.assertNotIn('racing.debug=1', cfg, 'no debug overlay in capture runs')
        self.assertIn('racing.qa_scenario=ai_pitstop', capture_studio.configs_for(capture_studio.SCENARIOS['CAP-06']))
        for spec in capture_studio.SCENARIOS.values():
            self.assertTrue(spec['note'])

    def test_engine_lock_refuses_a_second_holder_and_releases(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / 'engine.lock'
            first = common.acquire_engine_lock(lock)
            with self.assertRaises(common.Blocked):
                common.acquire_engine_lock(lock)
            first.close()
            common.acquire_engine_lock(lock).close()

    def test_netns_detection_reads_the_process_namespace_file(self):
        self.assertIsInstance(common.in_private_netns(), bool)


if __name__ == '__main__':
    unittest.main()
