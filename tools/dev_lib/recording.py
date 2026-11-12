"""Client for the Defold 1.14.1 engine's native recording service (HTTP), for development tools and QA scripts.

Contract (engine /openapi.json, docs/engineering/sprint-6/05-engine-http-recording.md): every mutating call carries the
`X-Recording-Instance` of /recording/capabilities; start answers 202 and returns the status with an `operation_id`; stop needs that
operation id; the MP4 may only be fetched once `pending` is false, `finalized` is true and `file.state` is `complete`; the download is verified
against `file.size` and `file.sha256` before the service's copy is released with DELETE.
"""
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from .common import sha256_file


class RecordingError(RuntimeError):
    def __init__(self, message, http=None, code=None):
        super().__init__(message)
        self.http, self.code = http, code


class RecordingClient:
    def __init__(self, port, host='127.0.0.1'):
        self.base = 'http://%s:%d' % (host, port)
        self.instance = None

    # ------------------------------------------------------------------ transport
    def _call(self, method, path, body=None, headers=None, raw=False, timeout=15):
        data = json.dumps(body).encode() if body is not None else None
        head = {'Content-Type': 'application/json'} if body is not None else {}
        head.update(headers or {})
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=head)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = response.read()
                return response.status, (payload if raw else (json.loads(payload) if payload else {}))
        except urllib.error.HTTPError as error:
            text = error.read()
            try:
                detail = json.loads(text).get('error', {})
            except ValueError:
                detail = {'message': text[:200].decode(errors='replace')}
            raise RecordingError('HTTP %d %s: %s' % (error.code, detail.get('code', ''), detail.get('message', '')), error.code, detail.get('code'))

    def _mutating(self, method, path, body=None):
        if not self.instance:
            raise RecordingError('capabilities() must run first: no X-Recording-Instance known')
        return self._call(method, path, body, {'X-Recording-Instance': self.instance})

    # ------------------------------------------------------------------ API
    def capabilities(self):
        _, caps = self._call('GET', '/recording/capabilities')
        self.instance = caps['instance_id']
        return caps

    def status(self):
        return self._call('GET', '/recording/status', headers={'X-Recording-Instance': self.instance} if self.instance else None)[1]

    def start(self, fps=30, audio=False):
        if not 1 <= fps <= 60:
            raise ValueError('fps must be 1..60')
        _, status = self._mutating('POST', '/recording/start', {'fps': fps, 'audio': bool(audio)})
        return status

    def stop(self, operation_id):
        return self._mutating('POST', '/recording/stop', {'operation_id': operation_id})[1]

    def wait(self, predicate, timeout, what):
        deadline = time.monotonic() + timeout
        last = None
        while time.monotonic() < deadline:
            last = self.status()
            if last.get('state') == 'failed':
                raise RecordingError('recording failed: %s' % last.get('failure'))
            if predicate(last):
                return last
            time.sleep(.1)
        raise RecordingError('timed out waiting for %s (last state %s)' % (what, (last or {}).get('state')))

    def wait_active(self, operation_id, timeout=20):
        def ready(s):
            if s['operation_id'] != operation_id:
                raise RecordingError('operation id changed from %s to %s: another controller took over' % (operation_id, s['operation_id']))
            return not s['pending'] and s['active']
        return self.wait(ready, timeout, 'recording to become active')

    def wait_finalized(self, operation_id, timeout=60):
        def ready(s):
            if s['operation_id'] != operation_id:
                raise RecordingError('operation id changed from %s to %s' % (operation_id, s['operation_id']))
            return not s['pending'] and s['finalized'] and (s.get('file') or {}).get('state') == 'complete'
        return self.wait(ready, timeout, 'MP4 finalization (pending false, finalized true, file complete)')

    def download(self, status, dest, release=True):
        """Fetch the finalized MP4, verify size and SHA-256 against the service's receipt, then release the service copy."""
        file = status.get('file') or {}
        if file.get('state') != 'complete' or not status.get('finalized') or status.get('pending'):
            raise RecordingError('refusing to download: the recording is not finalized and complete')
        _, payload = self._call('GET', file['url'], headers={'X-Recording-Instance': self.instance}, raw=True, timeout=120)
        dest = Path(dest)
        dest.write_bytes(payload)
        problems = []
        if len(payload) != file['size']:
            problems.append('size %d != receipt %d' % (len(payload), file['size']))
        if sha256_file(dest) != file['sha256']:
            problems.append('sha256 differs from the receipt')
        if problems:
            dest.rename(dest.with_suffix('.mp4.corrupt'))
            raise RecordingError('download verification failed: ' + '; '.join(problems))
        if release:
            self._mutating('DELETE', file['url'])
        return {'path': str(dest), 'size': file['size'], 'sha256': file['sha256'], 'verified': True, 'released': release}
