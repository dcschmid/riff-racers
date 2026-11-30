import sys,os
sys.path.insert(0,'/home/danielschmid/dev/github/riff-racers/tools/audio_pipeline'); sys.path.insert(0,'/home/danielschmid/dev/github/riff-racers/tools')
os.chdir('/home/danielschmid/dev/github/riff-racers')
import baseline as bl
import bench_ab
w,h,quality=sys.argv[1],sys.argv[2],sys.argv[3]
bl.SIZE=(int(w),int(h))
bl.OVERRIDES.update({'display.width':w,'display.height':h,'racing.menu_window':'%sx%s'%(w,h),'racing.graphics_quality':quality})
sys.exit(bench_ab.main(sys.argv[4:]))
