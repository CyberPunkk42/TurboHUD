"""Starts TurboHUD's memory probe (turbohud/tsu/probe.py); see its notes.

For a TurboHUD run from the source, Steam's launch option names this file (the built app has
`--probe` instead):
    python3 /home/<user>/<folder>/TurboHUD/tsu_memory_probe.py %command%
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from turbohud.tsu.probe import main

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
