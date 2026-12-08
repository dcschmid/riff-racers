# Driver's view of the first gargoyle with the hazard clock held (racing.review_clock). Runs inside xvfb-run: no window on the desktop.
import os, sys
sys.path.insert(0, '~/dev/github/riff-racers/tools/render_audit')
import track_photos

class Current:
    env = {k: v for k, v in os.environ.items() if k != 'WAYLAND_DISPLAY'}
    def __init__(self, *size): pass
    def close(self): pass

track_photos.Nested = Current
name, clock = sys.argv[1], sys.argv[2]
size = sys.argv[3] if len(sys.argv) > 3 else '1280x720'
# 'field' puts eleven more karts on the road ahead of the player (racing.photo field_n/field_l)
field = ';field_n=1,1,1,2,2,2,3,3,0,0,3;field_l=-4,0,4,-3,1,5,-5,2,-5,5,-1' if 'field' in name else ''
sys.argv = ['x', '--track', 'cathedral_of_ash', '--name', name, '--size', size, '--photo', 'rel=1;pos=0,3.2,-6;look=0,1.6,24;fov=55;freeze=1' + field,
            '--review-node', '108:0:0', '--review-clock', clock, '--config', 'racing.autoplay=0', '--config', 'racing.weather=off',
            '--config', 'racing.graphics_quality=HIGH', '--out', '/tmp/claude-1000/s/990409388943/scratchpad/g04/shots']
track_photos.main()
