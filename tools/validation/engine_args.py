"""Shared engine-probe arguments: `./tools/defold <probe> --track <id>` exports RIFF_TRACK."""
import os

# QA runs never reach the speakers: OpenAL Soft is forced onto its null backend (the audio probe sets its own isolated sink after this).
os.environ.setdefault('ALSOFT_DRIVERS', 'null')

def project_file():
    return os.environ.get('RIFF_PROJECT_FILE', 'build/default/game.projectc')


def track_id():
    return os.environ.get('RIFF_TRACK') or 'iron_chorus'


def track_config():
    """Extra dmengine config selecting the registry track (empty for the default Iron Chorus)."""
    # Probes and captures run windowed (game.project starts fullscreen) and never restart for a saved display mode.
    # They are also always silent: the null sound device keeps QA runs off the developer's speakers.
    args = ['--config=display.display_device_info=1', '--config=display.fullscreen=0', '--config=racing.display_sync=0', '--config=sound.device=null']
    if os.environ.get('RIFF_TRACK'): args.append('--config=racing.track=' + os.environ['RIFF_TRACK'])
    # RIFF_EXTRA_CONFIG=key=value[,key=value...]: development switches for A/B captures (e.g. racing.hud_detail=FULL), never set by validate.
    for item in filter(None, os.environ.get('RIFF_EXTRA_CONFIG', '').split(',')): args.append('--config=' + item)
    backend = os.environ.get('RIFF_BACKEND', 'auto')
    if backend != 'auto': args.append('--graphics-adapter=' + backend)
    return args


def evidence_dir(root):
    """build/evidence for Iron Chorus (unchanged), build/evidence/<track> for every other track."""
    out = root / 'build/evidence'
    if os.environ.get('RIFF_TRACK') and os.environ['RIFF_TRACK'] != 'iron_chorus':
        out = out / os.environ['RIFF_TRACK']
    out.mkdir(parents=True, exist_ok=True)
    return out
