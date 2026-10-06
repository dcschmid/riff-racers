#!/usr/bin/env python3
"""Signed loopback fixtures. All keys, installation and mock saves live in /tmp."""
import argparse
import functools
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import zipfile
import ssl
import datetime
import ipaddress
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
sys.path.insert(0, str(Path(__file__).resolve().parent))
from release import packaging
from release.prepare_update import sign
from release.versioning import ROOT, dump


class QuietServer(http.server.SimpleHTTPRequestHandler):
    interrupt = False
    def log_message(self, *args): pass
    def copyfile(self, source, outputfile):
        if self.interrupt and '/packages/' in self.path:
            outputfile.write(source.read(32));self.close_connection=True
        else: super().copyfile(source,outputfile)


def fixture(path, version, channel='stable', broken=False, save_version=4):
    path.mkdir(parents=True)
    for name in ('game.projectc', 'game.arci', 'game.arcd', 'game.dmanifest'): (path / name).write_bytes(b'fixture')
    (path / 'build-info.txt').write_text(f'GAME_VERSION={version}\nSAVE_VERSION={save_version}\nBUILD_CHANNEL={channel}\nDISTRIBUTION=standalone\n')
    # Real executable process, with deliberately broken startup available for recovery tests.
    source = path / 'fixture.c';source.write_text('int main(void) { return 0; }\n')
    subprocess.run(['cc', str(source), '-o', str(path / 'RIFFRACERS.x86_64')], check=True)
    shutil.copy2(path / 'RIFFRACERS.x86_64', path / 'RIFFRACERS.opengl.x86_64');source.unlink()
    (path / 'riff-racers').write_text('#!/usr/bin/env python3\nimport sys,time\nfrom pathlib import Path\nv=dict(a.removeprefix("--config=").split("=",1) for a in sys.argv[1:])\n' + ('sys.exit(1)\n' if broken else f'Path(v["launcher.session_dir"]).joinpath("ready").write_text(v["launcher.session_token"]+" {version} {save_version}")\ntime.sleep(.5)\n'))
    (path / 'riff-racers').chmod(0o755)


