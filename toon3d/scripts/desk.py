"""studio.py (stages) of the studio, with this project's music and leads."""
import sys
from studio3d_core import Problem
import studio
try: studio.main(sys.argv[1:])
except Problem as e: sys.exit(f"ERROR: {e}")
