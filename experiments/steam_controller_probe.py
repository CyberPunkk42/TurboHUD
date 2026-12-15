"""Can TurboHUD read the new Steam Controller (2026) itself, while Steam uses it? (asked for by the user on
2026-12-15: a controller button for the Standings' narrow view). Windows only. It can: see README.md here; the
reading is now turbohud/tsu/steampad.py, which this uses.

With the controller on and Steam running:

    .buildtools\\venv\\Scripts\\python.exe -B experiments\\steam_controller_probe.py [seconds]

It prints each button pressed and the reports that came. It only listens: nothing is sent to the controller. No
names or serials.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.tsu.steampad import PRODUCTS, SteamPad, Windows, parse


def main(seconds):
    system, pad = Windows(), SteamPad()
    channels = [channel for channel in map(system.open, system.paths()) if channel]
    print(f'{len(channels)} channel(s) opened:', ', '.join(PRODUCTS[c.product] for c in channels) or 'none')
    started = time.monotonic()
    counts, stick, triggers = {}, [0, 0], [0, 0]
    try:
        while channels and time.monotonic() - started < seconds:
            for number, channel in enumerate(channels):
                while (data := channel.read()) is not None:
                    key = (number, data[0] if data else 0)
                    counts[key] = counts.get(key, 0) + 1
                    pad.feed(number, data)
                    if (state := parse(data)) is not None:
                        _buttons, left, right, across = state
                        stick = [min(stick[0], across), max(stick[1], across)]
                        triggers = [max(triggers[0], left), max(triggers[1], right)]
            for button in pad.pressed():
                print(f'{time.monotonic() - started:6.2f}  {button}', flush=True)
            time.sleep(0.008)
    finally:
        for channel in channels:
            channel.close()
    for (number, report), count in sorted(counts.items()):
        print(f'channel {number}: report {report:#04x} came {count} times')
    print(f'left stick across {stick[0]} to {stick[1]}; triggers up to {triggers[0]} and {triggers[1]}')


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 30.0)
