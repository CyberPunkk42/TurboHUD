"""The places won or lost since the grid, for the Standings' +/- column (chosen by the user on 2026-12-30, from the Cockpit
pictures): each driver's place on the grid, kept as the last read before the lights go out has it, for a driver, a spectator and
a replay alike. A race first seen later has none, and its column stays away: TSU does not say who started where. No Qt here."""

from turbohud.core.race import UNITS_PER_SECOND, by_class, car_classes, ranked

LATE = 1.0  # seconds after the lights in which the cars still stand about as they did on the grid


class GridPlaces:
    def __init__(self):
        self.reset()

    def reset(self):
        self._order = []  # the drivers (PlayerState) as they stood on the grid
        self._clock = self._track = None
        self._places = {}  # the class tags in use -> {name: place}, worked out once for each grid

    def update(self, state):
        """Look at the read `state` (a LapState), at every read."""
        if state.hotlapping or state.arena or not state.on_a_track or not state.players:
            self.reset()
            return
        if state.track != self._track:
            self.reset()
            self._track = state.track
        # Another race; in a replay the player only moved back in the same one.
        if self._clock is not None and state.clock < self._clock and not state.replay:
            self.reset()
        self._clock = state.clock
        lights = min((player.passed[0] for player in state.players if player.passed), default=None)
        waiting = lights is None or state.clock < lights
        if waiting or not self._order and self._just_off(state, lights):
            self._order = list(ranked(state.players, False, state.gates))
            self._places = {}

    @staticmethod
    def _just_off(state, lights):
        return state.clock - lights < LATE * UNITS_PER_SECOND and all(
            len(player.passed) <= 1 for player in state.players
        )

    def places(self, class_tags=()):
        """{name: place on the grid}, in their class in a race of several, as the Standings number them; {} where not seen."""
        key = tuple(class_tags)
        if key not in self._places:
            classes = car_classes(self._order, class_tags)
            numbers = (
                by_class(self._order, classes)[1]
                if classes
                else {id(player): at for at, player in enumerate(self._order, 1)}
            )
            self._places[key] = {player.name: numbers[id(player)] for player in self._order if player.name}
        return self._places[key]
