"""Which class comes first in the Standings of a multi-class race, by speed (asked for by the user on 2026-12-30: a player
asked why SBF stood over G86, when only the class list's order said so). No list tells how fast each class is in TSU, where
the cars are the players' own, so the race does: it starts in the class list's order (class_registry.CLASS_TAGS), and
once every class has driven LAPS_NEEDED laps a class goes over those its fastest lap clearly beats (CLEARLY). Then the order
stays for the race, so the Standings move once at most."""

import logging

from turbohud.core.class_registry import CLASS_TAGS

log = logging.getLogger(__name__)

LAPS_NEEDED = 3  # timed laps of one driver in each class: the first, from a standing start, is slow
LAPS_ENOUGH = 6  # a driver with this many: no longer waiting for a class that sets no lap time
CLEARLY = 0.01  # this part faster; closer than that, the class list's order stays
NEW_RACE = 3.0  # seconds without a lap by anyone: another race (a replay being rewound is empty for a moment)


def class_ranks(top_down=()):
    """{class: its place in the list}: those of `top_down` (ClassOrder.update) first, then the class list's order."""
    rest = [tag for tag in CLASS_TAGS if tag not in top_down]
    return {tag: index for index, tag in enumerate([*top_down, *rest])}


def by_speed(classes, bests):
    """`classes` with each over the first one it is clearly faster than, by `bests` {class: fastest lap}; one without a
    time goes under those with one. So none stands under a class it clearly beats."""
    found = []
    for name in classes:
        best = bests.get(name, float('inf'))
        spot = next(
            (i for i, other in enumerate(found) if best < bests.get(other, float('inf')) * (1 - CLEARLY)),
            len(found),
        )
        found.insert(spot, name)
    return tuple(found)


class ClassOrder:
    """The order of one race's classes, kept from the read it is settled at until the next race."""

    def __init__(self):
        self.order = ()  # the classes from the top down; () until settled
        self._track = None
        self._no_laps_since = None

    def update(self, laps, track, now):
        """The classes from the top down, () while the class list's order stands. `laps`: [(class, [lap times])], one for each
        driver of a class; `track`: the race's; `now`: monotonic seconds."""
        if track != self._track:
            self.order, self._track = (), track
        if any(times for _name, times in laps):
            self._no_laps_since = None
        elif self._no_laps_since is None:
            self._no_laps_since = now
        elif now - self._no_laps_since >= NEW_RACE:
            self.order = ()
        if self.order:
            return self.order
        bests, driven = {}, {}
        for name, times in laps:
            driven[name] = max(driven.get(name, 0), len(times))
            if times:
                bests[name] = min(bests.get(name, times[0]), *times)
        if len(driven) < 2 or not (
            min(driven.values()) >= LAPS_NEEDED or max(driven.values()) >= LAPS_ENOUGH
        ):
            return ()
        ranks = class_ranks()
        listed = sorted(driven, key=lambda name: ranks.get(name, len(ranks)))
        self.order = by_speed(listed, bests)
        log.info('classes by speed: %s (the list: %s)', ', '.join(self.order), ', '.join(listed))
        return self.order
