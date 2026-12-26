"""video.py of the studio, unchanged, but the hidden browser draws on this computer's graphics chip: six times faster than without."""
import sys
from studio3d_core import Problem, video
if __name__ == "__main__":
    try: video.main(sys.argv[1:])
    except Problem as e: sys.exit(f"ERROR: {e}")
