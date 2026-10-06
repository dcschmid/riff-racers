"""Read-only Wall of Sound review, scratch round trip and five review views."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from validate_anime_assets import main
if __name__=='__main__':main(['metal/wall-of-sound','--render'])
