"""Read-only source, runtime and scratch round-trip verification (optional --render)."""
import bpy,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from asset_review import review

def main(items=None):
    assert bpy.app.background, 'Review requires isolated background Blender'
    args=list(items) if items is not None else (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    render='--render' in args;args=[a for a in args if a!='--render']
    if not args:raise ValueError('Supply explicit category/name assets')
    return [review(item,render) for item in args]

if __name__=='__main__':main()
