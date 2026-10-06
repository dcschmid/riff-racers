#!/usr/bin/env python3
"""Native Linux UI QA on a private Xvfb display; requires a local-test UI binary."""
import argparse
import ctypes
import functools
import http.server
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from updater_test import fixture
from release import packaging
from release.prepare_update import sign
from release.versioning import ROOT, dump


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def copyfile(self, source, dest):
        while data := source.read(65536):
            dest.write(data);dest.flush()
            if '/packages/' in self.path: time.sleep(.04)


def wait(predicate, timeout=20):
    start=time.monotonic()
    while time.monotonic()-start<timeout:
        if predicate(): return
        time.sleep(.1)
    raise AssertionError('Native UI did not complete the expected action')


def run(binary, work):
    evidence=ROOT/'build/evidence/launcher';evidence.mkdir(parents=True,exist_ok=True)
    server_root=work/'server';server_root.mkdir();install=work/'install';install.mkdir()
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(server_root)))
    threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
    key=Ed25519PrivateKey.generate();config=work/'config.json'
    dump(config,dict(offline=False,base_url=base,keys={'test':key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()}))
    releases={}
    for version in ('0.1.0','0.1.1'):
        bundle=work/version;fixture(bundle,version)
        entry=bundle/'riff-racers';entry.write_text(entry.read_text().replace('time.sleep(.5)','time.sleep(2)\nPath(v["launcher.session_dir"]).joinpath("check").write_text(v["launcher.session_token"])\ntime.sleep(12)'))
        (bundle/'padding.bin').write_bytes(os.urandom(3*1024*1024))
        artifact=packaging.package(bundle,server_root/'packages'/packaging.filename(version,'stable','linux'),1700000000,'linux')
        artifact.update(distribution='standalone',url=base+'/packages/'+artifact['filename']);releases[version]=(bundle,artifact)
    old,a0=releases['0.1.0'];import shutil;shutil.copytree(old,install/'app/versions'/a0['sha256'])
    dump(install/'launcher-data/install.json',dict(schema_version=1,current=dict(version='0.1.0',save_version=4,channel='stable',artifact=a0),previous=None,pending=False,save_watermark=4))
    dump(install/'launcher-data/settings.json',dict(channel='stable',auto_check=True,auto_launch=False,highest={}))
    _,a1=releases['0.1.1'];latest=server_root/'stable/latest.json'
    dump(latest,dict(schema_version=1,game='Riff Racers',version='0.1.1',save_version=4,channel='stable',mandatory=False,notes=['NEW · Local signed test release','FIXED · Safe updates and recovery'],platforms={'linux-x86_64':a1}))
    dump(latest.with_suffix('.json.sig'),dict(schema_version=1,signatures=[sign(latest.read_bytes(),key,'test')]))
    save=work/'saves/progression';save.parent.mkdir();save.write_bytes(b'untouched player progression')
    xvfb=subprocess.Popen(['Xvfb','-displayfd','1','-screen','0','800x800x24','-nolisten','tcp'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    display=':'+xvfb.stdout.readline().strip();env=dict(os.environ,DISPLAY=display,SLINT_BACKEND='winit-software',SLINT_SCALE_FACTOR='1',XDG_STATE_HOME=str(work/'state'),XDG_DATA_HOME=str(work/'saves'))
    log=(evidence/'ui.log').open('w');process=subprocess.Popen([str(binary),'--root',str(install),'--config',str(config)],env=env,stdout=log,stderr=log)
    x11=ctypes.CDLL('libX11.so.6');xtst=ctypes.CDLL('libXtst.so.6');x11.XOpenDisplay.restype=ctypes.c_void_p
    x11.XSetInputFocus.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong]
    x11.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong];x11.XKeysymToKeycode.restype=ctypes.c_uint
    x11.XFlush.argtypes=[ctypes.c_void_p]
    xtst.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    xtst.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong]
    xtst.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
    connection=x11.XOpenDisplay(display.encode())
    def windows(): return subprocess.check_output(['xwininfo','-display',display,'-root','-tree'],text=True)
    def mapped():
        match=re.search(r'(0x[0-9a-f]+) "Riff Racers Launcher"',windows())
        return bool(match and 'Map State: IsViewable' in subprocess.check_output(['xwininfo','-display',display,'-id',match[1]],text=True))
    def state(): return json.loads((install/'launcher-data/install.json').read_text())
    def screenshot(name):
        subprocess.run(['import','-display',display,'-window',window,str(evidence/(name+'.png'))],check=True)
    def keypress(symbol,shift=False):
        shiftcode=x11.XKeysymToKeycode(connection,0xffe1);code=x11.XKeysymToKeycode(connection,symbol)
        if shift: xtst.XTestFakeKeyEvent(connection,shiftcode,1,0)
        xtst.XTestFakeKeyEvent(connection,code,1,0);xtst.XTestFakeKeyEvent(connection,code,0,0)
        if shift: xtst.XTestFakeKeyEvent(connection,shiftcode,0,0)
        x11.XFlush(connection);time.sleep(.15)
    def click(x,y):
        xtst.XTestFakeMotionEvent(connection,-1,x,y,0);xtst.XTestFakeButtonEvent(connection,1,1,0);xtst.XTestFakeButtonEvent(connection,1,0,0);x11.XFlush(connection);time.sleep(.3)
    try:
        wait(mapped);window=re.search(r'(0x[0-9a-f]+) "Riff Racers Launcher"',windows())[1]
        x11.XSetInputFocus(connection,int(window,16),2,0);x11.XFlush(connection)
        wait(lambda:(work/'state/riff-racers-launcher/launcher.log').exists() and 'authenticated update check' in (work/'state/riff-racers-launcher/launcher.log').read_text());time.sleep(.5)
        screenshot('available');print('Native signed update screen displayed',flush=True)
        for _ in range(3): keypress(0xff09)
        keypress(0xff0d);time.sleep(.5);screenshot('download')
        wait(lambda:state()['current']['version']=='0.1.1');assert state()['pending'];time.sleep(.5);screenshot('installed')
        click(310,576);screenshot('about');click(310,576)
        click(36,470);click(310,394);screenshot('restore-action');wait(lambda:state()['current']['version']=='0.1.0');screenshot('restored')
        # A fresh recovery window gives keyboard focus a predictable starting point.
        process.terminate();process.wait(timeout=10)
        process=subprocess.Popen([str(binary),'--root',str(install),'--config',str(config)],env=env,stdout=log,stderr=log)
        wait(mapped);window=re.search(r'(0x[0-9a-f]+) "Riff Racers Launcher"',windows())[1]
        x11.XSetInputFocus(connection,int(window,16),2,0);x11.XFlush(connection);time.sleep(.5)
        keypress(0xff09);keypress(0xff0d)
        wait(lambda:any((work/'state/riff-racers-launcher').glob('session-*/check')) or 'game started' in (work/'state/riff-racers-launcher/launcher.log').read_text())
        time.sleep(3);screenshot('game-check');click(540,347);screenshot('running-lock')
        assert state()['current']['version']=='0.1.0'
        rss=next(line for line in Path('/proc',str(process.pid),'status').read_text().splitlines() if line.startswith('VmRSS:'));print('Supervisor '+rss,flush=True)
        wait(lambda:not state()['pending']);time.sleep(5)
        server.shutdown();server.server_close();click(340,347);time.sleep(6);screenshot('offline')
        assert save.read_bytes()==b'untouched player progression'
        print('PASS: native keyboard update/Play, mouse About/confirmed restore, game-requested update check, running-game lock, offline UI and untouched saves',flush=True)
    finally:
        supervisor=work/'state/riff-racers-launcher/launcher.log'
        if supervisor.exists(): (evidence/'supervisor.log').write_text(supervisor.read_text())
        process.terminate();process.wait(timeout=10);log.close();xvfb.terminate();xvfb.wait(timeout=10)
        server.shutdown();server.server_close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--binary',type=Path,default=ROOT/'launcher/target/debug/riff-racers-launcher');args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='riff-launcher-ui-') as temporary:run(args.binary.resolve(),Path(temporary))
