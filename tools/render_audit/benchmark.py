#!/usr/bin/env python3
"""Solo wall-clock baseline; GPU evidence required unless explicitly diagnostic."""
import argparse,json,os,re,subprocess,sys,time
# QA runs never reach the speakers: OpenAL Soft is forced onto its null backend.
os.environ.setdefault('ALSOFT_DRIVERS','null')
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/linux'))
from graphics_evidence import glxinfo,inspect
sys.path.insert(0,str(ROOT/'tools/validation'))
from graphics_window import find_window


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',default=str(ROOT));p.add_argument('--engine',required=True)
    p.add_argument('--project-file',default='build/default/game.projectc')
    p.add_argument('--label',required=True);p.add_argument('--output',default=str(ROOT/'build/evidence/graphics'))
    p.add_argument('--backend',choices=['auto','vulkan','opengl'],default='auto')
    p.add_argument('--resolution',choices=['1280x720','1280x800','1920x1080','2560x1440','3072x1920'],default='1280x720')
    p.add_argument('--quality',choices=['AUTO','PERFORMANCE','LOW','MEDIUM','HIGH','ULTRA'],default='HIGH')
    p.add_argument('--dynamic',choices=['AUTO','OFF'],default='OFF',help='dynamic resolution (OFF keeps a fixed scale for comparable measurements)')
    p.add_argument('--software-diagnostic',action='store_true');p.add_argument('--config',action='append',default=[])
    p.add_argument('--screenshot',action='store_true',help='Optional capture; avoid capture overhead in performance measurements')
    a=p.parse_args()
    root=Path(a.project).resolve();out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=True)
    engine=Path(a.engine).resolve();project=(root/a.project_file).resolve()
    width,height=a.resolution.split('x');log=out/(a.label+'.log')
    os_info=glxinfo();(out/(a.label+'-glxinfo.txt')).write_text(os_info)
    adapter=['--backend='+a.backend] if engine.name=='riffcharged-racing' else ([] if a.backend=='auto' else ['--graphics-adapter='+a.backend])
    defaults=['display.fullscreen=0','racing.display_sync=0','racing.boot_mode=race','racing.autoplay=1','racing.benchmark=1',
        'racing.preferences=graphics_benchmark','racing.graphics_quality='+a.quality,'racing.dynamic_resolution='+a.dynamic,'racing.vsync=0','racing.frame_limit=0',
        'display.width='+width,'display.height='+height,'display.high_dpi=0','display.vsync=0','display.swap_interval=0',
        'display.display_device_info=1','engine.run_while_iconified=1','profiler.port=0','sound.device=null']
    # Defold uses the first occurrence; merge here so explicit overrides take effect.
    config_map=dict(c.split('=',1) for c in defaults+a.config)
    configs=[key+'='+value for key,value in config_map.items()]
    env={**os.environ,'RIFF_NO_DIALOG':'1','DM_SERVICE_PORT':os.environ.get('DM_SERVICE_PORT','dynamic')}
    if a.software_diagnostic:env['RIFF_ALLOW_SOFTWARE']='1'
    with log.open('w') as stream:
        proc=subprocess.Popen([str(engine),*adapter,*['--config='+c for c in configs],str(project)],
            cwd=root,stdout=stream,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:
            started=time.monotonic();shot=False;sized=False
            while proc.poll() is None:
                if time.monotonic()-started>float(config_map.get('racing.benchmark_seconds','15'))+60:raise RuntimeError('benchmark timeout: '+str(log))
                if not sized:
                    # X11 desktop scaling may double launch dimensions even with high_dpi=0.
                    # Set physical window pixels before warmup; record actual render dimensions.
                    window=find_window(proc.pid)
                    if window:
                        subprocess.run(['wmctrl','-ir',window,'-b','remove,maximized_vert,maximized_horz'],check=True)
                        subprocess.run(['wmctrl','-ir',window,'-e','0,-1,-1,'+width+','+height],check=True)
                        sized=True
                if a.screenshot and not shot and time.monotonic()-started>7:
                    subprocess.run(['import','-window','root',str(out/(a.label+'.png'))],check=True,timeout=10);shot=True
                time.sleep(.1)
            text=log.read_text()
            session=re.search(r'Riffcharged Racing startup log: (.+)',text)
            if session:
                directory=Path(session[1].strip())
                name='opengl' if (directory/'opengl.log').exists() else 'primary'
                native=directory/(name+'.native/log.txt')
                text=(native if native.exists() else directory/(name+'.log')).read_text()
                log.write_text(text)
            match=re.search(r'RENDER_BENCHMARK (\{[^\n]+\})',text)
            if proc.returncode or not match or re.search(r'ERROR:(SCRIPT|RESOURCE)',text):raise RuntimeError('engine benchmark failed: '+str(log))
            result=json.loads(match[1]);result.update(inspect(text,os_info))
            result.update(label=a.label,requested_backend=a.backend,requested_resolution=a.resolution,
                vsync=False,software_diagnostic=a.software_diagnostic,config=a.config)
            (out/(a.label+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
            if not a.software_diagnostic and result['hardware']!='hardware':raise RuntimeError('Physical GPU not confirmed; not a successful GPU baseline')
            if a.backend!='auto' and result['backend']!=a.backend:raise RuntimeError('Requested backend was not selected')
            if (result['width'],result['height'])!=(int(width),int(height)):raise RuntimeError('Actual render resolution differs from request')
        finally:
            if proc.poll() is None:os.killpg(proc.pid,15);proc.wait(timeout=5)


if __name__=='__main__':main()
