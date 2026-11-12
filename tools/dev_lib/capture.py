"""One native recording through the engine HTTP service, from preflight to a verified MP4 and a receipt (capture.json).

The workflow of docs/engineering/sprint-6/05-engine-http-recording.md: discover -> capability -> preflight -> start (async) -> active ->
record -> stop (async) -> wait for finalization -> download -> verify size + SHA-256 -> release -> ffprobe/ffmpeg evidence -> receipt.
At most one recording exists; a recording that is not ours (state not idle) is never stopped.
"""
import shutil
import time
from pathlib import Path

from . import media
from .common import Blocked, sha256_file, write_json
from .recording import RecordingClient, RecordingError

MIN_FREE_BYTES = 1 << 30      # 1 GiB: a minute of 1280x720 H.264 is a few MB, but never start a capture into a nearly full disk


def preflight(client, out_dir):
    caps = client.capabilities()
    if not caps.get('supported'):
        raise Blocked('recording not supported by this engine: %s' % caps.get('unsupported_reason'))
    status = client.status()
    if status.get('pending') or status.get('active'):
        raise RecordingError('another recording is %s (operation %s): not touching it' % (status['state'], status['operation_id']))
    out_dir.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(out_dir).free
    if free < MIN_FREE_BYTES:
        raise Blocked('only %d MiB free in %s' % (free >> 20, out_dir))
    probe = out_dir / '.write-test'
    probe.write_bytes(b'x')
    probe.unlink()
    return caps, free


def record(engine, seconds, fps, out_dir, name, during=None, expect_size=None, keep_service_copy=False):
    """Returns the receipt dict (also written to <out_dir>/<name>.capture.json)."""
    out_dir = Path(out_dir)
    client = RecordingClient(engine.port)
    caps, free = preflight(client, out_dir)
    receipt = {'name': name, 'requested': {'fps': fps, 'audio': False, 'seconds': seconds}, 'capabilities': caps, 'free_bytes_before': free}
    t0 = time.monotonic()
    started = client.start(fps=fps, audio=False)
    op = started['operation_id']
    receipt['operation_id'] = op
    active = client.wait_active(op)
    receipt['start_latency_s'] = round(time.monotonic() - t0, 3)
    receipt['active_status'] = {k: active[k] for k in ('width', 'height', 'fps', 'audio', 'backend', 'codec')}
    t_rec = time.monotonic()
    while time.monotonic() - t_rec < seconds:
        if during:
            during(time.monotonic() - t_rec)
        time.sleep(.1)
        status = client.status()
        if status['operation_id'] != op or not status['active']:
            receipt['ended_early'] = {'state': status['state'], 'failure': status.get('failure')}
            break
    receipt['recorded_wall_s'] = round(time.monotonic() - t_rec, 3)
    if 'ended_early' not in receipt:
        client.stop(op)
    t_stop = time.monotonic()
    done = client.wait_finalized(op)
    receipt['finalize_s'] = round(time.monotonic() - t_stop, 3)
    receipt['final_status'] = done
    target = out_dir / (name + '.mp4')
    if target.exists():
        raise RecordingError('refusing to overwrite ' + str(target))
    receipt['download'] = client.download(done, target, release=not keep_service_copy)
    receipt['media'] = media.verify(target, expect_fps=fps, expect_size=expect_size or (done['width'], done['height']))
    receipt['sha256_local'] = sha256_file(target)
    receipt['status_after'] = client.status()
    write_json(out_dir / (name + '.capture.json'), receipt)
    return receipt
