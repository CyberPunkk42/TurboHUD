"""The battle warning, the first part of the Race Director mode (asked for by the user on 2026-11-16,
started on 2026-11-18): while watching a race (a recording, or spectating), a banner in three rows,
"Battle for P<n>" and "<driver ahead>  vs  <driver behind>" (its "Possible Overtake" row dropped on 2026-12-10), when a car has
come close behind the one ahead and is closing in, or sits right behind it; or, for GROUP_CARS cars
or more in a row each within GROUP_GAP of the one ahead, "Battle for P<n>", "Group around <its
first driver>" and the drivers behind it (asked for by the user on 2026-11-18). A group takes the
place of the pair battles in it. Nothing in the opening lap: the cars are still close from the start
(the user saw too many there, 2026-11-18), so only cars that finished their first lap count.

As the race leader banner (core.leader) it works only on the race order the standings already make
and on the live gaps (no read of the game of its own), and on the race clock, so a paused replay
holds it where it is. A pair must stay a battle for BATTLE_HOLD seconds before it shows, so a gap
that flickers for a read or two shows nothing; one battle shows at a time, the one for the highest
place; it shows BANNER_SHOWN seconds, fading in and out, and the same two cars not again for
BATTLE_AGAIN seconds."""

import itertools
from dataclasses import dataclass

from turbohud.core.leader import BANNER_FADE, BANNER_SHOWN, banner_opacity, got_going

BATTLE_GAP = 1.0  # seconds: a car this close behind the one ahead, and closing in, is in a battle
BATTLE_CLOSE = 0.4  # seconds: this close it is a battle whether it gains or not (it sits right behind)
BATTLE_CLOSING = 0.1  # seconds the gap must have shrunk over CLOSING_OVER to count as closing in
CLOSING_OVER = 3.0  # seconds of race clock the gap is compared over
BATTLE_HOLD = 2.0  # seconds a pair must stay a battle before the banner shows
BATTLE_AGAIN = 60.0  # seconds before the same two cars (or a group with the same first car) may show again
# Seconds: a car less than this close to the one ahead or behind is still in its fight (fighting); this far or more,
# the driver has got away (the user, 2026-12-11: 0.5 s; 0.6 s from 2026-12-07, not the 1 s that starts a battle), for
# the auto director's battle shots.
FIGHT_GAP = 0.5
GROUP_GAP = 1.0  # seconds: cars each this close behind the one ahead make a group
GROUP_CARS = 3  # this many in a row or more
TITLE = 'Battle for P{place}'
PASSED_TITLE = 'Overtake for P{place}'
# Live battles (asked for by the user on 2026-12-10, for Broadcast and Broadcast Pro): the banner stays while the two
# fight, with the gap between them; once the car behind passes it says so, and goes when the passer is this many
# seconds ahead (or, with no pass, when the gap opens past BATTLE_GAP).
PASS_CLEAR = 0.5
GROUP = 'Group around {name}'
# A multi-class race (asked for by the user on 2026-12-11: a battle for the lead of the second class said P9, its
# place overall): the title says the place in the class, then the place overall, in turn (class_title).
IN_CLASS = ' in {name}'  # after the title: 'Battle for P1 in GT3'
IN_A_CLASS = ' in class'  # for the drivers whose tag names no class (race.OTHER_CLASS)
OVERALL = ' overall'  # 'Battle for P9 overall'
CLASS_TITLE_FOR = 4.0  # seconds the place in the class shows, first
OVERALL_TITLE_FOR = 2.0  # then seconds the place overall shows, and so on


@dataclass(frozen=True)
class Battle:
    """What the battle banner shows now: the place fought for (1 is the lead), the drivers ahead
    and behind, and how far it is faded in, 0 to 1; for a group, every driver in it in race order
    (`ahead` its first, `behind` the second). `winner` is always False: the banner drawing
    (overlay.window) shares it with the race leader banner, which has a winner's flag."""

    place: int
    ahead: str
    behind: str
    opacity: float
    winner: bool = False
    group: tuple = ()
    gap: float | None = None  # a live battle's gap, in seconds, the car ahead first (Battles.live)
    passed: bool = False  # a live battle after the pass: `ahead` the car that passed, `gap` its lead
    began: float = 0.0  # the race clock when its banner began (class_title's turns go from it)

    @property
    def title(self):
        return (PASSED_TITLE if self.passed else TITLE).format(place=self.place)


