"""How the player's race went, in one line as they finish (chosen by the user on 2026-12-30): their place and the places won or lost
since the grid, their best lap, and their pit stops. Only for a race the player drives: not spectating, in a replay, in hotlapping
or in an arena event. No Qt here."""

from turbohud.core.race import (
    OTHER_CLASS,
    PIT_STOP_LEAST,
    by_class,
    car_classes,
    format_time,
    player_lap_times,
    ranked,
    shown_code,
)

BETWEEN = '  ·  '


def summary_text(place, cars, started, best, stops, in_class=None):
    """`started`: the place on the grid, None where not seen; `best` in 0.1 ms or None; `stops`: seconds in the pits of each stop;
    `in_class`: (place, class) in a race of several classes."""
    head = 'Finished'
    if cars > 1:
        head += f' P{place} of {cars}'
        if in_class is not None:
            head += f', P{in_class[0]} in {in_class[1]}'
        if started is not None:
            moved = started - place
            head += (
                f', {abs(moved)} {"place" if abs(moved) == 1 else "places"} {"won" if moved > 0 else "lost"}'
                if moved
                else ', the place you started from'
            )
    parts = [head]
    if best is not None:
        parts.append(f'Best lap {format_time(best)}')
    if stops:
        count = '1 pit stop' if len(stops) == 1 else f'{len(stops)} pit stops'
        parts.append(f'{count}, {sum(stops):.1f} s')
    return BETWEEN.join(parts)


class RaceSummary:
    """Follows the player's race from the grid; `update` with each read gives the line once, as they have finished."""

    def __init__(self):
        self.reset()

    def reset(self):
        self._clock = None  # the race clock at the last read
        self._started = None  # the player's place on the grid
        self._stops = []  # seconds in the pits of each stop
        self._stop = None  # the one going on
        self._drove = False  # seen racing: TurboHUD started after the finish says nothing
        self._told = False

    def update(self, state, class_tags=()):
        if state is None or state.spectating or state.replay or state.hotlapping:
            return ''
        if state.arena or not state.on_a_track:
            return ''
        me = next((player for player in state.players if player.local), None)
        if me is None:
            return ''
        if self._clock is not None and state.clock < self._clock:
            self.reset()  # another race
        self._clock = state.clock
        if state.before_lights_out:
            self._started = self._place(state, me)[0]
        self._follow_stop(me)
        if not me.finished:
            self._drove = True
            return ''
        # TSU can write the crossing a moment after the mark: without it the place is not right yet.
        if not self._drove or self._told or me.finish_time is None:
            return ''
        self._told = True  # at once: the clock stands still from here if they are the last one in
        self._end_stop()
        place, cars, order = self._place(state, me)
        classes = car_classes(order, class_tags)
        in_class = None
        if classes and classes[id(me)] != OTHER_CLASS:
            in_class = (by_class(order, classes)[1][id(me)], shown_code(classes[id(me)]))
        best = min(player_lap_times(me), default=None)
        return summary_text(place, cars, self._started, best, self._stops, in_class)

    @staticmethod
    def _place(state, me):
        order = list(ranked(state.players, state.hotlapping, state.gates))
        return next(at for at, player in enumerate(order, 1) if player is me), len(order), order

    def _follow_stop(self, me):
        """PlayerState.pit_seconds runs from the entry to the exit and stays a while after it: less than before is the next stop."""
        if me.pit_seconds is None:
            self._end_stop()
            return
        if self._stop is not None and me.pit_seconds < self._stop[0]:
            self._end_stop()
        self._stop = (me.pit_seconds, me.pit_stopped)

    def _end_stop(self):
        if self._stop is not None and self._stop[1] >= PIT_STOP_LEAST:
            self._stops.append(self._stop[0])
        self._stop = None
