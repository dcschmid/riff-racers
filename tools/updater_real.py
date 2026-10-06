"""Build two isolated full game snapshots and exercise the real startup handshake."""
import functools
import http.server
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from release.versioning import ROOT, dump
from release.prepare_update import sign
from release import packaging


def run(binary, work, reuse=None):
    releases={}
    for version in ('0.1.0','0.1.1'):
        if reuse and (reuse/version/'manifests/release.json').is_file():
            output=reuse/version
            releases[version]=(output,json.loads((output/'manifests/release.json').read_text()))
            print('Reusing explicitly selected local release '+version,flush=True)
            continue
        snapshot=work/('source-'+version)
        shutil.copytree(ROOT,snapshot,ignore=shutil.ignore_patterns('.git','.cache','build','dist','target','__pycache__','.venv','.venv-updater','node_modules'))
        (snapshot/'.cache').symlink_to(ROOT/'.cache',target_is_directory=True)
        source=snapshot/'game/core/version.lua';source.write_text(source.read_text().replace('GAME_VERSION = "0.1.0"','GAME_VERSION = "'+version+'"'))
        log=ROOT/'build'/('updater-real-'+version+'-build.log')
        with log.open('w') as output:
            subprocess.run([str(snapshot/'scripts/build-release.sh'),version,'stable','linux','--distribution','standalone'],cwd=snapshot,stdout=output,stderr=subprocess.STDOUT,check=True)
        output=snapshot/'dist/stable'/version
        retained=ROOT/'build/updater-real-artifacts'/version
        if retained.exists(): shutil.rmtree(retained)
        shutil.copytree(output,retained)
        output=retained
        releases[version]=(output,json.loads((output/'manifests/release.json').read_text()))
    server_root=work/'server';server_root.mkdir();install=work/'install';install.mkdir()
    handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(server_root))
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}';key=Ed25519PrivateKey.generate()
    config=work/'config.json';dump(config,dict(offline=False,base_url=base,keys={'test':key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()}))
    (work/'saves').mkdir(exist_ok=True)
    env=os.environ.copy();env['XDG_STATE_HOME']=str(work/'state');env['XDG_DATA_HOME']=str(work/'saves');env['RR_TEST_GAME_SECONDS']='12'
    def launch(*args, success=True):
        result=subprocess.run([str(binary),'--root',str(install),'--config',str(config),*args],env=env,capture_output=True,text=True,timeout=40)
        assert (result.returncode==0)==success,result.stdout+result.stderr
    def publish(manifest, output):
        artifact=manifest['platforms']['linux-x86_64'];artifact['url']=base+'/packages/'+artifact['filename']
        path=server_root/'packages'/artifact['filename'];path.parent.mkdir(exist_ok=True);shutil.copy2(output/'packages'/artifact['filename'],path)
        latest=server_root/'stable/latest.json';dump(latest,manifest);dump(latest.with_suffix('.json.sig'),dict(schema_version=1,signatures=[sign(latest.read_bytes(),key,'test')]))
    output,m0=releases['0.1.0'];a0=m0['platforms']['linux-x86_64'];shutil.copytree(output/'linux/RiffRacers',install/'app/versions'/a0['sha256'])
    dump(install/'launcher-data/install.json',dict(schema_version=1,current=dict(version='0.1.0',save_version=4,channel='stable',artifact=a0),previous=None,pending=True,save_watermark=4))
    launch('--launch');assert not json.loads((install/'launcher-data/install.json').read_text())['pending'],'Real 0.1.0 startup did not become healthy'
    save=work/'saves/riff_racers/preferences'
    assert save.is_file(),'Expected real user save not created';saved=save.read_bytes()
    output,m1=releases['0.1.1'];publish(m1,output);launch('--update');launch('--launch')
    state=json.loads((install/'launcher-data/install.json').read_text());assert state['current']['version']=='0.1.1' and not state['pending'];assert save.read_bytes()==saved
    bundle=work/'broken-game';shutil.copytree(output/'linux/RiffRacers',bundle)
    source=work/'broken.c';source.write_text('int main(void){return 1;}\n')
    for engine in bundle.glob('*.x86_64'): subprocess.run(['cc',str(source),'-o',str(engine)],check=True)
    info=bundle/'build-info.txt';info.write_text(info.read_text().replace('GAME_VERSION=0.1.1','GAME_VERSION=0.1.2'))
    name=packaging.filename('0.1.2','stable','linux');artifact=packaging.package(bundle,server_root/'packages'/name,1700000000,'linux');artifact.update(distribution='standalone',url=base+'/packages/'+name)
    broken=dict(m1,version='0.1.2',platforms={'linux-x86_64':artifact});latest=server_root/'stable/latest.json';dump(latest,broken);dump(latest.with_suffix('.json.sig'),dict(schema_version=1,signatures=[sign(latest.read_bytes(),key,'test')]))
    launch('--update');launch('--launch',success=False);assert json.loads((install/'launcher-data/install.json').read_text())['pending'];launch('--restore','--confirm-restore');launch('--launch');assert save.read_bytes()==saved
    server.shutdown();server.server_close();launch('--check',success=False);launch('--launch');assert save.read_bytes()==saved
    print('PASS: real packaged Defold 0.1.0 -> 0.1.1, native readiness and Linux permissions, broken-engine recovery, manual rollback, offline startup, real save byte preservation')
