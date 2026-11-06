"""Navigate the current native Pause menu by the semantic actions reported by the engine."""
import re,time

def focus(run,command,move):
    deadline=time.monotonic()+25
    while time.monotonic()<deadline:
        text=run.log.read_text()
        assert 'ERROR:SCRIPT:' not in text,text[-1600:]
        text=text[text.rfind('SHELL_STATE PAUSE'):]
        menus=re.findall(r'SHELL_PAUSE_ACTIONS (.+)',text)
        points=re.findall(r'SHELL_FOCUS PAUSE (\d+)',text)
        if not menus or not points:
            time.sleep(.02);continue
        target=menus[-1].split('|').index(command)+1
        current=int(points[-1])
        if current==target:return
        move('Down' if current<target else 'Up')
    raise RuntimeError('Pause action was not reached: '+command)
