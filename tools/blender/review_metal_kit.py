"""Read-only Metal kit review; never replaces source or runtime files."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validate_anime_assets import main
if __name__=='__main__':
    category=os.environ.get('RIFF_ASSET_CATEGORY','metal')
    names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    main([n if n.startswith('--') else category+'/'+n for n in names])