def run_suite(binary, work, real=False):
    server_root = work / 'server';server_root.mkdir(); install = work / 'install';install.mkdir()
    saves = work / 'saves/preferences';saves.parent.mkdir();saves.write_bytes(b'player progression must survive')
    before_save = saves.read_bytes();key = Ed25519PrivateKey.generate()
    handler = functools.partial(QuietServer, directory=str(server_root))
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler);threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_port}'
    config = work / 'config.json';dump(config, dict(offline=False, base_url=base, keys={'test':key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw).hex()}))
    env = os.environ.copy();env['XDG_STATE_HOME'] = str(work / 'state');env['XDG_DATA_HOME'] = str(work / 'saves')
    command = [str(binary), '--root', str(install), '--config', str(config)]
    def run(*args, success=True):
        result = subprocess.run(command + list(args), env=env, text=True, capture_output=True, timeout=45)
        assert (result.returncode == 0) == success, result.stdout + result.stderr
        assert saves.read_bytes() == before_save
        return result
    def state(): return json.loads((install / 'launcher-data/install.json').read_text())
    def release(version, channel='stable', broken=False, save_version=4):
        bundle = work / ('bundle-' + version + '-' + channel)
        if real: raise RuntimeError('Real-game fixtures must be supplied by isolated release builds')
        fixture(bundle, version, channel, broken, save_version)
        artifact = packaging.package(bundle, server_root / 'packages' / packaging.filename(version, channel, 'linux'), 1700000000, 'linux')
        artifact.update(distribution='standalone',url=base+'/packages/'+artifact['filename'])
        manifest = dict(schema_version=1,game='Riff Racers',version=version,save_version=save_version,channel=channel,mandatory=False,notes=['Local signed fixture'],platforms={'linux-x86_64':artifact})
        return bundle,manifest
    def publish(m, signed=True):
        path = server_root / m['channel'] / 'latest.json';dump(path,m)
        signer = key if signed else Ed25519PrivateKey.generate()
        dump(path.with_suffix('.json.sig'), dict(schema_version=1,signatures=[sign(path.read_bytes(),signer,'test')]))
    old, m0 = release('0.1.0');new,m1 = release('0.1.1')
    a0 = m0['platforms']['linux-x86_64'];shutil.copytree(old,install/'app/versions'/a0['sha256'])
    receipt = dict(version='0.1.0',save_version=4,channel='stable',artifact=a0)
    dump(install/'launcher-data/install.json',dict(schema_version=1,current=receipt,previous=None,pending=False,save_watermark=4))
    baseline = (install/'launcher-data/install.json').read_bytes()
    def failure(m, **kwargs):
        publish(m, **kwargs);result=run('--update',success=False);assert (install/'launcher-data/install.json').read_bytes()==baseline
        return result.stdout+result.stderr
    run('--check',success=False) # 404
    failure(m1,signed=False)
    bad=json.loads(json.dumps(m1));bad['schema_version']=99;failure(bad)
    bad=json.loads(json.dumps(m1));bad['platforms']['linux-x86_64']['sha256']='0'*64;failure(bad)
    publish(m1);(server_root/'stable/latest.json').write_text('invalid JSON');run('--check',success=False)
    latest=server_root/'stable/latest.json';dump(latest.with_suffix('.json.sig'),dict(schema_version=1,signatures=[sign(latest.read_bytes(),key,'test')]))
    result=run('--check',success=False);assert 'JSON' in result.stderr or 'expected value' in result.stderr
    publish(m1);(server_root/'stable/latest.json').write_bytes((server_root/'stable/latest.json').read_bytes()+b' ');run('--check',success=False)
    # HTTPS must keep certificate verification enabled even in local-test builds.
    subject=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'localhost')]);now=datetime.datetime.now(datetime.timezone.utc)
    cert=x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1)).not_valid_after(now+datetime.timedelta(days=1)).add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False).sign(key,None)
    cert_path=work/'tls-cert.pem';cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    tls_key=work/'tls-key.pem';tls_key.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));tls_key.chmod(0o600)
    tls=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler);context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(cert_path,tls_key);tls.socket=context.wrap_socket(tls.socket,server_side=True)
    threading.Thread(target=tls.serve_forever,daemon=True).start()
    trusted=json.loads(config.read_text());dump(config,dict(trusted,base_url=f'https://127.0.0.1:{tls.server_port}'))
    try:
        error=run('--check',success=False);assert 'Could not connect' in error.stderr;assert (install/'launcher-data/install.json').read_bytes()==baseline
    finally: tls.shutdown();tls.server_close();dump(config,trusted)
    settings=install/'launcher-data/settings.json';settings.unlink(missing_ok=True)
    publish(m0);run('--check');run('--update',success=False) # already installed
    publish(m1)
    for phase in ('space','permission','download','extract','journal','pointer'):
        env['RR_TEST_FAILURE']=phase;run('--update',success=False);env.pop('RR_TEST_FAILURE')
        assert (install/'launcher-data/install.json').read_bytes()==baseline
        run('--status');shutil.rmtree(install/'app/versions'/m1['platforms']['linux-x86_64']['sha256'],ignore_errors=True)
    QuietServer.interrupt=True;run('--update',success=False);QuietServer.interrupt=False
    import fcntl
    with (install/'launcher-data/game.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);run('--update',success=False)
    root=install/'app/versions'/a0['sha256'];source=work/'sleep.c';source.write_text('#include <unistd.h>\nint main(void){sleep(20);return 0;}\n')
    subprocess.run(['cc',str(source),'-o',str(root/'running-test')],check=True)
    child=subprocess.Popen([str(root/'running-test')])
    try: run('--update',success=False)
    finally: child.terminate();child.wait();(root/'running-test').unlink()
    missing=work/'missing';shutil.copytree(new,missing);(missing/'riff-racers').unlink()
    bad=json.loads(json.dumps(m1));a=packaging.package(missing,server_root/'packages'/m1['platforms']['linux-x86_64']['filename'],1700000000,'linux');a.update(distribution='standalone',url=m1['platforms']['linux-x86_64']['url']);bad['platforms']['linux-x86_64']=a;failure(bad)
    # Signed hostile archives must still fail extraction without changing current.
    for entries, error in [(['RiffRacers/../evil'],'Unsafe'),(['/absolute'],'Unsafe'),(['RiffRacers/link'],'link or special'),(['RiffRacers/CON.txt'],'Reserved'),(['RiffRacers/a','RiffRacers/A'],'Duplicate')]:
        bad=json.loads(json.dumps(m1));a=bad['platforms']['linux-x86_64'];p=server_root/'packages'/a['filename']
        with zipfile.ZipFile(p,'w') as z:
            for entry in entries:
                item=zipfile.ZipInfo(entry);item.create_system=3;item.external_attr=(0o120777 if entry.endswith('/link') else 0o100644)<<16;z.writestr(item,b'bad')
        a.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size,unpacked_size=3*len(entries),file_count=len(entries));assert error in failure(bad)
    bad=json.loads(json.dumps(m1));a=bad['platforms']['linux-x86_64'];p=server_root/'packages'/a['filename'];p.write_bytes(b'not a zip archive')
    a.update(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),size=p.stat().st_size);error=failure(bad);assert 'zip' in error.lower(),error
    # Restore the complete valid package and perform 0.1.0 -> 0.1.1.
    a1=packaging.package(new,server_root/'packages'/m1['platforms']['linux-x86_64']['filename'],1700000000,'linux');a1.update(distribution='standalone',url=m1['platforms']['linux-x86_64']['url']);m1['platforms']['linux-x86_64']=a1
    publish(m1);run('--update');assert state()['current']['version']=='0.1.1' and state()['pending'];run('--launch');assert not state()['pending']
    # Emulate a torn pointer with its already durable pre-activation journal.
    healthy=(install/'launcher-data/install.json').read_bytes();journal=install/'launcher-data/transaction.json';journal.write_bytes(baseline)
    (install/'launcher-data/install.json').write_text('torn pointer');run('--status');assert state()['current']['version']=='0.1.0';assert not journal.exists()
    (install/'launcher-data/install.json').write_bytes(healthy)
    run('--check');run('--update',success=False)
    publish(m0);run('--check',success=False) # authenticated replay after newer version seen
    broken,mb=release('0.1.2',broken=True);publish(mb);run('--update');run('--launch',success=False);assert state()['pending']
    known=state();known['pending']=False;dump(install/'launcher-data/install.json',known)
    assert 'exited unexpectedly' in run('--launch',success=False).stderr
    known['pending']=True;dump(install/'launcher-data/install.json',known)
    run('--restore',success=False);run('--restore','--confirm-restore');assert state()['current']['version']=='0.1.1';run('--launch')
    run('--channel','beta','--check',success=False);_,beta=release('0.2.0-beta.1','beta',save_version=5);publish(beta);run('--channel','beta','--confirm-channel','--update');run('--launch');assert state()['save_watermark']==5
    _,stable=release('0.1.3');publish(stable);run('--channel','stable','--confirm-channel','--update',success=False);run('--update','--confirm-downgrade');run('--launch');assert state()['current']['version']=='0.1.3'
    _,stable=release('0.3.0');publish(stable)
    assert 'below the previously started schema' in run('--update',success=False).stderr
    run('--update','--confirm-downgrade');run('--launch')
    server.shutdown();server.server_close();run('--check',success=False);run('--launch') # no network never prevents play
    print('PASS: signed 0.1.0 -> 0.1.1, offline play, tampering, schema, hashes, hostile ZIPs, first-boot recovery, rollback, Beta -> Stable confirmation; save bytes unchanged')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--fixtures',action='store_true');parser.add_argument('--real-game',action='store_true');parser.add_argument('--reuse-builds',type=Path,help='Explicit real-game retry using locally built version directories');args=parser.parse_args()
    if args.reuse_builds and not args.real_game: parser.error('--reuse-builds requires --real-game')
    subprocess.run(['cargo','build','--locked','--manifest-path',str(ROOT/'launcher/Cargo.toml'),'--no-default-features','--features','local-test'],check=True)
    with tempfile.TemporaryDirectory(prefix='riff-updater-test-') as directory:
        binary=ROOT/'launcher/target/debug/riff-racers-launcher'
        if args.real_game:
            import updater_real;updater_real.run(binary,Path(directory),args.reuse_builds.resolve() if args.reuse_builds else None)
        else: run_suite(binary,Path(directory))


if __name__=='__main__': main()
