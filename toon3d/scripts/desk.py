"""studio.py (stages) and critic.py (facts for critics) of the studio, with this project's music and leads: desk.py status|done|critic ..."""
import sys
from studio3d_core import Problem
import critic, studio
try: critic.main(sys.argv[2:]) if sys.argv[1:2] == ["critic"] else studio.main(sys.argv[1:])
except Problem as e: sys.exit(f"ERROR: {e}")
