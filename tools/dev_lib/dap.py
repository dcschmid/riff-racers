"""Minimal Debug Adapter Protocol client for the engine's native Lua DAP server (Defold 1.14.1).

Wire facts measured on the real engine (benchmarks/defold-1.14.1/probes and docs/engineering/sprint-6/02-dap-debugger.md):
`initialize` -> `attach` (its response only follows `configurationDone`) -> `initialized` event -> `setBreakpoints` ->
`configurationDone`. Source paths are project paths with a leading slash (`/game/core/race/manager.lua`).
"""
import json
import re
import socket
import time


class DapError(RuntimeError):
    pass


class DapClient:
    def __init__(self, port, address='127.0.0.1', connect_timeout=20, name='riff-dev'):
        self.name, self.seq, self.buf, self.events, self.transcript = name, 0, b'', [], []
        deadline = time.monotonic() + connect_timeout
        self.sock = None
        while self.sock is None:
            try:
                self.sock = socket.create_connection((address, port), timeout=2)
            except OSError:
                if time.monotonic() > deadline:
                    raise DapError('DAP port %s:%d never accepted a connection' % (address, port))
                time.sleep(.2)
        self.sock.settimeout(.5)
        self.attach_seq = None

    # ------------------------------------------------------------------ wire
    def _send(self, command, arguments=None):
        self.seq += 1
        body = json.dumps({'seq': self.seq, 'type': 'request', 'command': command, 'arguments': arguments or {}}).encode()
        self.sock.sendall(b'Content-Length: %d\r\n\r\n' % len(body) + body)
        self._note('>>', json.loads(body))
        return self.seq

    def _note(self, direction, message):
        if len(self.transcript) < 600:
            self.transcript.append([direction, message])

    def _read(self, timeout):
        end = time.monotonic() + timeout
        while True:
            match = re.match(rb'Content-Length: (\d+)\r\n\r\n', self.buf)
            if match and len(self.buf) >= match.end() + int(match[1]):
                body = self.buf[match.end():match.end() + int(match[1])]
                self.buf = self.buf[match.end() + int(match[1]):]
                message = json.loads(body)
                self._note('<<', message)
                return message
            if time.monotonic() > end:
                return None
            try:
                chunk = self.sock.recv(65536)
                if not chunk:
                    raise DapError('DAP connection closed by the engine')
                self.buf += chunk
            except socket.timeout:
                continue

    def request(self, command, arguments=None, timeout=10, check=True):
        seq = self._send(command, arguments)
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            message = self._read(max(.1, end - time.monotonic()))
            if message is None:
                continue
            if message.get('type') == 'event':
                self.events.append(message)
            elif message.get('type') == 'response' and message.get('request_seq') == seq:
                if check and not message.get('success'):
                    raise DapError('%s failed: %s' % (command, message.get('message') or message))
                return message.get('body') or {}
        raise DapError('%s: no response within %ss' % (command, timeout))

    def wait_event(self, name, timeout=15):
        for index, event in enumerate(self.events):
            if event.get('event') == name:
                return self.events.pop(index).get('body') or {}
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            message = self._read(max(.1, end - time.monotonic()))
            if message and message.get('type') == 'event':
                if message.get('event') == name:
                    return message.get('body') or {}
                self.events.append(message)
            elif message and message.get('type') == 'response' and message.get('request_seq') == self.attach_seq:
                self.attach_response = message
        raise DapError('event %s did not arrive within %ss' % (name, timeout))

    # ------------------------------------------------------------------ session
    def handshake(self, breakpoints=None):
        """initialize + attach + (breakpoints per source path) + configurationDone. Returns the adapter capabilities."""
        caps = self.request('initialize', {'clientID': self.name, 'adapterID': 'defold', 'linesStartAt1': True, 'columnsStartAt1': True, 'pathFormat': 'path'})
        self.attach_seq = self._send('attach', {})
        self.wait_event('initialized', 10)
        verified = {}
        for path, specs in (breakpoints or {}).items():
            verified[path] = self.set_breakpoints(path, specs)
        self.request('configurationDone')
        return {'capabilities': caps, 'breakpoints': verified}

    def set_breakpoints(self, path, specs):
        body = self.request('setBreakpoints', {'source': {'path': path}, 'breakpoints': [s if isinstance(s, dict) else {'line': s} for s in specs]})
        return body.get('breakpoints', [])

    def wait_stopped(self, timeout=30):
        return self.wait_event('stopped', timeout)

    def stack(self, thread_id, levels=12):
        return self.request('stackTrace', {'threadId': thread_id, 'startFrame': 0, 'levels': levels}).get('stackFrames', [])

    def locals(self, frame_id, limit=30):
        out = {}
        for scope in self.request('scopes', {'frameId': frame_id}).get('scopes', []):
            rows = self.request('variables', {'variablesReference': scope['variablesReference']}).get('variables', [])
            out[scope.get('name')] = {row['name']: row.get('value') for row in rows[:limit]}
        return out

    def evaluate(self, frame_id, expression, context='repl'):
        return self.request('evaluate', {'frameId': frame_id, 'expression': expression, 'context': context}).get('result')

    def threads(self):
        return self.request('threads').get('threads', [])

    def step(self, kind, thread_id):
        """kind: next | stepIn | stepOut. Returns the following stop event."""
        self.request(kind, {'threadId': thread_id})
        return self.wait_stopped(15)

    def resume(self, thread_id):
        self.request('continue', {'threadId': thread_id}, check=False)

    def pause(self, thread_id=1):
        self.request('pause', {'threadId': thread_id}, check=False)
        return self.wait_stopped(15)

    def disconnect(self):
        try:
            self._send('disconnect', {})
            self._read(1)
        except (OSError, DapError):
            pass
        finally:
            try:
                self.sock.close()
            except OSError:
                pass

    def top_frame(self, stopped):
        frames = self.stack(stopped['threadId'])
        return frames[0], frames
