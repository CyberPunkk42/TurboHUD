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

from turbohud.core.carnames import LIFT_GAP, LIFTS_MOST, STACKED_MOST, Chooser, Spot, Tag, edge_share

SOON = 2.0  # seconds: a name back within this long after going was seen to blink
SEEN = 0.5  # of a name showing at the edge's fade (carnames.edge_share) for its coming back to be seen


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
    back_seen: int = 0  # of them, where the edge's fade left SEEN of it or more
    edge_pops: int = (
        0  # a name shown crossing an edge of the picture: in or out in one picture without the edge's fade
    )
    moved: int = 0  # went up or down a line
    shown: int = 0  # names shown, summed over the reads
    reads: int = 0

    def per_minute(self, value):
        return value * 60.0 / self.seconds if self.seconds > 0 else 0.0


def _edge(read, spot, level):
    """How much of `spot`'s name the edge's fade leaves, `level` lines up; None outside the picture."""
    width, height = read.sizes.get(spot.name, (0, 0))
    y = spot.y - level * height * (1 + LIFT_GAP)
    if not (width / 2 <= spot.x <= read.size[0] - width / 2 and height <= y <= read.size[1]):
        return None
    return edge_share(spot.x, y, Tag(width, height, b''), *read.size)


def replay(reads, lines, stacked=STACKED_MOST):
    """Counts for `reads` chosen with names going up at most `lines` lines (0: never), only the nearest `stacked`."""
    chooser, counts, gone, inside = Chooser(lines, stacked), Counts(), {}, {}
    for read in reads:
        before = chooser.shown
        chooser.choose(read.spots, read.size, read.cockpit, read.sizes.get, read.at)
        spots = {spot.name: spot for spot in read.spots}
        for name in before - chooser.shown:
            gone[name] = read.at
        for name in chooser.shown - before:
            if read.at - gone.get(name, -SOON - 1.0) <= SOON:
                counts.back_soon += 1
                if (_edge(read, spots[name], chooser.lifts[name]) or 0.0) >= SEEN:
                    counts.back_seen += 1
        for name, spot in spots.items():
            now = _edge(read, spot, chooser.lifts.get(name, 0)) is not None
            if name in chooser.shown and name in inside and inside[name] != now:
                counts.edge_pops += 1
            inside[name] = now
        counts.shown += len(chooser.shown)
        counts.reads += 1
    counts.came, counts.went, counts.moved = chooser.came, chooser.went, chooser.moved
    if reads:
        counts.seconds = reads[-1].at - reads[0].at
    return counts


def report(reads):
    rows = [
        ('every name up a line', replay(reads, LIFTS_MOST, len(reads[0].spots) + 99)),
        (f'nearest {STACKED_MOST} up a line', replay(reads, LIFTS_MOST)),
        ('none goes up', replay(reads, 0)),
    ]
    seconds = rows[0][1].seconds
    head = (
        f'{len(reads)} reads over {seconds:.0f} s; per minute (edge pops: seen only without the edge\'s fade; back seen:'
        f' back soon with {SEEN:.0%} or more of it left by the fade):'
    )
    out = [head]
    out.append(
        f'{"":22} {"came":>6} {"went":>6} {"back soon":>10} {"back seen":>10} {"line moves":>11} {"edge pops":>10}'
        f' {"names shown":>12}'
    )
    for label, counts in rows:
        average = counts.shown / counts.reads if counts.reads else 0.0
        out.append(
            f'{label:22} {counts.per_minute(counts.came):6.1f} {counts.per_minute(counts.went):6.1f}'
            f' {counts.per_minute(counts.back_soon):10.1f} {counts.per_minute(counts.back_seen):10.1f}'
            f' {counts.per_minute(counts.moved):11.1f} {counts.per_minute(counts.edge_pops):10.1f} {average:12.1f}'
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
