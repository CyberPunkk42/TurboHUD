"""The pedal graph (backlog 21, from the Turbo concepts the user chose on 2026-12-16): the throttle and the brake over the
last seconds. No Qt here; drawn by turbohud.hud.graphs.
"""

from dataclasses import dataclass

SPAN = 10.0  # seconds shown
GAP = 2.0  # seconds of the race without a value: a new graph, not a line across them


@dataclass(frozen=True)
class PedalView:
    samples: tuple  # (seconds before the newest, throttle, brake), each pedal 0 to 1, the oldest first


class PedalTrace:
    """Keeps the pedals' last SPAN seconds by the race's clock, so a paused replay stands still and one wound back starts
    a new graph; as another driver does (a replay's or a spectator's camera turned to them)."""

    def __init__(self):
        self._who = None
        self._samples = []  # (race seconds, throttle, brake)

    def view(self, seconds, who, pedals):
        """The graph with `pedals` (throttle, brake) of driver `who` at the race's `seconds` on it; None while there is
        nothing to draw."""
        if pedals is None or pedals[0] is None or pedals[1] is None:
            self._samples = []
            return None
        kept = self._samples
        if who != self._who or kept and not 0 <= seconds - kept[-1][0] <= GAP:
            kept = []
        self._who = who
        if not kept or seconds > kept[-1][0]:
            kept = [sample for sample in kept if seconds - sample[0] <= SPAN]
            kept.append((seconds, *(min(max(pedal, 0.0), 1.0) for pedal in pedals)))
        self._samples = kept
        newest = kept[-1][0]
        return PedalView(tuple((round(newest - at, 3), throttle, brake) for at, throttle, brake in kept))


# Move mode's, to place it by: two corners.
PEDALS_SAMPLE = PedalView(
    (
        (10.0, 0.0, 0.0), (9.5, 1.0, 0.0), (7.25, 1.0, 0.0), (7.1, 0.8, 0.1), (6.8, 0.0, 0.95), (5.8, 0.0, 0.1),
        (5.6, 0.05, 0.0), (4.7, 1.0, 0.0), (3.4, 1.0, 0.0), (3.25, 0.7, 0.1), (3.0, 0.0, 0.65), (2.2, 0.0, 0.0),
        (1.0, 1.0, 0.0), (0.0, 1.0, 0.0),
    )
)  # fmt: skip