def class_title(battle, class_place, class_name, clock):
    """The battle's title in a multi-class race: its place in the class (`class_place`, the class `class_name`, None
    for a driver in no named class) for CLASS_TITLE_FOR seconds from the banner's start, then overall for
    OVERALL_TITLE_FOR, in turn; the plain title where there is no class place (one class, or cars of two classes).
    `clock`: the race clock in seconds."""
    if class_place is None:
        return battle.title
    turn = (clock - battle.began) % (CLASS_TITLE_FOR + OVERALL_TITLE_FOR)
    if turn >= CLASS_TITLE_FOR:
        return battle.title + OVERALL
    head = (PASSED_TITLE if battle.passed else TITLE).format(place=class_place)
    return head + (IN_CLASS.format(name=class_name) if class_name else IN_A_CLASS)


class Battles:
    """Follows the gaps between neighbours in the race order from one read to the next and says
    when the battle banner shows (`update`). A race clock that goes back is a new race (or a
    replay rewound)."""

    def __init__(
        self,
        gap=BATTLE_GAP,
        close=BATTLE_CLOSE,
        closing=BATTLE_CLOSING,
        over=CLOSING_OVER,
        hold=BATTLE_HOLD,
        again=BATTLE_AGAIN,
        shown=BANNER_SHOWN,
        fade=BANNER_FADE,
        group_gap=GROUP_GAP,
        group_cars=GROUP_CARS,
        fight_gap=FIGHT_GAP,
        pass_clear=PASS_CLEAR,
    ):
        self.gap, self.close, self.closing, self.over = gap, close, closing, over
        self.hold, self.again, self.shown, self.fade = hold, again, shown, fade
        self.group_gap, self.group_cars = group_gap, group_cars
        self.fight_gap = fight_gap
        self.pass_clear = pass_clear
        # Live battles (the app sets it from the Battle section's HUD style: Broadcast and Broadcast Pro): a pair's
        # banner stays as long as its fight, with the gap; else each banner shows `shown` seconds, as ever.
        self.live = False
        self.reset()

    def reset(self):
        """Forget the race."""
        self._gaps = {}  # (ahead, behind) -> [(race clock, gap in seconds), ...] over the last `over`
        # A battle's key: ('pair', ahead, behind), or ('group', its first driver).
        self._since = {}  # key -> race clock since when it is a battle
        self._shown_at = {}  # key -> race clock when its banner last began
        self._banner = None  # (place, names, race clock when it began)
        self._live = (
            None  # a live battle shown (_live_update): its two drivers, when it began and ended, its gap
        )
        self._clock = None
        self.order = ()  # the drivers' names in race order at the last update, those still racing (the auto director's)
        self._found = []  # the battles at the last update, as _battles gives them
        self.near = frozenset()  # the cars within `fight_gap` of the one ahead or behind at the last update
        self.gaps = {}  # (ahead, behind) -> the gap in seconds at the last update, for neighbours both racing
        self.classes = {}  # name -> its class in a multi-class race, at the last update ({} in one class)
        self.top_down = ()  # those classes from the top, by speed (core.classorder); (): the class list's order

    def update(self, order, clock, gap_of, out=frozenset(), classes=None):
        """The Battle to show now, or None. `order`: the players in race order (the standings');
        `clock`: the race clock in seconds; `gap_of(ahead, behind)`: how far `behind` is behind
        `ahead` in seconds, or None where not known (a lap or more apart, no positions);
        `out`: names of cars out of the race (retired); `classes`: name -> class in a multi-class race."""
        if self._clock is not None and clock < self._clock - 1.0:
            self.reset()
        self._clock = clock
        self.classes = dict(classes or {})
        battles = self._found = self._battles(order, clock, gap_of, out)
        # Without the cars out of the race or finished: TSU's spectator camera leaves those out of its next and
        # previous car (the user's AI race, 2026-12-06: finished cars could not be reached).
        self.order = tuple(p.name for p in order if p.name not in out and not getattr(p, 'finished', False))
        if self.live or self._live is not None:
            return self._live_update(order, clock, out, battles)
        if self._banner is None or clock - self._banner[2] > self.shown:
            self._banner = None
            for place, key, names in battles:  # the highest place first
                began = self._shown_at.get(key)
                if began is not None and clock - began < self.again:
                    continue
                if clock - self._since[key] >= self.hold:
                    self._banner = (place, names, clock)
                    self._shown_at[key] = clock
                    if key[0] == 'group':  # its pairs are told with it
                        for pair in itertools.pairwise(names):
                            self._shown_at[('pair', *pair)] = clock
                    break
        return self._showing(clock)

    def _live_update(self, order, clock, out, battles):
        """update with live battles: a pair's banner from when it has lasted `hold` seconds for as long as the two
        fight, with the gap between them; after a pass the passer first, until it is `pass_clear` seconds ahead; with
        no pass, until the gap opens past `gap` (or one of them stops racing, or they are no longer neighbours).
        It fades in and out over `fade`. A group is told as before, for `shown` seconds."""
        if self._live is None and (self._banner is None or clock - self._banner[2] > self.shown):
            self._banner = None
            for place, key, names in battles:  # the highest place first
                began = self._shown_at.get(key)
                if (began is not None and clock - began < self.again) or clock - self._since[key] < self.hold:
                    continue
                self._shown_at[key] = clock
                if key[0] == 'group':
                    self._banner = (place, names, clock)
                    for pair in itertools.pairwise(names):
                        self._shown_at[('pair', *pair)] = clock
                else:
                    self._live = {
                        'names': names,
                        'front': names,
                        'began': clock,
                        'ended': None,
                        'place': place,
                        'gap': self.gaps.get(names),
                        'passed': False,
                    }
                break
        if self._live is None:
            return self._showing(clock)
        return self._live_state(order, clock, out)

    def _live_state(self, order, clock, out):
        live = self._live
        first, second = live['names']
        if live['ended'] is None:
            index = {player.name: at for at, player in enumerate(order)}
            i, j = index.get(first), index.get(second)
            neighbours = (
                i is not None
                and j is not None
                and abs(i - j) == 1
                and self._racing(order[i], out)
                and self._racing(order[j], out)
            )
            if not neighbours:
                live['ended'] = clock
            else:
                front = (first, second) if i < j else (second, first)
                live['front'], live['passed'], live['place'] = front, front[0] == second, min(i, j) + 1
                gap = self.gaps.get(front)
                if gap is not None:
                    live['gap'] = gap
                    cleared = gap >= self.pass_clear if live['passed'] else gap > self.gap
                    if cleared:  # the passer clear ahead, or no pass and the gap opened
                        live['ended'] = clock
            if live['ended'] is not None:  # the same two not again for a while, whichever is ahead
                self._shown_at[('pair', first, second)] = self._shown_at[('pair', second, first)] = clock
        opacity = min(1.0, (clock - live['began']) / self.fade) if self.fade > 0 else 1.0
        if live['ended'] is not None:
            opacity = min(opacity, 1.0 - (clock - live['ended']) / self.fade) if self.fade > 0 else 0.0
            if opacity <= 0:
                self._live = None
                return None
        ahead, behind = live['front']
        return Battle(
            live['place'],
            ahead,
            behind,
            max(0.0, opacity),
            gap=live['gap'],
            passed=live['passed'],
            began=live['began'],
        )

    def held(self):
        """[(place fought for, the drivers' names)] of every battle now that has lasted `hold` seconds, the
        highest place first, banner or not: what the auto director (core.director) turns the camera to."""
        if self._clock is None:
            return []
        return [
            (place, names) for place, key, names in self._found if self._clock - self._since[key] >= self.hold
        ]

    def fighting(self, name):
        """Whether `name` is still close to the car ahead or behind (less than `fight_gap`), closing in or not and at
        once: looser than a battle, so the auto director stays with a fight whose gap stops shrinking for a moment
        (the user's AI race on build .99, 2026-12-06: battle shots ended after their least, 12 s, and the camera
        went to and fro between two cars as a battle came and went)."""
        return name in self.near

    def tightest(self, names):
        """The smallest gap in seconds between neighbours of a battle's `names` (in race order) at the last update,
        or None where none is known: how close an overtake is (the auto director's, core.director)."""
        found = [self.gaps[pair] for pair in itertools.pairwise(names) if pair in self.gaps]
        return min(found) if found else None

    def _battles(self, order, clock, gap_of, out):
        """[(place fought for, key, the drivers' names)] of the battles now, the highest place
        first: the groups, and the pairs not in one. The gaps' history and the times since kept
        up to date."""
        gaps = {}  # index of the car ahead -> its gap to the next car, in seconds
        for index in range(len(order) - 1):
            ahead, behind = order[index], order[index + 1]
            if not self._racing(ahead, out) or not self._racing(behind, out):
                continue
            seconds = gap_of(ahead, behind)
            if seconds is None:
                continue
            gaps[index] = seconds
            pair = (ahead.name, behind.name)
            history = [(at, g) for at, g in self._gaps.get(pair, ()) if clock - at <= self.over]
            history.append((clock, seconds))
            self._gaps[pair] = history
        seen = {(order[i].name, order[i + 1].name) for i in gaps}
        self.gaps = {(order[i].name, order[i + 1].name): seconds for i, seconds in gaps.items()}
        self.near = frozenset(
            name
            for i, seconds in gaps.items()
            if seconds < self.fight_gap
            for name in (order[i].name, order[i + 1].name)
        )
        for pair in list(self._gaps):
            if pair not in seen:  # no longer neighbours, or one is out: start afresh
                self._gaps.pop(pair, None)
        found, grouped = [], set()
        index = 0
        while index < len(order) - 1:
            end = index
            while end in gaps and gaps[end] <= self.group_gap:
                end += 1
            if end - index + 1 >= self.group_cars:  # cars index to end, each close behind the one ahead
                names = tuple(player.name for player in order[index : end + 1])
                found.append((index + 1, ('group', names[0]), names))
                grouped.update(range(index, end))
                index = end
            else:
                index += 1
        for index, seconds in gaps.items():
            if index in grouped:
                continue
            pair = (order[index].name, order[index + 1].name)
            if self._is_battle(self._gaps[pair], seconds):
                found.append((index + 1, ('pair', *pair), pair))
        found.sort(key=lambda battle: battle[0])
        now = {key for _place, key, _names in found}
        for key in list(self._since):
            if key not in now:
                del self._since[key]
        for _place, key, _names in found:
            self._since.setdefault(key, clock)
        return found

    def _is_battle(self, history, seconds):
        if seconds <= self.close:
            return True
        if seconds > self.gap:
            return False
        first_at, first = history[0]
        # Closing in over most of the span compared, so a single read just after a pass is not enough.
        return history[-1][0] - first_at >= self.over / 2 and first - seconds >= self.closing

    @staticmethod
    def _racing(player, out):
        """Whether `player` counts: in the race, out of the pits and past its opening lap."""
        if player.finished or player.in_pit or player.name in out or not got_going(player):
            return False
        return player.laps_completed >= 1

    def _showing(self, clock):
        if self._banner is None:
            return None
        place, names, began = self._banner
        opacity = banner_opacity(clock - began, self.shown, self.fade)
        if opacity is None:
            return None
        return Battle(place, names[0], names[1], opacity, group=names if len(names) > 2 else (), began=began)
