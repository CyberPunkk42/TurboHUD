r"""Choose the names above the cars again from a trace, with names going up a line and without, and count how often names
come, go, come back soon after going, and change lines: to tell whether the lines make the flicker the user still sees (backlog
23, 2026-12-21).

Take the trace while racing or watching, with the names on (Mac):

    TURBOHUD_TRACE_NAMES=~/names-trace.csv sh run_turbohud.sh

then, from the repository:

    .buildtools/venv/bin/python -B experiments/names_trace_replay.py ~/names-trace.csv

It reads the trace's `read` lines (TurboHUD from 2026-12-21 on: with each car's distance from yours and its name's size) and
replays them through `carnames.Chooser` as TurboHUD does, read by read at the read's own time. It prints counts only, never a
driver's name. The trace itself names the drivers: keep it out of the repository.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from turbohud.core.carnames import LIFTS_MOST, Chooser, Spot

SOON = 2.0  # seconds: a name back within this long after going was seen to blink


@dataclass(frozen=True)
class TracedRead:
    at: float
    size: tuple  # TSU's picture's (width, height)
    cockpit: bool
    spots: tuple  # Spot
    sizes: dict  # name -> its tag's (width, height)


def parse(lines):
    """The trace's reads in order (TracedRead); lines of older traces, without the distances, are left out."""
    reads, size, current = [], None, None
    for line in lines:
        fields = line.rstrip('\n').split(',')
        if fields[0] == 'size' and len(fields) == 3:
            size = (float(fields[1]), float(fields[2]))
        elif fields[0] == 'read' and len(fields) == 11 and size is not None:
            at = float(fields[1])
            name = fields[2]
            x, y, depth, away = (float(value) for value in fields[3:7])
            own, width, height, cockpit = (int(value) for value in fields[7:11])
            if current is None or current[0] != at:
                current = (at, size, bool(cockpit), [], {})
                reads.append(current)
            current[3].append(Spot(name, bool(own), x, y, depth, away))
            if width and height:
                current[4][name] = (width, height)
    return [TracedRead(at, size, cockpit, tuple(spots), sizes) for at, size, cockpit, spots, sizes in reads]


@dataclass
class Counts:
    seconds: float = 0.0
    came: int = 0
    went: int = 0
    back_soon: int = 0  # came back within SOON of going: a blink
    moved: int = 0  # went up or down a line
    shown: int = 0  # names shown, summed over the reads
    reads: int = 0

    def per_minute(self, value):
        return value * 60.0 / self.seconds if self.seconds > 0 else 0.0


def replay(reads, lines):
    """Counts for `reads` chosen with names going up at most `lines` lines (0: never)."""
    chooser, counts, gone = Chooser(lines), Counts(), {}
    for read in reads:
        before = chooser.shown
        chooser.choose(read.spots, read.size, read.cockpit, read.sizes.get, read.at)
        for name in before - chooser.shown:
            gone[name] = read.at
        for name in chooser.shown - before:
            if read.at - gone.get(name, -SOON - 1.0) <= SOON:
                counts.back_soon += 1
        counts.shown += len(chooser.shown)
        counts.reads += 1
    counts.came, counts.went, counts.moved = chooser.came, chooser.went, chooser.moved
    if reads:
        counts.seconds = reads[-1].at - reads[0].at
    return counts


def report(reads):
    rows = [('names go up a line', replay(reads, LIFTS_MOST)), ('none goes up', replay(reads, 0))]
    seconds = rows[0][1].seconds
    out = [f'{len(reads)} reads over {seconds:.0f} s; per minute:']
    out.append(f'{"":20} {"came":>7} {"went":>7} {"back soon":>10} {"line moves":>11} {"names shown":>12}')
    for label, counts in rows:
        average = counts.shown / counts.reads if counts.reads else 0.0
        out.append(
            f'{label:20} {counts.per_minute(counts.came):7.1f} {counts.per_minute(counts.went):7.1f}'
            f' {counts.per_minute(counts.back_soon):10.1f} {counts.per_minute(counts.moved):11.1f} {average:12.1f}'
        )
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('trace', type=Path, help='the file TURBOHUD_TRACE_NAMES wrote')
    args = parser.parse_args(argv)
    with args.trace.open(encoding='utf-8') as lines:
        reads = parse(lines)
    if not reads:
        print('No reads with distances in the trace: take one with TurboHUD from 2026-12-21 on.')
        return 1
    print(report(reads))
    return 0


if __name__ == '__main__':
    sys.exit(main())
