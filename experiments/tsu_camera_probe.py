"""Is TSU's camera where TurboHUD reads it for the names above the cars (turbohud/core/carnames.py)? (Windows)

Connects to the running TSU (read only, as TurboHUD does) and prints once a second how many cars it found, where your
own car is in the picture (near the middle in most cameras), how far that is from where the race has it (next to
nothing) and how long a read took. Where the matrices are not at their place, it looks through the rest of Unity's
camera for them and says where they are: a TSU built with another Unity. Prints no names.

Run in a race, a replay or while spectating, and switch through the cameras:
    .buildtools\\venv\\Scripts\\python.exe -B experiments\\tsu_camera_probe.py [--seconds 20]
"""

import argparse
import logging
import statistics
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core import carnames
from turbohud.tsu.winmemory import connect

SEARCHED = 0x800  # bytes of the native camera looked through


def look_for_matrices(read, camera):
    """The offsets in the native camera where a camera's two matrices are, one after the other."""
    found = []
    for offset in range(0, SEARCHED, 4):
        try:
            values = struct.unpack('<32f', read(camera + offset, carnames.MATRICES_SIZE))
        except OSError:
            break
        if carnames.sound_camera(values[:16], values[16:]):
            found.append(hex(offset))
    return found


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--seconds', type=float, default=20)
    seconds = parser.parse_args().seconds
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    cached, process = connect()
    try:
        cached.want_names(True)
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            cockpit = cached.read().cockpit
            reader, took, found = cached.reader, [], None
            for _read in range(50):
                began = time.perf_counter()
                found = cached.car_names()
                took.append((time.perf_counter() - began) * 1000)
                time.sleep(1 / 60)
            if found is not None:
                stats = next((s[3] for s in reader._name_spots[1] if s[1]), 0)
                print(
                    f'{"cockpit" if cockpit else "outside"}: {reader._names_facts(found, stats)};'
                    f' read in {statistics.median(took):.2f} ms, slowest {max(took):.2f} ms'
                )
            elif reader._name_spots is not None:
                where = look_for_matrices(process.read, reader._name_spots[0])
                print(f'not at {carnames.CAMERA_MATRICES:#x}; found at: {", ".join(where) or "nowhere"}')
            else:
                print('no camera')
    finally:
        process.close()


if __name__ == '__main__':
    main()
