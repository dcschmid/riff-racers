#!/usr/bin/env python3
"""Record the real owned Defold window losslessly; retain actual race-clock samples.
Requires an existing build and FFmpeg. Never builds, rewrites game state, or installs tools.
The service fixture starts at the authored entry with worn tyres; the normal machine does all later work.
"""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from qa_lib.x11 import owned_window
p=argparse.ArgumentParser();p.add_argument('name');p.add_argument('--kind',choices=['service','ai','race','overtake'],default='service');p.add_argument('--camera',default='0:pit');p.add_argument('--track',default='iron_chorus');p.add_argument('--weather',default='off');p.add_argument('--seconds',type=float,default=24);p.add_argument('--hud',action='store_true');p.add_argument('--lossless-rgb',action='store_true');p.add_argument('--stint',action='store_true');p.add_argument('--convoy',action='store_true');p.add_argument('--size',default='2560x1440');p.add_argument('--output',default=str(Path.home()/'Downloads/Riff Racers/Pitstop-Feature/Sources/Video-Clips'));a=p.parse_args()
out=Path(a.output);out.mkdir(parents=True,exist_ok=True);log=out/(a.name+'.log');video=out/(a.name+'.mkv');meta=out/(a.name+'.json')
# KWin/XWayland may include a 50-pixel server-side extension. The actual window is measured,
# then a centered native 16:9 region is captured without resampling. Metadata records both.
width,height=map(int,a.size.split('x'))
port=int(os.environ.get('RIFF_CAPTURE_PORT','8372'))
cfg={'display.fullscreen':'0','display.high_dpi':'0','racing.menu_window':a.size,'racing.display_sync':'0','racing.boot_mode':'race','racing.race_seed':'731','racing.difficulty':'headliner','racing.autoplay':'0' if a.kind=='service' else '1','racing.track':a.track,'racing.graphics_quality':'HIGH','racing.dynamic_resolution':'OFF','racing.render_scale':'100','racing.vsync':'0','racing.frame_limit':'60','racing.preferences':'pit-media-'+a.name,'racing.cap_plan':a.camera,'racing.cap_log':'1','racing.cap_sfx_only':'1','racing.cap_request':'1','racing.cap_continue':'1','racing.preview_capture':'0' if a.hud else '1','engine.run_while_iconified':'1','racing.weather':a.weather,'racing.review_driver':'mika_blaze','racing.review_kart':'hard_rock_kart','racing.debug':'0','engine.webserver_port':str(port),'profiler.remotery_port':str(port+10000)}
if a.stint:cfg['racing.cap_stint']='1'
if a.convoy:cfg['racing.cap_convoy']='1'
if a.kind in ('service','ai','overtake'):cfg['racing.qa_scenario']={'service':'pitstop','ai':'ai_pitstop','overtake':'overtake'}[a.kind]
if a.weather!='off':cfg.update({'racing.weather':'on','racing.weather_preset':a.weather})
engine=ROOT/'build/engines/debug/combined/x86_64-linux/dmengine'
record={'config':cfg,'engine':str(engine),'kind':a.kind,'capture':'owned X11 window, centered 16:9 native crop, '+('FFV1 RGB' if a.lossless_rgb else 'NVENC lossless 4:4:4'),'wall_launch':time.time()}
stream=log.open('w');proc=subprocess.Popen([str(engine),'--graphics-adapter=opengl',*['--config='+k+'='+v for k,v in cfg.items()],'build/default/game.projectc'],cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'ALSOFT_DRIVERS':'pulse','PULSE_SINK':'riff_capture','DM_SERVICE_PORT':str(port)})
ff=None;fflog=(out/(a.name+'-ffmpeg.log')).open('w')
try:
 deadline=time.monotonic()+70;window=None
 while proc.poll() is None:
  text=log.read_text()
  if any('ERROR:'+kind+':' in text for kind in ('SCRIPT','RESOURCE','GAMEOBJECT','GAMESYS')):raise RuntimeError('Engine failure: '+text[-2500:])
  if 'CAPINFO' in text:
   window=owned_window(proc.pid);break
  if time.monotonic()>deadline:raise RuntimeError('No initialized game window')
  time.sleep(.02)
 if not window:raise RuntimeError('Engine exited before recording')
 cw=min(2560,window['width']);ch=cw*9//16
 if window['height']<ch:cw=window['height']*16//9;ch=cw*9//16
 cw-=cw%2;ch-=ch%2
 x=(window['width']-cw)//2;y=(window['height']-ch)//2
 record.update(window=window,native_crop={'x':x,'y':y,'width':cw,'height':ch},wall_capture_start=time.time())
 cmd=['ffmpeg','-hide_banner','-y','-thread_queue_size','512','-f','x11grab','-draw_mouse','0','-framerate','60','-window_id',str(int(window['id'],16)),'-video_size',f'{cw}x{ch}','-grab_x',str(x),'-grab_y',str(y),'-i',os.environ.get('DISPLAY',':0'),'-thread_queue_size','512','-f','pulse','-i','riff_capture.monitor','-t',str(a.seconds),'-map','0:v','-map','1:a',*(['-c:v','ffv1','-level','3','-coder','0','-slices','16','-threads','16','-pix_fmt','bgr0'] if a.lossless_rgb else ['-c:v','h264_nvenc','-preset','p4','-tune','lossless','-rc','constqp','-qp','0','-pix_fmt','bgr0']),'-c:a','pcm_s16le',str(video)]
 ff=subprocess.Popen(cmd,stdout=fflog,stderr=subprocess.STDOUT);record['command']=cmd
 meta.write_text(json.dumps(record,indent=2)+'\n');print('CAPTURING',a.name,window,record['native_crop'],flush=True)
 deadline=time.monotonic()+a.seconds+40
 while ff.poll() is None:
  text=log.read_text()
  if proc.poll() is not None:raise RuntimeError('Game exited during capture')
  if any('ERROR:'+kind+':' in text for kind in ('SCRIPT','RESOURCE','GAMEOBJECT','GAMESYS')):raise RuntimeError('Engine error during capture; inspect '+str(log))
  if time.monotonic()>deadline:raise RuntimeError('Recorder deadline exceeded')
  time.sleep(.1)
 if ff.returncode:raise RuntimeError('FFmpeg failure: '+(out/(a.name+'-ffmpeg.log')).read_text()[-2500:])
 record['completed']=True;record['wall_capture_end']=time.time();meta.write_text(json.dumps(record,indent=2)+'\n');print('CAPTURED',video,flush=True)
finally:
 if ff and ff.poll() is None:ff.terminate();ff.wait(timeout=15)
 if proc.poll() is None:proc.terminate();proc.wait(timeout=10)
 stream.close();fflog.close()
