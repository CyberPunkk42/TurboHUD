"""TSU's race data from memory, and what the HUD shows of it.

The reader follows the game's own objects by name (see turbohud.core.il2cpp):

    TS.Services (static sm_instance)
      .m_activeServer.m_eventListener          the event controller
      .m_eventState                            TS.EventState
          .times                               race clock: ticks, time, time limit
          .players[i]                          TS.EventPlayer; the local one has
                                               m_localHumanIndex >= 0
              .m_stats                         TS.PlayerRaceStats
                  .m_lapsCompleted, .m_lapsToFinish, .m_finished
                  .m_checkpointTimesForLaps[lap].m_times      when each checkpoint of
                                               that lap was passed; [0] is the lap's start

All times are whole numbers in steps of 0.1 ms. A lap's time is the start of the next
lap minus its own start; the current lap is the race clock minus its start. A lap has a
fixed number of checkpoints (120 on the tracks seen); the current lap's list grows as
they are passed, so comparing the same checkpoint with the best lap gives the delta. Checked
against the game's own lap times on 2026-11-01: they match exactly.
"""

import dataclasses
import functools
import itertools
import logging
import math
import re
import statistics
import struct
import sys
import time
import typing
import zlib
from dataclasses import dataclass

from turbohud.core import carnames
from turbohud.core.arrows import MOVED_HEADING, STANDING_HEADING, moved_text, standing_text
from turbohud.core.battle import GROUP, class_title
from turbohud.core.class_registry import (
    CATEGORIES,
    RALLY_TAGS,
    TEAM_TAGS,
    class_colors,
    class_tag,
    paler,
    shown_code,
    team_tag,
)
from turbohud.core.classorder import class_ranks
from turbohud.core.crosshair import CrosshairView
from turbohud.core.deathmatch import DeathmatchDriver, DeathmatchView, LastWreck, Wreck
from turbohud.core.eventcolumns import (
    COLUMNS,
    EVENT,
    HEALTH,
    HEALTH_KINDS,
    HEALTH_ROOM,
    LIT_FIELDS,
    OUT_COLOUR,
    OUT_FIELDS,
    ROOM_BELOW,
    EventCounts,
    cells,
    has_event_columns,
    headings,
    health_text,
)
from turbohud.core.eventcolumns import ROOM as EVENT_ROOM
from turbohud.core.eventpoints import (
    EXTRAS,
    IN_TEAMS,
    RANKINGS,
    SCORING,
    SPREAD_TAG,
    EventScore,
    compared,
    leading_team,
)
from turbohud.core.fastest import TITLE as FASTEST_TITLE
from turbohud.core.flagalerts import feed_words, flag_team
from turbohud.core.flags import carried_mark, row_flag
from turbohud.core.hill import HillDriver, HillView, hill_moves, time_left
from turbohud.core.hud import (
    BANNER_TEXT,
    GEAR_STOPS,
    LEADER_LABEL,
    NEARBY_SHORT_ROWS,
    OVERTAKE_COLOUR,
    Row,
    Sectors,
    blend,
    clock,
    gear_blend,
    level_color,
    local_time_rows,
    with_code_room,
)
from turbohud.core.il2cpp import ARRAY_DATA, ARRAY_LENGTH, LIST_ITEMS, SIMPLE_TYPES, NotFound, ReadError
from turbohud.core.lapline import LapLineView, LineCar, lap_share
from turbohud.core.lineup import lineup_view
from turbohud.core.pitch import BOXES as PITCH_BOXES
from turbohud.core.pitch import MARKS as PITCH_MARKS
from turbohud.core.pitch import Part, Pitch, PitchView, as_on_map, goals_of, make_pitch
from turbohud.core.rockets import BOOST, FRONT, REAR, UNLIMITED, Facts, Load, Rockets
from turbohud.core.rockets import SECTIONS as ROCKETS_SECTIONS
from turbohud.core.session import (
    SessionDriver,
    SessionStandings,
    event_gains,
    finish_points,
    live_standings,
    session_places,
    worth_showing,
)
from turbohud.core.settings import LAP_COLUMNS, SESSION_PLACE, auto_preset_key, watched_mode
from turbohud.core.settings import WATCHING as WATCHED_KIND
from turbohud.core.soccer import BallSpeeds, ExtraTime, GoalList, SoccerView, Tally, fresh_goal, match_left
from turbohud.core.soccerplay import WAITED, Plays
from turbohud.core.sumo import FRESH_FOR, PushedOut, SumoDriver, SumoView
from turbohud.core.sumo import time_left as sumo_time_left
from turbohud.core.tagevent import TagDriver, TagEntry, TagView, TagWatch, seconds_it
from turbohud.core.teamscore import TeamScoreView, battle_left, team_score_view
from turbohud.core.trackmap import NO_CHECKPOINT, OFF_TRACK_LAYERS, lap_length, off_the_track
from turbohud.core.watched import WATCHING

log = logging.getLogger(__name__)

UNITS_PER_SECOND = 10_000
MINUTE = 60 * UNITS_PER_SECOND
# EventState.times: ticks, time, ..., time limit (int32 each).
TICKS_PER_SECOND = 50  # TSU's physics ticks (measured 2026-11-11: 50 a second of the race clock)
SHORTCUT_NO_LIMIT = 1e30  # a speed cap above this is TSU's 'no limit' (the largest float)
TIMES_TICKS, TIMES_NOW, TIMES_LIMIT = 0, 4, 20
# How far the HUD runs the current lap on by itself between two reads.
MAX_EXTRAPOLATION = 1.0  # seconds

# TS.ContactRulesType, how cars may touch: Normal 0, Pro Rules 1, Ghost Mode 2, Equal Ghosts 3, Fragile Pro 4, Reverse Pro 5
# (the names' order in the game's metadata; 0, 2 and 3 seen in saved events, 3 in qualifying, 2026-12-20).
GHOST_RULES = frozenset({2, 3})

# What the live reader is doing, for Snapshot.status.
EVEN = 5  # under half a millisecond: shown as 0.000, neither ahead nor behind
DELTA_PLACES = 2  # the delta to the best lap in hundredths: a third digit changed at every read
DELTA_EVEN = 50  # under half a hundredth: shown as 0.00, neither ahead nor behind
SESSION_BEST_COLOR = '#c77dff'  # purple, as in F1: the fastest lap of anyone in the race
PERSONAL_BEST_COLOR = '#5ee07a'  # green: the driver's own best (the HUD's 'ahead' colour)
LAP_FLASH = 6 * UNITS_PER_SECOND  # how long the track map's road shows a fast lap's colour
SECTOR_SLOW_COLOR = '#c9a227'  # dark yellow: a sector slower than the driver's best
SECTORS_WITHOUT_LINES = 3  # sectors of a lap on a track without sector lines, as in F1
CHECKPOINT_SECTOR = 0  # TS.CheckpointType.Sector (Normal is 1, Minor 2), from the game's metadata

WAITING_FOR_GAME = 'waiting for game'
WAITING_FOR_RACE = 'waiting for race'
STARTING = 'race starting'  # a session is on and its race is being set up (loading, grid)
RACING = 'racing'


@dataclass(frozen=True)
class LapState:
    clock: int  # race clock, 0.1 ms
    time_limit: int
    laps_completed: int
    laps_to_finish: int
    lap_starts: list  # when each started lap began, 0.1 ms
    finished: bool = False
    checkpoints: tuple = ()  # per started lap, when each checkpoint was passed, 0.1 ms
    position: tuple | None = None  # the car's (x, z)
    gates: tuple = ()  # the checkpoint lines, ((x1, z1), (x2, z2)), in checkpoint order
    sector_lines: tuple = ()  # the checkpoints the track's maker made sector lines, in order
    car: 'CarState | None' = None  # fuel, tires and speed, where the game has them
    players: tuple = ()  # every player in the race (PlayerState), the local one included
    draft: 'DraftSettings | None' = None  # the event's drafting, None where it is off
    ghosted: bool = (
        False  # the cars cannot collide (contact_rules: TSU's Ghost Mode, Equal Ghosts); False where not read
    )
    spectating: bool = False  # the player only watches: no car, the lap counts are the leader's
    on_a_track: bool = True  # a race mode (a circuit, or A to B): False in arena modes, without a map
    shortcut_seconds: float = 0.0  # how long TSU slows a car for a shortcut here (0: not known, or off)
    # The event's tire compounds: their names, or only how many where those are not read (compound_mark); None: neither.
    compounds: int | tuple | None = None
    pit_laps: frozenset = frozenset()  # the own car's laps (from 0) seen in the pit area: not its usual pace
    track: str = ''  # the track's name (EventState.m_level.m_properties.name); '' where not read
    # The track's sun: where it sets, in degrees clockwise from up on the map (_read_sun); None: not read.
    sun_direction: float | None = None
    replay: bool = False  # a replay plays: "you" is the driver its camera follows
    paused: bool = False  # the replay stands paused: the HUD stays though the clock stands
    hotlapping: bool = False  # a hotlapping event (how qualifying is run): ranked by best lap, not race order
    # Whether the race camera sits at the driver (a "CAM 5" view: cockpit_camera); None: not read.
    cockpit: bool | None = None
    # While spectating: the driver TSU's spectator camera follows (spectated_driver); None: not read.
    followed: str | None = None
    # Whether TSU's own HUD shows (native_hud: Space hides and shows it); None: not read.
    native_hud: bool | None = None
    # In a replay: whether TSU's replay control bar shows (replay_controls: pause, play, fast forward); None: not read.
    replay_controls: bool | None = None
    # The standings of the session the event runs in (core.session.SessionStandings); None: none, or not read.
    session: 'SessionStandings | None' = None
    # The arena mode (LapReader._arena_kind: 'ctf', 'sumo', 'soccer' ...; settings.ARENA_MODES); '' on a track.
    arena: str = ''
    special_stage: bool = (
        False  # a track from A to B, TSU's special event (SPECIAL_STAGE); False where not read
    )
    # In a team battle (capture the flag): each team's score and flags carried (_team_score); None outside one.
    team_score: 'TeamScoreView | None' = None
    # In a King of the hill: who is on it and each driver's time (_hill_view); None in any other event.
    hill: 'HillView | None' = None
    # In a Sumo: who is still in, who is out and by whom (_sumo_view); None in any other event.
    sumo: 'SumoView | None' = None
    # In a deathmatch, with teams or without: each car's health, who was wrecked by whom (_deathmatch_view); else None.
    deathmatch: 'DeathmatchView | None' = None
    # In a Tag: who is it, who tagged whom (_tag_view); None in any other event.
    tag_event: 'TagView | None' = None
    # In a Soccer match: its score, clock and goals (_soccer_view); None in any other event.
    soccer: 'SoccerView | None' = None
    # The player's boosters and rockets (_rockets); None in an event without them.
    rockets: 'Rockets | None' = None
    # In a Soccer match: the stadium from above (_soccer_pitch), and each ball's (x, y, z, velocity x, velocity z), y up.
    pitch: 'Pitch | None' = None
    balls: tuple = ()

    @property
    def lap_times(self):
        return [b - a for a, b in zip(self.lap_starts, self.lap_starts[1:])][: self.laps_completed]

    @property
    def current_lap(self):
        return self.clock - self.lap_starts[-1] if self.lap_starts else None

    @property
    def last_lap(self):
        return self.lap_times[-1] if self.lap_times else None

    @property
    def best_lap(self):
        return min(self.lap_times) if self.lap_times else None

    @property
    def best_lap_index(self):
        times = self.lap_times
        return times.index(min(times)) if times else None

    @property
    def delta_to_best(self):
        """This lap against the best lap: negative is ahead, positive behind; None on the
        first lap or before the first checkpoint.

        Live where the car's position and the checkpoint lines are known: how far the car
        is between the last line passed and the next gives the moment the best lap was at
        the same place (between its times at those lines), compared with the race clock.
        Otherwise at the last checkpoint both laps passed."""
        best_index = self.best_lap_index
        if best_index is None or len(self.checkpoints) < 2 or best_index >= len(self.checkpoints) - 1:
            return None
        current, best = self.checkpoints[-1], self.checkpoints[best_index]
        return self._delta(current, best, self.lap_starts[best_index + 1])

    def delta_to(self, lap):
        """As delta_to_best, against `lap`: its times from its start to each checkpoint and to the line (core.savedlaps). Known
        from the first lap on."""
        if not self.checkpoints or not self.checkpoints[-1] or len(lap) < 2:
            return None
        return self._delta(self.checkpoints[-1], lap[:-1], lap[-1])

    def _delta(self, current, best, finish):
        live = self._live_delta(current, best, finish)
        if live is not None:
            return live
        for k in range(min(len(current), len(best)) - 1, 0, -1):
            if _passed(current, k) and _passed(best, k):
                elapsed = current[k] - current[0]
                return elapsed - (best[k] - best[0]) if elapsed > 0 else None
        return None

    def stretch(self):
        """Where the car is in the current lap, for live comparisons with the best lap:
        (first line of the run just passed, line passed last, next line with a time of
        its own, last line of that run, share of the way from one to the next), or None
        without position, track or a best lap. The next line is len(best) for the finish.
        """
        best_index = self.best_lap_index
        if best_index is None or len(self.checkpoints) < 2 or best_index >= len(self.checkpoints) - 1:
            return None
        return self._stretch(self.checkpoints[-1], self.checkpoints[best_index])

    def _stretch(self, current, best):
        k = len(current) - 1  # the last line passed in this lap
        if self.position is None or len(self.gates) != len(best) or k >= len(best):
            return None
        # Some lines record the same time as the one before (lines 1 and 119 on the tracks
        # seen): TSU counts them passed together, before the car is really there. The
        # stretch then starts at the first line of such a run.
        start = k
        while start > 0 and current[start] == current[start - 1]:
            start -= 1
        # The next line with a time of its own: a line at the same spot as the one just
        # passed (lines 7, 13, 24 ... on the tracks seen) gets the same time but is only
        # written when the car reaches the line after it.
        following = k + 1
        while following < len(best) and best[following] == best[k]:
            following += 1
        end = following
        while end + 1 < len(best) and best[end + 1] == best[following]:
            end += 1
        # A checkpoint can be several line pieces with the same time (a wide track split
        # in two, or one line twice): the nearest piece counts.
        behind = [self.gates[i] for i in range(start, k + 1)]
        ahead = [self.gates[i % len(self.gates)] for i in range(following, end + 1)]
        return start, k, following, end, gate_share(behind, ahead, self.position)

    def _live_delta(self, current, best, finish):
        """`finish`: when the lap `best` ended."""
        place = self._stretch(current, best)
        if place is None:
            return None
        start, _k, following_line, _end, share = place
        if not (_passed(current, start) and _passed(best, start)):
            return None
        if following_line == len(best):
            following = finish  # the next line is the finish
        elif _passed(best, following_line):
            following = best[following_line]
        else:
            return None
        best_here = best[start] + share * (following - best[start]) - best[0]
        elapsed = self.clock - current[0]
        return round(elapsed - best_here) if elapsed > 0 else None

    def live_fuel_trend(self, marks, starts, laps):
        """Like fuel_trend, but the recent laps' use is taken at the car's place between
        two checkpoints (as for the live delta), not at the last checkpoint: otherwise
        this lap's use, which keeps growing, is held against a fixed number until the
        next line, and the balance swings at every checkpoint. None where the place is
        not known (then fuel_trend, by checkpoint, serves). `laps`: the laps to compare with (usual_laps)."""
        car, place = self.car, self.stretch()
        if car is None or place is None:
            return None
        start, k, following, end, share = place
        lap = len(self.checkpoints) - 1
        lap_length = len(self.checkpoints[self.best_lap_index])
        if k < MIN_TREND_CHECKPOINT or lap not in starts or car.fuel_used < starts[lap]:
            return None
        references = []
        for earlier in laps:
            next_start = starts[earlier + 1]
            mark = marks.get(earlier, {})
            # Lines passed together have one mark, under whichever of them was seen.
            before = next((mark[i] for i in range(start, k + 1) if i in mark), None)
            if following == lap_length:
                after = next_start  # the next line is the finish
            else:
                after = next((mark[i] for i in range(following, end + 1) if i in mark), None)
            if before is None or after is None or not starts[earlier] <= before <= after:
                continue
            references.append(before + share * (after - before) - starts[earlier])
        if not references:
            return None
        return (car.fuel_used - starts[lap]) - sum(references) / len(references)

    @property
    def laps_to_go(self):
        """Laps still to drive, the current one's rest included: by the lap limit, and
        by the time limit at the usual recent lap times (the lap in which time runs out is
        finished); the smaller. None without a limit or a lap time to go by.

        The laps in the pits, the first and slow ones are left out (usual_laps): with them, the
        laps left in 28 recorded timed races were right at 74 % of the laps, one or more too few
        at 18 %; without them at 84 % and 5 % (2026-12-16)."""
        times = dict(enumerate(self.lap_times))
        if not times or self.current_lap is None:
            return None
        usual = [lap for lap in times if lap > 0 and lap not in self.pit_laps]
        laps = usual_laps(usual or [lap for lap in times if lap not in self.pit_laps] or times, times)
        lap_time = sum(times[lap] for lap in laps) / len(laps)
        progress = min(max(self._lap_driven(lap_time), 0.0), 0.99)
        options = []
        if self.laps_to_finish:
            options.append(self.laps_to_finish - self.laps_completed - progress)
        if self.time_limit > 0:
            left = max(self.time_limit - self.clock, 0)
            options.append(math.ceil(progress + left / lap_time) - progress)
        return max(min(options), 0.0) if options else None

    def _lap_driven(self, lap_time):
        """How much of the current lap is driven, 0 to 1: by where the car is, as the best lap was there
        (the live delta), so the time standing in the pits does not count as driving; by the lap's time so
        far against `lap_time` where that is not known."""
        delta = self.delta_to_best
        if delta is not None and self.best_lap:
            return (self.current_lap - delta) / self.best_lap
        return self.current_lap / lap_time

    @property
    def before_lights_out(self):
        """Whether a race the player drives stands on the grid, its lights not out: lap 1 has not
        begun on the race clock (TSU starts the first lap as the lights go out). Not in hotlapping, an
        arena event, a replay or spectating, which have no lights to wait for or no first lap of the
        player's own."""
        if self.hotlapping or not self.on_a_track or self.replay or self.spectating:
            return False
        return not self.lap_starts or self.clock < self.lap_starts[0]

    @property
    def time_left(self):
        """The time left of a timed race, 0.1 ms; None without a time limit. TSU's race clock runs
        from the grid, and its time limit counts the lights too: the time left counted down through
        them, ending on the race's length (10:00) as the lights went out, so it told when they would,
        also with 5 lights, which go out at random (reported by the user on 2026-11-20). Until the
        lights are out (before_lights_out) it stands at the race's length in whole minutes, the
        lights left out; None for a race under a minute, which has no whole one."""
        if self.time_limit <= 0:
            return None
        left = self.time_limit - self.clock
        if self.before_lights_out:
            whole = left // MINUTE * MINUTE
            return whole if whole > 0 else None
        return left

    @property
    def lap_number(self):
        return (
            min(self.laps_completed + 1, self.laps_to_finish)
            if self.laps_to_finish
            else self.laps_completed + 1
        )


def lights_out_seen(state, waiting):
    """Whether `state`'s race still waits for its lights (LapState.before_lights_out), logging once
    the read the lights are seen going out after `waiting` (the last read's answer; None: no read
    yet), with the race clock, when lap 1 began and the time left: the time left counts from there
    (time_left), which the log shows as it was in the race."""
    now = state.before_lights_out
    if waiting and not now:
        began = state.lap_starts[0] / UNITS_PER_SECOND if state.lap_starts else None
        left = state.time_left
        log.info(
            'race: lights out, race clock %.2f s, lap 1 began at %s s; %s',
            state.clock / UNITS_PER_SECOND,
            f'{began:.2f}' if began is not None else '?',
            f'{left / UNITS_PER_SECOND:.2f} s left' if left is not None else 'no time limit',
        )
    elif waiting is None and now and state.time_limit > 0:
        log.info(
            'race: on the grid, race clock %.2f s, time limit %.2f s: shown as %s until the lights are out',
            state.clock / UNITS_PER_SECOND,
            state.time_limit / UNITS_PER_SECOND,
            clock(state.time_left // UNITS_PER_SECOND) if state.time_left else 'no time',
        )
    return now


def _segment_distance(gate, point):
    """How far `point` is from a checkpoint line piece (not the endless line through it)."""
    (x1, z1), (x2, z2) = gate
    dx, dz = x2 - x1, z2 - z1
    length = dx * dx + dz * dz
    along = 0.0 if not length else min(max(((point[0] - x1) * dx + (point[1] - z1) * dz) / length, 0.0), 1.0)
    return math.hypot(point[0] - (x1 + along * dx), point[1] - (z1 + along * dz))


def gate_share(behind, ahead, point):
    """How far `point` is from one checkpoint to the next, 0 to 1, by its distance to
    each: the line pieces just passed (`behind`) and those to come (`ahead`), a gate or
    a list of them, the nearest piece counting."""
    if behind and isinstance(behind[0][0], (int, float)):
        behind = [behind]
    if ahead and isinstance(ahead[0][0], (int, float)):
        ahead = [ahead]
    before = min(_segment_distance(gate, point) for gate in behind)
    after = min(_segment_distance(gate, point) for gate in ahead)
    return before / (before + after) if before + after else 0.0


def written_times(times, earlier=0):
    """A lap's checkpoint times `times` up to the first one TSU has not written yet. Read
    while the game adds a time, the newest slot can still hold 0: in a race's fourth lap a
    car's gap to the leader showed -254.942 for a few frames, and the standings' columns moved
    out for the wider text (seen in a tester's video, 2026-11-21). A time is 0 only at the very
    start of a race: the first time of a lap when `earlier` (the last time before it) is 0."""
    for k, passed_at in enumerate(times):
        if passed_at == 0 and (k or earlier):
            return times[:k]
    return times


def _passed(times, k):
    return times[k] != NO_CHECKPOINT and times[k] >= times[0]


# TS.TireWearSettings (constants from the game's metadata, 2026-11-17): a tire wears at least
# StandardTireWearPerSecond driving at full speed on a plain road (16 a tick), and is worn out when its
# wear reaches its compound's endurance (compound1Endurance to compound3Endurance, in such seconds,
# MinTireEndurance to MaxTireEndurance) times that: TS.TireCompoundProperties.maxTireWear. TSU's own
# Tires percentage counts against that (a player's 95 % where 5,760,000 gave 97 %, 2026-11-17).
STANDARD_TIRE_WEAR_PER_SECOND = 800
MIN_TIRE_ENDURANCE, MAX_TIRE_ENDURANCE = 30, 7200
ENDURANCE_FIELDS = ('compound1Endurance', 'compound2Endurance', 'compound3Endurance')
# TS.TireWearSettings.MaxTireWear: the most endurance's wear, used where the compound's is not read.
MAX_TIRE_WEAR = MAX_TIRE_ENDURANCE * STANDARD_TIRE_WEAR_PER_SECOND  # 5,760,000
# TS.VehicleState.tireCompoundAndChangeTicks holds the car's tire compound in its lowest bits
# (TS.TireWearSettings.BitsForTireCompound = 2, from the game's metadata, 2026-11-12) and the
# tire change's ticks above them: a change of 600 ticks (12 s) counted to 2400 with compound 0.
COMPOUND_BITS = 2
COMPOUND_MASK = (1 << COMPOUND_BITS) - 1
TIRE_CHANGE_END = 2400 >> COMPOUND_BITS  # ticks: a 12 s tire change's end (seen in the stops of 2026-11-05)
# The event's own tire change length (TS.TireWearSettings, names from the game's metadata, 2026-12-12): in ticks, else
# in seconds; TIRE_CHANGE_END where neither is read. A player's 2 s changes showed no progress against 12 s
# (reported by the user on 2026-12-12; recordings: 2 s and 12 s changes, the ticks counting 1 a tick to it).
TIRE_CHANGE_FIELDS = (('tireChangeTicks', 1), ('tireChangeTime', TICKS_PER_SECOND))
MAX_CHANGE_TICKS = 3600 * TICKS_PER_SECOND  # more than this is no change length (a field misread)
MAX_COMPOUNDS = 3  # TS.TireWearSettings.MaxTireCompoundCount: an event has 1 to 3 compounds
# TS.TeamSettings.MaxTeamCount: TSU has a colour and a name for 10 teams (class_registry.TEAMS).
TEAMS_MOST = 10
# The names an event gives its compounds (TS.TireWearSettings.compound1Name on, a TS.TireCompoundName: its names
# in the metadata's order, 2026-12-16).
COMPOUND_NAME_FIELDS = ('compound1Name', 'compound2Name', 'compound3Name')
COMPOUND_NAMES = ('Soft', 'Medium', 'Hard')
KMH_PER_MPH = 1.609344
SPEED_TO_KMH = 3.6  # m_forwardSpeed is taken as metres per second (not yet compared in game)
# The laps averaged for the fuel and tire use per lap and the lap time (usual_laps). Compared over 391 recorded
# races (2026-12-16): against the laps that followed, the last 5 laps without the first, pit and slow ones were
# typically 1.3 % off for fuel where the last 3 in a row were 1.9 %, and right after a stop 1.5 % against 3.2 %.
PER_LAP_LAPS = 5
USUAL_OF = 7  # a lap is slow against the middle one of this many
SLOW_LAP = 1.07  # times that: a spin, traffic, a repair lap
LIFT_MIN_KMH = 5  # slower than this is standing, not lifting
EVEN_FUEL = 0.01  # a fuel trend under 1 % of a lap's use is neither saving nor not
MIN_TREND_CHECKPOINT = 2  # too early in a lap to compare before this checkpoint


def usual_laps(laps, times, most=PER_LAP_LAPS):
    """The last `most` of `laps` (lap indexes) driven at the usual pace: not slower than SLOW_LAP times the middle
    of the last USUAL_OF. `times` is {lap: its time}; a lap without one counts."""
    laps = sorted(laps)
    recent = [times[lap] for lap in laps[-USUAL_OF:] if times.get(lap, 0) > 0]
    if recent:
        slow = statistics.median(recent) * SLOW_LAP
        laps = [lap for lap in laps if times.get(lap, 0) <= slow]
    return laps[-most:]


def lap_uses(starts, pit_laps):
    """{lap: what it used}, from `starts` ({lap: the amount used when it began}), of the whole laps that tell the
    usual use: not the first (from a standing start it burns about 13 % more fuel, measured over 1762 starts), not
    one in the pits (a short refuelling hides in it: 7 in 10 laps with a stop looked like a normal lap)."""
    return {
        lap: starts[lap + 1] - used
        for lap, used in starts.items()
        if lap > 0 and lap not in pit_laps and starts.get(lap + 1, used - 1) >= used
    }


def fuel_trend(marks, starts, lap, checkpoint, used, laps):
    """This lap's fuel use so far minus the average use of `laps` (usual_laps) up to the
    same checkpoint. `marks` is {lap: {checkpoint: fuel used when it was passed}},
    `starts` {lap: fuel used when it began}. None too early in a lap, without earlier
    laps to compare, or across a pit stop (fuel used went down)."""
    if checkpoint < MIN_TREND_CHECKPOINT or lap not in starts or used < starts[lap]:
        return None
    references = []
    for earlier in laps:
        mark = marks.get(earlier, {})
        passed = mark.get(checkpoint, mark.get(checkpoint - 1))
        if passed is None or passed < starts[earlier]:
            continue
        references.append(passed - starts[earlier])
    if not references:
        return None
    return (used - starts[lap]) - sum(references) / len(references)


def change_share(ticks, length):
    """How far a tire change has come, 0 to 1: `ticks` of its `length` (both in ticks); 0 with none under way."""
    return ticks / length if length > 0 and 0 < ticks <= length else 0.0


@dataclass(frozen=True)
class CarState:
    """The local car: what it has used up and how fast it goes."""

    fuel_on: bool
    fuel_used: int  # TS.VehicleState.fuelConsumption: 150 a second at full throttle
    fuel_tank: int  # a full tank in the same units (the event's fuel settings)
    tires_on: bool
    tire_wear: int  # TS.VehicleState.tireWear, worn out at tire_max
    speed: float  # forward speed, game units (metres) a second
    fuel_per_lap: float | None = None  # average of the last laps, same units
    wear_per_lap: float | None = None
    fuel_trend: float | None = None  # this lap's use so far minus the recent laps' at the same checkpoint
    throttle: float | None = None  # 0 to 1, None where unknown
    brake: float | None = None
    health: float | None = None  # 0 to 1 (hit points of the most), None without damage
    downforce_from: float | None = None  # health under which the car loses downforce
    slowed_from: float | None = None  # health under which it is slower
    draft: float | None = None  # 0 to 1: how strong the slipstream is, of the event's most; None: no drafting
    draft_downforce_loss: float = 0.0  # 0 to 1: downforce lost to the slipstream now
    draft_last_lap: float | None = None  # 0 to 1: share of the last lap spent in a slipstream
    tire_change: float = 0.0  # 0 to 1: how far a tire change in the pits has come
    tire_change_seconds: float = 0.0  # a tire change's whole length, seconds (the event's); 0 not known
    tire_max: int = MAX_TIRE_WEAR  # the wear at which this compound is worn out (tire_limits)
    compound: int | None = None  # its tires' compound; stopped in the pits, the one picked by steering
    # The event's compounds: (name, the wear at which it is worn out) each; the name '' where not read.
    compounds: tuple = ()
    # Read only in the pit area, for the Pit stop section (LapReader._pit_rates); None: not read.
    refuel_rate: float | None = None  # fuel a second, in fuel_used's units
    repair_rate: float | None = None  # health a second, 0 to 1
    body: int | None = None  # which of TSU's 18 bodies the car has (TS.VehicleModelType)
    # The engine sound's gear (1 the lowest) and pitch, which rises with the revs: TSU's cars have no
    # gearbox of their own, the sound has one (TS.EngineAudio). None where not read.
    gear: int | None = None
    revs: float | None = None
    reversing: bool = False  # TS.VehicleState.reversing: the gear shows R (the sound has no reverse gear)
    steering: float | None = None  # -1 full left to 1 full right (LapReader._steering); None: not read
    # Whether TSU has the player's controller active (LapReader._controller_active): True a controller,
    # False the keyboard, None not read.
    controller: bool | None = None

    @property
    def damage_effect(self):
        """'slowed', 'downforce' or None: what the damage does to the car now."""
        if self.health is None:
            return None
        if self.slowed_from is not None and self.health < self.slowed_from:
            return 'slowed'
        if self.downforce_from is not None and self.health < self.downforce_from:
            return 'downforce'
        return None

    @property
    def saving(self):
        """True when this lap uses less fuel than the recent ones so far, False when more,
        None when about the same or not known yet."""
        if (
            self.fuel_trend is None
            or not self.fuel_per_lap
            or abs(self.fuel_trend) < EVEN_FUEL * self.fuel_per_lap
        ):
            return None
        return self.fuel_trend < 0

    @property
    def fuel_left(self):
        """0 to 1, or None without fuel."""
        if not self.fuel_on or self.fuel_tank <= 0:
            return None
        return min(max(1 - self.fuel_used / self.fuel_tank, 0.0), 1.0)

    @property
    def tire_wear_shown(self):
        """The wear to show: during a tire change it falls with the change's progress. The
        game holds tireWear until the change ends and only then sets it to 0."""
        return self.tire_wear * (1 - self.tire_change)

    @property
    def tires_left(self):
        if not self.tires_on:
            return None
        return min(max(1 - self.tire_wear_shown / self.tire_max, 0.0), 1.0)

    @property
    def fuel_laps(self):
        """How many laps the fuel lasts at the recent use, or None."""
        if self.fuel_left is None or not self.fuel_per_lap:
            return None
        return (self.fuel_tank - self.fuel_used) / self.fuel_per_lap

    @property
    def change_left(self):
        """Seconds left of a tire change under way, or None (asked for by the user on 2026-12-12: shown as the
        shortcut penalty's seconds are). None once it is done: TSU keeps the full count until the car drives off,
        so a refuelling longer than the change left "change 0.0s" standing (seen in a recording, 2026-12-15)."""
        if not 0 < self.tire_change < 1 or not self.tire_change_seconds:
            return None
        return (1 - self.tire_change) * self.tire_change_seconds

    @property
    def tire_laps(self):
        if self.tires_left is None or not self.wear_per_lap:
            return None
        return max(self.tire_max - self.tire_wear_shown, 0) / self.wear_per_lap

    @property
    def kmh(self):
        return abs(self.speed) * SPEED_TO_KMH

    @property
    def lifting(self):
        """Rolling on without throttle or brake (coasting); False when not known."""
        if self.throttle is None or self.brake is None:
            return False
        return self.throttle == 0 and self.brake == 0 and self.kmh >= LIFT_MIN_KMH


def tire_limits(endurances):
    """The wear at which each compound is worn out, from the event's endurances in seconds
    (TS.TireWearSettings.compound1Endurance on): MAX_TIRE_WEAR for one that is None or out of
    the game's range."""
    return tuple(
        e * STANDARD_TIRE_WEAR_PER_SECOND
        if e is not None and MIN_TIRE_ENDURANCE <= e <= MAX_TIRE_ENDURANCE
        else MAX_TIRE_WEAR
        for e in endurances
    )


def lap_start_seen(starts, lap, checkpoint):
    """Whether to note the fuel and tire wear now as lap `lap`'s start (`starts`: {lap: noted so far}): only where it
    was seen, at the line (`checkpoint`, the last passed in the lap, 0 for the line itself) or straight on from the lap
    before. A car followed from the middle of a lap (another driver in a replay or spectating, or TurboHUD started
    late) counted its half lap as a whole one, and its Finish was far too high (reported by the user on 2026-12-11)."""
    return lap >= 0 and lap not in starts and (checkpoint <= 0 or lap - 1 in starts)


class FuelRates:
    """Every car's fuel use per lap, from the fuel left read for the Standings' Fuel column (PlayerState.fuel_left,
    the other cars' once a second): what the Fuel and Finish of a car the camera has just turned to go by, until
    TurboHUD has watched that car through a whole lap itself (reported by the user on 2026-12-11: in a replay Finish
    showed numbers that made no sense for the race after each change of camera). A car's lap counts only from a
    lap whose start was seen (its first lap seen may be half done), and as for the own car (per_lap): not the
    race's first, one in the pits or a slow one; its laps going back (a replay rewound) forget it."""

    def __init__(self, laps=PER_LAP_LAPS):
        self.laps = laps
        self._starts = {}  # name -> {lap index: fuel used (0 to 1) as it began, None for the lap first seen}
        self._pit_laps = {}  # name -> {laps seen in the pits}
        self._times = {}  # name -> {lap index: its time}

    def update(self, players):
        for player in players:
            left = getattr(player, 'fuel_left', None)
            if left is None:
                continue
            lap = player.laps_completed
            starts = self._starts.get(player.name)
            if starts is not None and starts and lap < max(starts):
                starts = None  # back in the race: a replay rewound
            if starts is None:
                # Seen first at its lap's start (on the grid, say: no checkpoint of the lap passed), or from the
                # middle of a lap, which does not count.
                passed = player.checkpoints[lap] if lap < len(player.checkpoints) else ()
                self._starts[player.name] = {lap: 1 - left if len(passed) <= 1 else None}
                self._pit_laps[player.name] = set()
                self._times[player.name] = times_of_laps(player.checkpoints)
            elif lap not in starts:
                starts[lap] = 1 - left
                self._times[player.name] = times_of_laps(player.checkpoints)
            if player.in_pit:
                self._pit_laps[player.name].add(lap)

    def per_lap(self, name):
        """The share of the tank `name` uses a lap, over its last `laps` usual laps, or None."""
        starts = {lap: used for lap, used in self._starts.get(name, {}).items() if used is not None}
        return per_lap(starts, self._pit_laps.get(name, ()), self._times.get(name), self.laps) or None


def per_lap(starts, pit_laps=(), times=None, most=PER_LAP_LAPS):
    """Average use per lap from `starts` ({lap: the amount used when it began}) over its last `most` usual laps
    (lap_uses, usual_laps by `times`, {lap: its time}); None before one. A pit stop between them does not matter:
    each lap is counted by itself, and TSU wears every compound by the same amount a lap (medium and hard within
    0.2 % of soft, the same drivers in 40 recorded races, 2026-12-16)."""
    uses = lap_uses(starts, pit_laps)
    laps = usual_laps(uses, times or {}, most)
    return sum(uses[lap] for lap in laps) / len(laps) if laps else None


def times_of_laps(checkpoints):
    """{lap: its time} of the whole laps in `checkpoints` (each lap's checkpoint times, its start the first)."""
    return {
        lap: after[0] - passed[0]
        for lap, (passed, after) in enumerate(itertools.pairwise(checkpoints))
        if passed and after
    }


# Where TSU keeps the event's type: m_eventMode in TS.EventSettings (seen 2026-11-08 in an online
# race); the others are names from its metadata, in case a version moves it.
EVENT_TYPE_FIELDS = ('m_eventMode', 'm_eventType', 'eventType', 'eventMode', 'm_gameMode', 'gameMode')
# Logged next to it: what kind of level the event runs on (a track, an arena), perhaps the better sign.
LEVEL_TYPE_FIELD = 'm_initializedLevelType'
# TS.LevelType's number of a track from A to B (SpecialStage), from the game's metadata and in recordings' files (2026-12-23;
# experiments/README.md); a circuit's 0 is seen live, this not.
SPECIAL_STAGE = 1
# The event modes driven on a track; TSU's others: Battle, Collector, Hill, Soccer, Sumo, Tag.
TRACK_MODES = ('TS.RaceEventMode',)
# TSU's arena modes by the class of its event mode (settings.ARENA_MODES); a battle by its TS.BattleMode as well.
ARENA_KINDS = {
    'TS.SumoEventMode': 'sumo',
    'TS.TagEventMode': 'tag',
    'TS.HillEventMode': 'hill',
    'TS.SoccerEventMode': 'soccer',
    'TS.CollectorEventMode': 'collector',
}
BATTLE_MODE = 'TS.BattleEventMode'
BATTLE_KINDS = {
    0: 'ctf',
    1: 'infiltration',
    2: 'deathmatch',
    3: 'teamdeathmatch',
}  # TS.BattleMode's values in order
REFERENCE_TYPES = (0x12, 0x15, 0x1C)  # class, generic instance, object: a field holding an address


def logic_mode(logic_class):
    """The event mode an event logic's class names ('TS.SoccerLogic' -> 'TS.SoccerEventMode', 'TS.RaceLogic' ->
    'TS.RaceEventMode'), for a logic without m_eventSettings; None for a class not named so."""
    namespace, dot, name = logic_class.rpartition('.')
    if not name.endswith('Logic') or name == 'Logic':
        return None
    return f'{namespace}{dot}{name[: -len("Logic")]}EventMode'


# The four wheels' surfaces in a car's TS.WheelUpdater (CarStateUpdater.wheels), each a TS.TSMaterialProperties.
WHEEL_SURFACES = (
    'm_surfaceMaterialFront1',
    'm_surfaceMaterialFront2',
    'm_surfaceMaterialBack1',
    'm_surfaceMaterialBack2',
)
CLIENT_SEARCH_EVERY = 10.0  # seconds between searches for an online race while there is none
CLIENT_SEARCH_MOST = 60.0  # the wait doubles up to this while an event holds no race to read
# For this long after a search first found nothing, the wait stays CLIENT_SEARCH_EVERY: a player
# joining a race in progress sees it set up a little later. Only then does the wait grow, for
# sessions that hold no race at all (a custom session).
CLIENT_SEARCH_QUICK_FOR = 60.0
# While there is no race and TSU's log gives no word of one, a quick look where the last race was, this
# often (from the end of the last look): a new race shows within seconds, not at the next search (a
# tester's Mac, 2026-11-11: about 10 s after the start, up to about 20 s, and 60 s after a long lobby).
QUICK_LOOK_EVERY = 2.0
CLIENT_SPECTATE_EVERY = 30.0  # the same while the race last watched has its clock standing
SPECTATE_STILL = 5.0  # seconds a watched race's clock may stand before it counts as over
REPLAY_STILL = 10.0  # seconds a replay's clock may stand, not paused, before it counts as closed
# A replay lost (rewound: TSU rebuilds its race for a moment; or standing) is looked at again at every
# read for this long before only a search can find a replay: a search takes about 10 s on Windows, and
# the HUD came back about 30 s after a rewind (reported by the user on 2026-11-13).
REPLAY_BACK_FOR = 60.0
# No search this long after one was lost: TSU is then often loading a recording, and the search, which reads all of the
# game's data, ran beside it for about 8 s, the HUD waiting for its end (reported by the user on 2026-12-23).
REPLAY_LOADS = 12.0
REPLAY_LOOK_EVERY = 0.5  # and while a search does run, it is looked at this often
# Other cars' slowly changing state (pit area, hit points, respawns, tire compound, the surfaces under
# their wheels) is read once a second, not at every read: a tester's TSU in CrossOver stuttered as
# the reads grew to about 80 of the game's memory each, ten a second (2026-11-12). The player's own
# car, positions, speeds and laps are read every time.
# A Unity object's native counterpart (UnityEngine.Object.m_CachedPtr, after the object header), and a native
# GameObject's activeSelf in it (TSU's Unity, found on 2026-12-07 with the replay control bar: replay_controls).
UNITY_CACHED_PTR = 0x10
GAME_OBJECT_ACTIVE = 0x56
FULL_READ_EVERY = 1.0
SESSION_DRIVERS_MOST = 100  # rows of a session's standings read at most (TSU's m_maxPlayerCount was 100)
CLIENT_LOG_EVERY = 2.0  # seconds between looks at TSU's log while it says no event runs
# The race camera at the driver (LapReader.cockpit_camera): TS.CameraPositionMode AlignTarget (a camera
# that turns with the car), at most this far from it (game units; a car is CAR_LENGTH long): a far
# AlignTarget camera is a third-person view all the same.
COCKPIT_POSITION = 3
COCKPIT_MOST_DISTANCE = 4.0
# While TSU's log says no event runs, a replay may still play (the log says nothing of replays): a
# search for one this long after the log first says so, the wait doubling up to REPLAY_SEARCH_MOST
# (a search reads all of the game's data: on Windows about 8 s of a CPU core). A recording just
# opened (its access time) brings the search on at once.
REPLAY_SEARCH_MOST = 60.0
LEVEL_SETTLES = 1.0  # seconds from TSU having loaded a level to its race or replay being there to find
LEVEL_LOADED = 'TSU has loaded a level'  # and why a search came then
RECORDING_OPENED = 'a recording was opened'  # why a replay search came at once, not on its timer
QUANTIZED_ZERO, QUANTIZED_SCALE = 1 << 20, 1024  # TS.QuantizedVehicleState positions
# And TS.QuantizedDynamicObjectState's, the ball's (measured on 2026-12-23): its height has a zero of its own, its velocity too.
QUANTIZED_LEVEL = 1 << 18
QUANTIZED_STILL, QUANTIZED_SPEED = 1 << 17, 512
MESH_MOST = 60_000  # a level mesh with more corners is not read
RECORDER_STALE = 10_000  # race clock (1 s) without a new recorder tick: it does not run
VEHICLE_BODIES = 18  # TS.VehicleModelType's values: the car bodies TSU has (turbohud.tsu.gamecars.BODIES)
PIT_STOPPED_SPEED = 0.5  # game units a second: slower than this in the pits, the car stands
PIT_STOP_LEAST = 0.25  # seconds standing before the bracket shows: less is a passing hold-up
# Seconds standing still anywhere in the pit area, box or not: longer, the driver is taken as away
# (AFK) or out of the race, and that visit shows plain PIT without timers (asked for by the user on
# 2026-11-13; 45 s of stop time before).
PIT_IDLE_AFTER = 60.0
PIT_TIME_SHOWN = 6  # seconds the times stay next to PIT once the car has left the pits
STRING_LENGTH, STRING_CHARS = 0x10, 0x14  # System.String: length, then UTF-16 text
MAX_NAME = 64


@dataclass(frozen=True)
class PlayerState:
    """One player in the race, for the player list."""

    name: str
    flag: int  # TS.Flag value (turbohud.core.flags), 0 for none
    laps_completed: int
    checkpoints: tuple  # per started lap, when each checkpoint was passed, 0.1 ms
    finished: bool = False
    in_pit: bool = False
    local: bool = False
    position: tuple | None = None  # the car's (x, z) on the ground plane, for the radar
    velocity: tuple | None = None  # its (x, z) velocity, game units a second
    forward: tuple | None = None  # the (x, z) way its nose points
    estimated: bool = False  # the position is worked out (DeadReckoning), not read
    draft_drag: float | None = None  # its air resistance multiplier: under 1 while it drafts
    pit_seconds: float | None = None  # seconds from pit entry to pit exit, while that is shown
    pit_stopped: float = 0.0  # of those, seconds standing still (refuelling, tires, repairs)
    forward_speed: float | None = None  # game units a second along the car; below 0 backwards
    wheel_grips: tuple | None = None  # the grip of the surface under each of its four wheels (0: in the air)
    # Those surfaces' Unity layers (trackmap.OFF_TRACK_LAYERS); None: not known.
    wheel_layers: tuple | None = None
    spawns: int | None = None  # how often it was put back on the track (a respawn)
    shortcut: bool = False  # TSU slows it now for a shortcut (its updater's speed cap is set)
    jump_start: bool = False  # TSU's false-start penalty is on for it (VehicleState.startPenaltyOn)
    wrecked: bool = False  # it has lost all its hit points (only where damage is on)
    tag: str = ''  # the clan tag (TS.PlayerProfile.teamTag: 'FTR' for [FTR]); it may name a class
    car: str = ''  # the car's name (TS.VehicleProperties.name): the class of a driver without a tag
    # Its team in a team event (TS.EventPlayerInfo.m_team, 1 to 10, in TSU's colour: class_registry.TEAMS); 0
    # outside one. The teams are the race's classes then (car_classes).
    team: int = 0
    # In a team battle (capture the flag): whether it carries a flag (TS.BattleRankingEntry.m_carryingFlag), and the
    # flags it has brought home (m_multiRoundCapturesOrInfiltrations); None outside one.
    carrying_flag: bool = False
    captures: int | None = None
    battle_points: int | None = None  # and its points there (m_points), for the Standings' Points column
    # Its place in an arena event by TSU's own ranking and what the event gives it (_event_scores); None on a track.
    event_score: 'EventScore | None' = None
    compound: int | None = None  # its tire compound's index (tireCompoundAndChangeTicks); None: not read
    # How much of its tires it has left, 0 to 1 (VehicleState.tireWear against its compound's limit, read once
    # a second); None without tire wear in the event or not read (asked for by a player on 2026-12-06).
    tires_left: float | None = None
    # How much fuel it has left, 0 to 1 (VehicleState.fuelConsumption against the event's tank, read once a second, as
    # TSU shows other cars' fuel over them); None without fuel in the event or not read (asked for by the user on
    # 2026-12-08: the Standings' Fuel column).
    fuel_left: float | None = None
    # On a pit box, where TSU repairs, refuels and changes tires (CarStateUpdater.inPit; in_pit is the whole
    # pit area). Seen in a replay on the user's PC (2026-11-13): on while the car stood in its box being
    # serviced, off as it left, and off for a car stopped in the pit lane outside a box. None: not read.
    in_box: bool | None = None
    # TSU's TS.DisabledFlags for the car (VehicleState.disabled): Retired after /retire, Disqualified ...
    # (race.Retirements tells DNF and DSQ by them). None: not read.
    disabled: int | None = None
    # Its TS.PlayerProfile's address: the same object as its row in the session's standings (core.session); 0: not read.
    profile: int = 0

    @functools.cached_property
    def passed(self):
        """Every checkpoint time of the race in one row (laps one after another). Worked
        out once per read and kept: it grows by a lap's checkpoints every lap, and the
        order, gaps and blue flag ask for it many times a frame (rebuilt each time, it
        took 7 ms a frame after an hour's race)."""
        return tuple(itertools.chain.from_iterable(self.checkpoints))

    @property
    def finish_time(self):
        """When the last lap ended (the next lap's start), for a finished player."""
        if not self.finished or len(self.checkpoints) <= self.laps_completed:
            return None
        return self.checkpoints[self.laps_completed][0]


LABEL_REFRESH = 5.0  # seconds a clan tag or car name is kept before it is read again


class LapReader:
    """Reads the race. What does not change during a race (field positions, the local
    player, finished laps, the track's checkpoint lines) is kept between reads, so a read
    asks the game only for what moves: about twenty small reads."""

    # Whether the engine sound's gear and revs are read (the app sets it: off with its option or with
    # the Gear section hidden, asked for by the user on 2026-11-13, so they cost no reads then).
    read_gear = True
    # Whether the car's steering is read (the app sets it: on only with its option, off by default).
    read_steering = False
    # Whether the session's points standings are read (the app sets it: only while Session points is shown).
    read_session = False

    def __init__(
        self,
        il2cpp,
        clock=time.monotonic,
        event_running=None,
        recording_opened=None,
        level_loaded=None,
        replay_waits=(CLIENT_SEARCH_EVERY, REPLAY_SEARCH_MOST),
    ):
        """`event_running`: a callable saying whether TSU has an event running (True,
        False, or None for not known), so the game's memory is only searched for an
        online race while there is one (turbohud.tsu.gamelog). `recording_opened`: a
        callable saying whether TSU opened one of its recordings since it was last asked
        (gamelog.RecordingWatch), so a replay is looked for at once. `level_loaded`: the same of a
        level TSU loaded (gamelog.LevelWatch). `replay_waits`: (first,
        most) seconds of the timed replay searches (see _replay_may_play): longer in CrossOver."""
        self.il = il2cpp
        self._replay_first, self._replay_most = replay_waits
        self._event_running = event_running
        self._recording_opened = recording_opened
        self._level_loaded = level_loaded
        self._replay_wait = self._replay_first  # see _replay_may_play
        self._next_replay_search = None  # when to look for a replay while the log says no event runs
        self._replay_reason = ''  # why the coming search looks for a replay, for the log
        self._log_said = 'unasked'  # what TSU's log said last, logged when it changes
        self.services_class = il2cpp.find_class('TS', 'Services')
        self._clock = clock
        self._reckoning = DeadReckoning()  # positions where the game keeps none (online client)
        self._fuel_rates = FuelRates()  # every car's fuel use per lap (FuelRates)
        self._listener = None  # the race controller (TS.EventController) of the event state
        self._draft = None  # the event's drafting settings, once read (False: none)
        self._ghosted = None  # whether the event's cars are ghosts to each other, once read
        self.event_type = None  # the event's (mode, level type), once read
        self._battle_mode_due = False  # a battle's mode could not be read yet (_arena_kind)
        self.arena_kind = ''  # and its arena mode (_arena_kind: 'ctf', 'sumo' ...); '' on a track
        self._draft_time = {}  # lap index -> race time spent in a slipstream (0.1 ms)
        self._draft_clock = None  # race clock at the read before, for that time
        self._player_indices = []
        self._position_spots, self._players_found = [], 0  # see _positions_together
        self._recorder_tick, self._recorder_moved = None, 0
        self._client_class = None  # TS.ClientEventController, once looked up
        self._host_class = None  # TS.HostEventController, once looked up (False: not in the game)
        self._replay_class = None  # TS.EventRecordingPlayer, once looked up (False: not in the game)
        self._replay = None  # the replay playing (a TS.EventRecordingPlayer), once found
        self._followed = None  # the TS.EventPlayer its camera follows: the HUD's "you"
        # Spectating live: the TS.EventPlayer the spectator camera follows, read as the HUD's "you" as in a
        # replay (asked for by the user on 2026-12-06: a spectator sees what a driver sees); None else.
        self._watched = None
        self._replay_clock, self._replay_moved = None, 0.0  # its race clock, and when it last moved
        self._let_go = None  # (replay player, its clock) of a replay taken as closed: not taken again so
        self._last_replay = None  # (replay player, when it was lost): looked at again (_replay_back)
        self._planned = None  # whether the coming read is a full one (plan_read)
        self._own_updater = None  # the player's own car's, at the last read (own_wheels)
        self._last_full = None  # when the last full read was planned
        self._full = True  # whether this read reads every car's slow state (FULL_READ_EVERY)
        self._kept_slow = {}  # a player (TS.EventPlayer) -> its slow state from the last full read
        self._session = None  # the session's standings from the last full read (_session_standings)
        self._session_base = (
            None  # its events scored when this event was first read: more means it is counted
        )
        self._controller = None  # the online race's event controller, once found
        self._spectated = None  # a controller whose race the player only watches
        self._found_at = None  # where the last race read or watched was: the next search begins there
        self._watched_clock, self._watched_at = None, 0.0  # its race clock, and since when
        self._watched_moved = False  # whether that clock has run since the race was picked
        self._searched_past = False  # a search past a picked race that never ran, done once
        self._next_search = 0.0  # when to look for it again
        self._next_quick_look = 0.0  # when to look again where the last race was
        self._search_wait = CLIENT_SEARCH_EVERY  # how long after a search that found nothing
        self._empty_since = None  # when the searches began to find nothing, while they do
        self._state = None  # the TS.EventState the caches below belong to
        self._offsets = {}  # (role, field) -> offset
        self._player = None
        self._laps = {}  # finished lap object -> its checkpoint times
        self._tags = {}  # profile object -> (its clan tag, when read): see _kept_text
        self._shortcut_for, self._shortcut_length = None, 0.0  # see _shortcut_seconds
        self._compounds_for, self._compounds = None, None  # see _read_compounds
        self._teams_for, self._teams, self._teams_read = None, 0, False  # see _read_teams
        self._tire_limits = tire_limits((None,) * MAX_COMPOUNDS)  # see _read_compounds
        self._compound_names = ('',) * MAX_COMPOUNDS  # see _read_compounds
        self._change_ticks = TIRE_CHANGE_END  # the event's tire change length in ticks: see _read_compounds
        self._steering_lock_for, self._steering_lock = None, 1.0  # see _full_lock
        self._steering_from = None  # where the steering was last read from, for the log
        self._track_for, self._track = None, ''  # see _track_name
        self._sun = None  # the track's sunDirection (_read_sun), read with its name
        self._hotlapping_for, self._hotlapping = None, False  # see _hotlapping_event
        self._battle_for, self._battle = None, 0  # see _battle_ranking
        self._battle_said = None  # the flags and captures last logged (_with_battle)
        self._score_said = None  # and the team score (_team_score)
        self._battle_clock_said = None  # and its times (_battle_clock)
        self._hill_said = None  # who is on the hill, last logged (_hill_view)
        self._sumo_for, self._pushed_out, self._sumo_said = None, PushedOut(), None  # see _sumo_view
        self._deathmatch_for, self._deathmatch_said = None, None  # see _deathmatch_view
        self._tag_for, self._tag_watch, self._tag_said = None, TagWatch(), None  # see _tag_view
        self._wrecked_by, self._last_wreck = PushedOut(), LastWreck()
        self._vehicle_spots = {}  # place in the players read -> their car (_player_state)
        self._ball_speeds = BallSpeeds()
        self._extra_time = ExtraTime()
        self._plays, self._play_said = Plays(), None  # see _soccer_play
        self._goal_list, self._soccer_said = (
            GoalList(),
            None,
        )  # the match's goals, and what was last logged (_soccer_view)
        self._rockets_said = None  # what was last logged of the boosters (_rockets)
        self._rocket_facts = (None, None)  # (the event and car they are of, the Facts)
        self._rocket_error = ''  # why they were last not read
        self._pitch_for, self._pitch, self._pitch_said = None, None, None  # see _soccer_pitch
        self._goal_numbers, self._goals_said = (
            (),
            None,
        )  # its goal list's, and whose goals were last logged (_with_teams)
        self._scores_for, self._scores = None, {}  # an arena event's ranking (_event_scores)
        self._counts_said = None  # which of its event columns are read, last logged (_event_counts)
        self._scores_said = None  # its rules, last logged
        self._expected = None  # what the event running should give, for _check_points
        self._camera_logged = 'unread'  # the camera view last logged (cockpit_camera)
        self.wants_names = False  # the names above the cars are on (car_names)
        self._name_spots = (
            None  # (the native camera, [(name, own, the car's native transform, m_statsNewPosition)])
        )
        self._names_logged = 'unread'  # how the names' read went, last logged
        self._names_kept, self._names_missed = (
            None,
            0,
        )  # the last good read, and the reads without a camera since
        self._controls_logged = (
            'unread'  # TSU's replay controls shown or hidden, last logged (replay_controls)
        )
        self._native_logged = 'unread'  # TSU's own HUD shown or hidden, last logged (native_hud)
        self._spectated_logged = 'unread'  # the spectator camera's driver last logged (spectated_driver)
        self._cars = {}  # vehicle object -> (its car's name, when read)
        self._gates = None  # checkpoint lines, ((x1, z1), (x2, z2)) each
        self._sector_lines = ()  # the checkpoints of type Sector (TS.CheckpointType), read with the lines
        self._fuel_history = {}  # lap index -> fuel used when it started
        self._wear_history = {}  # lap index -> tire wear when it started
        self._fuel_marks = {}  # lap index -> {checkpoint: fuel used when passed}
        self._pit_laps = set()  # lap indexes with the car seen in the pit area
        self._fuel_laps = []  # the laps its fuel use per lap goes by (usual_laps)
        self._types = {}  # (role, field) -> (offset, type code)
        self._grips = {}  # a surface (TS.TSMaterialProperties) -> (its grip, its layer), read once an event

    def event_state(self):
        """The race's TS.EventState. A race the game runs itself (offline, hotlap) is
        under TS.Services.m_activeServer. In an online race, also one the player hosts,
        the game is a client: the race is then in a TS.ClientEventController that no
        static field leads to, so it is found by its class (see _online_event_state). A
        Custom race or a Single Player event has no active server either: the game runs it
        in a TS.HostEventController without a server (seen 2026-11-13), found the same way."""
        services = self.il.static_ref(self.services_class, 'sm_instance')
        try:
            self._listener = self.il.ref(services, 'm_activeServer', 'm_eventListener')
            return self.il.ref(self._listener, 'm_eventState')
        except NotFound as error:
            if 'm_activeServer is null' not in str(error):
                raise
            state = self._replay_event_state() or self._replay_back() or self._online_event_state(error)
            if self._replay is None:
                self._listener = self._online_controller
            return state

    def _replay_class_found(self):
        """TS.EventRecordingPlayer, the game's replay player, or None where the game has none."""
        if self._replay_class is None:
            try:
                self._replay_class = self.il.find_class('TS', 'EventRecordingPlayer') or False
            except NotFound:
                self._replay_class = False
        return self._replay_class or None

    def _replay_race(self, player):
        """(event state, controller) of a replay player (asked for by the user on 2026-11-12):
        TS.EventRecordingPlayer.m_eventRunner (TS.EventRunner) .m_state and .m_eventController
        (a TS.EventRecordingController), found in a replay on the user's PC. Raises NotFound or
        OSError where it plays no race (a replay player of an earlier replay, or one closing)."""
        il, memory = self.il, self.il.memory
        if memory.u64(player) != self._replay_class:
            raise NotFound('no replay player there')
        if memory.u8(player + self._offset('replay', player, 'm_exiting')):
            raise NotFound('the replay is closing')
        runner = self._ref('replay', player, 'm_eventRunner')
        state = self._ref('runner', runner, 'm_state')
        controller = self._ref('runner', runner, 'm_eventController')
        if not il.list_items(self._ref('state', state, 'players')):
            raise NotFound('no players')
        return state, controller

    def _replay_event_state(self):
        """The replay's event state, while the replay found plays (or stands paused); None
        without one. Its camera's driver becomes the HUD's "you" (_followed). A replay whose
        clock stands for REPLAY_STILL without a pause counts as closed: the reader looks for
        races again."""
        if self._replay is None:
            return None
        memory = self.il.memory
        try:
            state, controller = self._replay_race(self._replay)
            times = state + self._offset('state', state, 'times')
            clock = memory.i32(times + TIMES_NOW)
        except (NotFound, OSError) as gone:
            log.info('the replay is gone (%s)', gone)
            self._last_replay = (self._replay, self._clock())
            self._replay = self._followed = None
            self._next_search = self._clock() + REPLAY_LOADS
            return None
        now = self._clock()
        if clock != self._replay_clock or self.replay_paused():
            self._replay_clock, self._replay_moved = clock, now
        elif now - self._replay_moved > REPLAY_STILL:
            log.info('the replay stands: taken as closed')
            self._let_go = (self._replay, clock)
            self._last_replay = (self._replay, now)
            self._replay = self._followed = None
            self._next_search = now + REPLAY_LOADS
            return None
        self._listener = controller
        followed = self._followed_driver()
        if followed != self._followed:
            log.info(
                'replay: the camera follows player %s',
                'none' if followed is None else self._index_of(state, followed),
            )
            self._followed = followed
        return state

    def _replay_back(self):
        """The event state of the replay last lost, where it plays again: rewound (its race
        rebuilt), or going on after standing. Looked at for REPLAY_BACK_FOR after it was lost,
        at the cost of a few small reads, so it shows again within a read, not after searches.
        None while it does not play (closing, being rebuilt, still standing where it stood)."""
        if self._last_replay is None or self._replay is not None:
            return None
        player, lost = self._last_replay
        if self._clock() - lost > REPLAY_BACK_FOR:
            self._last_replay = None
            return None
        try:
            if self.il.memory.u64(player) != self._replay_class:
                self._last_replay = None  # freed: another object there now
                return None
            state = self._replay_race(player)[0]
            if self._let_go == (player, self._clock_of(state)):
                return None  # still standing where it was taken as closed
        except (NotFound, OSError):
            return None  # closing, or its race not rebuilt yet
        log.info('the replay plays again')
        self._replay, self._replay_clock, self._replay_moved = player, None, self._clock()
        self._last_replay = self._let_go = None
        return self._replay_event_state()

    def _clock_of(self, state):
        """An event state's race clock."""
        return self.il.memory.i32(state + self._offset('state', state, 'times') + TIMES_NOW)

    def _index_of(self, state, player):
        """`player`'s place in the event state's list, for the log."""
        try:
            return self.il.list_items(self._ref('state', state, 'players')).index(player)
        except (ValueError, NotFound, OSError):
            return '?'

    def _followed_driver(self):
        """The TS.EventPlayer the replay's main camera follows: m_eventRunner.m_raceCameras
        .m_cameras[0] (TS.RaceCamera) .m_targetChooser.m_target, seen to change as the user
        switched drivers in a replay (2026-11-12); None where it cannot be read."""
        il = self.il
        try:
            runner = self._ref('replay', self._replay, 'm_eventRunner')
            cameras = self._ref('runner', runner, 'm_raceCameras')
            camera = next(c for c in il.list_items(self._ref('cameras', cameras, 'm_cameras')) if c)
            chooser = self._ref('camera', camera, 'm_targetChooser')
            return self._ref('chooser', chooser, 'm_target')
        except (NotFound, OSError, StopIteration):
            return None

    def replay_paused(self):
        """Whether a replay plays and stands paused (TS.EventRecordingPlayer.m_paused): the
        HUD then stays, where a standing clock otherwise hides it (menus, lobbies)."""
        if self._replay is None:
            return False
        try:
            return bool(self.il.memory.u8(self._replay + self._offset('replay', self._replay, 'm_paused')))
        except (NotFound, OSError):
            return False

    def replay_controls(self):
        """Whether TSU's replay control bar (pause, play, fast forward) shows: while it does it takes the keys (the
        auto director's, Space) and a left click anywhere closes it (the user, 2026-12-07). Its Unity game object's
        active flag: the replay controller's m_gameGUI (TS.RecordingPlayerGUI) .m_playbackControlsGUI
        (TS.PlaybackControlsGUI) .m_gameObject, whose native object (m_CachedPtr) holds activeSelf at
        GAME_OBJECT_ACTIVE (found on 2026-12-07: 1 while the bar showed, 0 once clicked away, four times over). None
        where it cannot be read."""
        listener = self._listener
        if self._replay is None or not listener:
            return None
        try:
            gui = self._ref('recording controller', listener, 'm_gameGUI')
            controls = self._ref('recording gui', gui, 'm_playbackControlsGUI')
            game_object = self._ref('playback controls', controls, 'm_gameObject')
            native = self.il.memory.u64(game_object + UNITY_CACHED_PTR)
            if not native:
                return None
            shown = bool(self.il.memory.u8(native + GAME_OBJECT_ACTIVE))
        except (NotFound, OSError, TypeError):
            shown = None
        if shown != self._controls_logged:
            self._controls_logged = shown
            log.info("TSU's replay controls: %s", {True: 'shown', False: 'hidden'}.get(shown, 'not read'))
        return shown

    @property
    def _online_controller(self):
        return self._controller or self._spectated

    def _event_type(self):
        """The event's type, logged once per event: (mode, level type), or None. TSU keeps the
        mode in TS.EventSettings.m_eventMode, an object (seen 2026-11-08) whose class names
        it, and the level type (track, arena ...) as a number next to it. Which is which mode
        is not known yet: the log is to tell, before the track map is kept to races. Where
        the field is not found, the log lists the fields there are, to look for it."""
        il = self.il
        try:
            logic = il.ref(self._listener, 'm_eventLogic')
            logic_class = il.class_name(logic)
        except (NotFound, OSError) as error:
            log.info('event type: no event settings (%s)', error)
            return None
        try:
            objects = [('settings', il.ref(logic, 'm_eventSettings')), ('logic', logic)]
        except (NotFound, OSError) as error:
            # A Soccer event's TS.SoccerLogic has no m_eventSettings (seen 2026-12-11, online; its map was drawn):
            # its class names the mode instead.
            mode = logic_mode(logic_class)
            log.info('event type: no event settings (%s); %s from its logic %s', error, mode, logic_class)
            return (mode, None) if mode else None
        listed = []
        for role, obj in objects:
            try:
                fields = {
                    n: (offset, code)
                    for n, offset, static, code in il.field_list(il.memory.u64(obj))
                    if not static
                }
            except (NotFound, OSError):
                fields = {}
            listed.append((role, fields))
            for name in EVENT_TYPE_FIELDS:
                if name not in fields:
                    continue
                offset, code = fields[name]
                detail = ''
                try:
                    if code in REFERENCE_TYPES:  # an object: its class says the mode
                        mode = il.memory.u64(obj + offset)
                        if not mode:
                            continue
                        value = il.class_name(mode)
                        names = [n for n, _o, static, _c in il.field_list(il.memory.u64(mode)) if not static]
                        detail = f' (fields: {", ".join(names[:40]) or "none"})'
                    else:  # an enum is a value type (0x11) holding an int; a plain int too
                        value = il.memory.i32(obj + offset)
                except (NotFound, OSError):
                    continue
                level = None
                if LEVEL_TYPE_FIELD in fields:
                    try:
                        level = il.memory.i32(obj + fields[LEVEL_TYPE_FIELD][0])
                    except OSError:
                        pass
                log.info(
                    'event type: %s.%s = %s%s, %s = %s, logic %s',
                    role,
                    name,
                    value,
                    detail,
                    LEVEL_TYPE_FIELD,
                    level,
                    logic_class,
                )
                return value, level
        for role, fields in listed:
            log.info('event type: not found; %s fields: %s', role, ', '.join(list(fields)[:80]) or 'none')
        return None

    def _arena_kind(self):
        """The event's arena mode as settings.ARENA_MODES names it, '' on a track (TRACK_MODES) or where the mode is not
        read: by the class of TSU's event mode (TS.SumoEventMode ...), and for a battle by TS.BattleSettings.m_battleMode
        (TS.BattleMode: Capture, Infiltration, Deathmatch, TeamDeathmatch, 0 to 3 in the game's metadata; 0 and 2
        seen in TSU's demo recordings on 2026-12-23); 'arena' for one not told apart. Logged."""
        if self.event_type is None or self.event_type[0] in TRACK_MODES:
            return ''
        mode = str(self.event_type[0])
        kind = ARENA_KINDS.get(mode, 'arena')
        detail, again, self._battle_mode_due = '', self._battle_mode_due, False
        if mode == BATTLE_MODE:
            try:
                battle = self.il.ref(self._listener, 'm_eventLogic', 'm_eventSettings', 'battle')
                value = self.il.memory.i32(battle + self._offset('battle settings', battle, 'm_battleMode'))
                kind = BATTLE_KINDS.get(value, 'arena')
                detail = f' (m_battleMode {value})'
            except (NotFound, OSError) as error:
                # TSU may set the class up only as the battle starts (the user's Deathmatch replay, 2026-12-23): asked
                # again at each full read.
                self._battle_mode_due = True
                if again:
                    return 'arena'  # logged once
                kind, detail = 'arena', f' (battle mode not read: {error})'
        log.info('event kind: %s from %s%s', kind, mode, detail)
        return kind

    def _on_a_special_stage(self):
        """Whether the event's track runs from A to B (SPECIAL_STAGE)."""
        return (
            self.event_type is not None
            and self.event_type[0] in TRACK_MODES
            and self.event_type[1] == SPECIAL_STAGE
        )

    def _on_a_track(self):
        """Whether the event is driven on a track: a race (laps of a circuit) or a special
        event (from A to B), both TS.RaceEventMode. Battle, capture the flag, King of the
        Hill, Sumo, Soccer and Tag are played in arenas, where a track map would show a
        scribble of where the cars went. True when the mode is not known, as before."""
        return self.event_type is None or self.event_type[0] in TRACK_MODES

    def _draft_settings(self):
        """The event's DraftSettings (TS.EventSettings.drafting, through the race
        controller's event logic), or None where drafting is off or not found. Read once
        per event."""
        if self._draft is None:
            self._draft = False
            try:
                settings = self.il.ref(self._listener, 'm_eventLogic', 'm_eventSettings', 'drafting')
                if self._number('draft', settings, 'draftingOn'):
                    speed = self._number('draft', settings, 'draftingSpeedEffect')
                    downforce = self._number('draft', settings, 'draftingDownforceReduction')
                    try:
                        reach = self._number('draft', settings, 'maxDraftingDistance')
                        angle = self._number('draft', settings, 'maxDraftingAngle')
                    except (NotFound, OSError):
                        reach = angle = None
                    if speed > 0:
                        self._draft = DraftSettings(speed / 100, downforce / 100, reach, angle)
            except (NotFound, OSError):
                pass
        return self._draft or None

    def _is_ghosted(self):
        """Whether the event's cars cannot collide (TS.EventSettings.race.contactRules, GHOST_RULES); False where it
        is not read. Read once per event."""
        if self._ghosted is None:
            self._ghosted = False
            try:
                settings = self.il.ref(self._listener, 'm_eventLogic', 'm_eventSettings', 'race')
                # An enum, whatever its size: its lowest byte.
                rules = self.il.memory.u8(settings + self._offset('race settings', settings, 'contactRules'))
            except (NotFound, OSError) as error:
                log.info('contact rules: not read (%s)', error)
            else:
                self._ghosted = rules in GHOST_RULES
                log.info('contact rules: %s%s', rules, ' (ghosts: no blue flag)' if self._ghosted else '')
        return self._ghosted

    def _online_event_state(self, error):
        """The online race's event state, from the controller found before while it is
        still that controller; else, at most every CLIENT_SEARCH_EVERY seconds, from a
        search of the game's data for objects of class TS.ClientEventController (one
        request the probe answers in about 1.5 s). Raises `error` when there is none."""
        il, memory = self.il, self.il.memory
        if self._controller is not None:
            try:
                if memory.u64(self._controller) in self._race_classes():
                    state = il.ref(self._controller, 'm_eventState')
                    if il.list_items(il.ref(state, 'players')):
                        return state
            except (NotFound, OSError):
                pass
            self._controller = None
            self._next_search = 0.0  # gone (race over): look again at once
            self._empty_since = None
            self._state = None  # and nothing kept from it counts for the next race
        if self._spectated is not None:
            # The race the player watches, while its clock runs: no search is needed, and
            # one would hold the reads up for as long as it takes. A look at it each read
            # is cheap, and sees the player join.
            try:
                if memory.u64(self._spectated) not in self._race_classes():
                    raise NotFound('that race is gone')
                state, driving = self._race_of(self._spectated)
                if driving:
                    self._controller, self._spectated = self._spectated, None
                    return state
                if self._watched_clock_runs(state):
                    return state
                if not self._watched_moved and not self._searched_past:
                    # Its clock never ran: likely an old race the search stopped at, with the
                    # race to read (maybe one the player drives) further on. Search past it at
                    # once, not after CLIENT_SPECTATE_EVERY; only once, as a race still on its
                    # grid looks the same.
                    log.info('the watched race has not run: searching past it')
                    self._searched_past = True
                    self._next_search = 0.0
            except (NotFound, OSError) as gone:
                log.info('the watched race is gone (%s)', gone)
                self._spectated = None
                self._next_search, self._empty_since = 0.0, None
        find = memory.find_pointers
        if find is None:
            raise error
        if self._clock() < self._next_search:
            # A long wait ends with the event, so that the next race is found soon; and when the
            # log newly says an event runs, the race may be on: a search now, not at the end of a
            # wait of up to a minute (2026-11-14: the race found 61 s after the log said so).
            long_wait = self._search_wait > CLIENT_SEARCH_EVERY and self._event_running is not None
            said_before = self._log_said
            said = self._log_says() if long_wait else None
            if said is False:
                self._search_wait, self._empty_since = CLIENT_SEARCH_EVERY, None
                self._next_search = self._clock() + CLIENT_LOG_EVERY
            elif said is True and said_before is not True:
                self._search_wait, self._empty_since = CLIENT_SEARCH_EVERY, None
                self._next_search = self._clock()
            # A TSU just started has written of no event at all, a recording opened in it neither: the search came up to
            # a minute into it (reported by the user on 2026-12-24).
            hint = self._opened_or_loaded() if self._log_said is not False else None
            if hint is not None:
                log.info('%s: searching soon', hint)
                self._search_wait, self._empty_since = CLIENT_SEARCH_EVERY, None
                self._next_search = min(self._next_search, self._clock() + LEVEL_SETTLES)
            state = self._quick_look()
            if state is None:
                raise error
            return state
        replays_only = False
        if self._event_running is not None and self._log_says() is False:
            # Menus and lobbies: no event, nothing to search for (a search reads all
            # of the game's data and keeps a CPU core busy for over a second). Only a
            # replay may play, which the log says nothing of.
            self._search_wait, self._empty_since = CLIENT_SEARCH_EVERY, None
            self._next_search = self._clock() + CLIENT_LOG_EVERY
            if not self._replay_may_play():
                if self._next_replay_search is not None:  # not held past it by the log's looks
                    self._next_search = min(self._next_search, self._next_replay_search)
                raise error
            replays_only = True
        else:
            self._replay_wait, self._next_replay_search = self._replay_first, None
        classes = self._race_classes()
        watchable = []  # (controller, event state, hit) of races without the player
        started, hits, result = self._clock(), 0, 'stopped by an error'
        gave_way = []  # set once a timed replay search gave way to an event beginning
        if replays_only:
            timed = self._replay_reason != RECORDING_OPENED
            if timed and memory.find_pointers_idle is not None:
                # Nobody waits for it (CrossOver): gentler, and it stops as an event begins,
                # so the race is searched for at once, not after the whole replay search.
                def stop():
                    if self._log_says() is True:
                        gave_way.append(True)
                    return bool(gave_way)

                found = memory.find_pointers_idle(self._replay_class, stop)
            else:
                found = find(self._replay_class)
            hits_found = ((hit, self._replay_class) for hit in found)
            log.info('searching for a replay (%s)', self._replay_reason)
            self._replay_reason = ''
        else:
            # The game tends to put a new race's objects where the last one's were, so the
            # search begins there, where the reader can (a search from the lowest address had
            # the race at 18% of the data, 6 s in).
            last = self._found_at if memory.find_pointers_from is not None else None
            hits_found = self._search_hits(find, last)
            log.info(
                'searching for the online race%s', '' if last is None else ', from where the last one was'
            )
        next_look = started + REPLAY_LOOK_EVERY
        try:
            for candidate, kind in hits_found:
                hits += 1
                if self._last_replay is not None and self._clock() >= next_look:
                    memory.forget()
                    state = self._replay_back()
                    if state is not None:
                        self._spectated = None
                        result = 'replay found where it was'
                        return state
                    next_look = self._clock() + REPLAY_LOOK_EVERY
                if kind not in classes:
                    try:
                        replay_state = self._replay_race(candidate)[0]
                        if self._let_go == (candidate, self._clock_of(replay_state)):
                            continue  # the replay taken as closed, still standing where it was
                    except (NotFound, OSError):
                        continue  # the replay player of an earlier replay
                    self._replay, self._replay_clock, self._replay_moved = candidate, None, self._clock()
                    self._last_replay = None
                    self._spectated = None
                    self._replay_wait, self._next_replay_search = self._replay_first, None
                    result = 'replay found'
                    state = self._replay_event_state()
                    if state is None:
                        raise error
                    return state
                try:
                    state, driving = self._race_of(candidate)
                except (NotFound, OSError):
                    continue  # a freed controller of an earlier race
                if driving:
                    self._controller, self._spectated = candidate, None
                    self._searched_past = False
                    # A new race, even where the last one was: TSU may put its event state at
                    # the very address of the last one (seen 2026-11-11, a tester's third event
                    # of a session), and the kept player and laps of that race made every read
                    # fail until the event was restarted.
                    self._state = None
                    result = 'race found' + self._from_the_last(candidate)
                    self._found_at = candidate
                    return state
                watchable.append((candidate, state, hits))
                if candidate != self._spectated:
                    # The first race to watch: the rest of the game's data stays unread (the
                    # race was at 18% of it in one search, which takes about 20 s in all).
                    break
            result = (
                'a race to watch, no local player'
                if watchable
                else "stopped: TSU's log says an event runs"
                if gave_way
                else 'no replay'
                if replays_only
                else 'no race'
            )
        finally:
            # Counted from the search's end: in a CrossOver bottle a search of all the
            # data takes longer than the wait, and would start again at once.
            wait = CLIENT_SPECTATE_EVERY if watchable else self._search_wait
            ended = self._clock()
            self._next_search = ended if gave_way else ended + wait  # the race at once
            if replays_only and self._replay is None:
                self._next_replay_search = ended + self._replay_wait
                self._replay_wait = min(self._replay_wait * 2, self._replay_most)
            # An event may hold no race to read at all (a custom session), and in a bottle
            # a search takes over 20 s: over and over, it would never leave the game alone.
            # Not at first, though: a race joined in progress is set up a little later.
            if result == 'no race':
                if self._empty_since is None:
                    self._empty_since = started
                quick = ended - self._empty_since < CLIENT_SEARCH_QUICK_FOR
                self._search_wait = CLIENT_SEARCH_EVERY if quick else min(wait * 2, CLIENT_SEARCH_MOST)
            else:
                self._empty_since = None
                if result.startswith(('race found', 'replay found')):
                    self._search_wait = CLIENT_SEARCH_EVERY
            log.info('search: %s, after %.1f s and %d hits', result, ended - started, hits)
        if not watchable:
            self._spectated = None
            raise error
        # Not the one whose clock stood still, if there is another: an old race can linger.
        self._spectated, state, hit = next((w for w in watchable if w[0] != self._spectated), watchable[0])
        self._watched_clock, self._watched_moved = None, False
        self._state = None  # read afresh, as a race found to drive in
        # Where it was among the hits: a search stops at the first race to watch, past the one
        # whose clock stood or never ran.
        log.info(
            'search: watching the race at hit %d of %d, %d races to watch%s',
            hit,
            hits,
            len(watchable),
            self._from_the_last(self._spectated),
        )
        self._found_at = self._spectated
        return state

    def _race_classes(self):
        """The classes of the race controllers a search looks for: TS.ClientEventController
        (an online race) and, where the game has it, TS.HostEventController (a Custom race or
        a Single Player event, which the game runs itself without a server: asked for by the
        user and seen on their PC on 2026-11-13, with Services.m_activeServer null)."""
        if self._client_class is None:
            self._client_class = self.il.find_class('TS', 'ClientEventController')
        if self._host_class is None:
            try:
                self._host_class = self.il.find_class('TS', 'HostEventController') or False
            except NotFound:
                self._host_class = False
        return (self._client_class, self._host_class) if self._host_class else (self._client_class,)

    def _opened_or_loaded(self):
        """Why a race or replay may be there now: a recording opened or a level loaded since the last look; else None. Not
        right after a replay was lost: TSU is then loading, and is left alone (REPLAY_LOADS)."""
        opened = self._recording_opened is not None and self._recording_opened()
        loaded = self._level_loaded is not None and self._level_loaded()
        if self._last_replay is not None:
            return None
        return RECORDING_OPENED if opened else LEVEL_LOADED if loaded else None

    def _replay_may_play(self):
        """While TSU's log says no event runs: whether to search for a replay now. The log
        says nothing of replays: after a race it ends with "Event ended.", and a replay
        watched later was never looked for (seen 2026-11-13). So at once when a recording
        was just opened (`recording_opened`), a moment after a level was loaded (`level_loaded`), else CLIENT_SEARCH_EVERY after the log first
        says so, then at waits doubling up to REPLAY_SEARCH_MOST (from each search's end),
        as an opening does not always leave an access time."""
        if self._replay_class_found() is None:
            return False
        now = self._clock()
        if self._recording_opened is not None and self._recording_opened():
            self._replay_reason = RECORDING_OPENED
            self._replay_wait = self._replay_first
            return True
        if self._level_loaded is not None and self._level_loaded() and self._last_replay is None:
            # Maybe an online event's level: a timed search, so that it gives way as the event begins.
            self._replay_reason = LEVEL_LOADED
            self._replay_wait, self._next_replay_search = self._replay_first, now + LEVEL_SETTLES
            return False
        if self._next_replay_search is None:
            self._next_replay_search = now + self._replay_wait
            return False
        if now < self._next_replay_search:
            return False
        if self._replay_reason != LEVEL_LOADED:
            self._replay_reason = "TSU's log says no event runs, but a replay may play"
        return True

    def _search_hits(self, find, last):
        """(address, class) of the objects a search finds: online race controllers and, where
        the game has them, replay players (TS.EventRecordingPlayer). On Windows both in one
        pass through the game's memory; elsewhere the replay players in a second pass, only
        reached when the first gives no race. From about `last` on, where given."""
        memory = self.il.memory
        classes = self._race_classes()
        replay = self._replay_class_found()
        if memory.find_pointers_any is not None:
            yield from memory.find_pointers_any(classes + ((replay,) if replay is not None else ()), last)
            return
        # One pass per class: the online race's first, as before; a hosted one only after it.
        for klass in classes:
            for hit in find(klass) if last is None else memory.find_pointers_from(klass, last):
                yield hit, klass
        if replay is not None:
            for hit in find(replay):
                yield hit, replay

    def _quick_look(self):
        """Between searches: the event state of a race the player drives in, found near
        where the last race was (memory.find_pointers_near), or None. At most every
        QUICK_LOOK_EVERY seconds, only after a race was found, while no race is watched,
        and not while TSU's log says no event runs."""
        memory = self.il.memory
        if (
            memory.find_pointers_near is None
            or self._found_at is None
            or self._client_class is None
            or self._spectated is not None
            or self._clock() < self._next_quick_look
            or self._event_running is not None
            and self._log_says() is False
        ):
            return None
        started, found = self._clock(), None
        try:
            for klass in self._race_classes():
                for candidate in memory.find_pointers_near(klass, self._found_at):
                    try:
                        state, driving = self._race_of(candidate)
                    except (NotFound, OSError):
                        continue
                    if driving:
                        found = candidate, state
                        break
                if found is not None:
                    break
        except OSError:
            pass  # the reader could not look: the next search will
        finally:
            self._next_quick_look = self._clock() + QUICK_LOOK_EVERY
        if found is None:
            return None
        candidate, state = found
        log.info(
            'quick look: race found%s, after %.1f s', self._from_the_last(candidate), self._clock() - started
        )
        self._controller, self._spectated, self._searched_past = candidate, None, False
        self._state = None  # a new race: nothing kept from the last one counts
        self._search_wait, self._empty_since = CLIENT_SEARCH_EVERY, None
        self._found_at = candidate
        return state

    def _log_says(self):
        """Whether TSU's log says an event runs (True, False, None for not known), logged
        when that changes: a log that keeps saying no event stops every search."""
        said = self._event_running()
        if said != self._log_said:
            self._log_said = said
            text = {True: 'an event runs', False: 'no event runs'}.get(said, 'not known (searching anyway)')
            log.info("TSU's log: %s", text)
        return said

    def _from_the_last(self, controller):
        """For the log: how far a race found is from the last one, which tells whether
        beginning the search there helps."""
        if self._found_at is None:
            return ''
        return f' ({(controller - self._found_at) / (1 << 20):+.1f} MiB from the last one)'

    def _watched_clock_runs(self, state):
        """Whether the watched race's clock moved within SPECTATE_STILL."""
        times = state + self._offset('state', state, 'times')
        clock = self.il.memory.i32(times + TIMES_NOW)
        now = self._clock()
        if clock != self._watched_clock:
            if self._watched_clock is not None:
                self._watched_moved, self._searched_past = True, False
            self._watched_clock, self._watched_at = clock, now
        return now - self._watched_at < SPECTATE_STILL

    def _race_of(self, controller):
        """(a controller's event state, whether the player drives in it). Raises NotFound
        or OSError when it holds no race."""
        il, memory = self.il, self.il.memory
        if self._host_class and memory.u64(controller) == self._host_class:
            try:
                server = memory.u64(controller + il.offset(controller, 'm_server'))
            except NotFound:
                server = 0
            if server:
                # A race hosted for others (online): the game reads it through its
                # TS.ClientEventController, as before, so that one is the race to read.
                raise NotFound('a hosted controller with a server')
        state = il.ref(controller, 'm_eventState')
        players = [player for player in il.list_items(il.ref(state, 'players')) if player]
        if not players:
            raise NotFound('no players')
        driving = any(memory.i32(p + il.offset(p, 'm_localHumanIndex')) >= 0 for p in players)
        return state, driving

    def local_player(self):
        """(event state, local TS.EventPlayer); raises NotFound outside a race."""
        state = self.event_state()
        player = self._local_in(state)
        if player is None:
            raise NotFound('no local player')
        return state, player

    def _local_in(self, state):
        """The event state's local TS.EventPlayer, or None: the player only watches."""
        il, memory = self.il, self.il.memory
        for player in il.list_items(il.ref(state, 'players')):
            if player and memory.i32(player + il.offset(player, 'm_localHumanIndex')) >= 0:
                return player
        return None

    def _offset(self, role, obj, name):
        key = (role, name)
        if key not in self._offsets:
            self._offsets[key] = self.il.offset(obj, name)
        return self._offsets[key]

    def _ref(self, role, obj, name):
        value = self.il.memory.u64(obj + self._offset(role, obj, name))
        if not value:
            raise NotFound(f'{name} is null')
        return value

    def _u32_list(self, lst):
        header = self.il.memory.read(lst + LIST_ITEMS, 12)
        array, size = struct.unpack('<Qi', header)
        if not 0 <= size <= 4096:
            raise NotFound('implausible list size')
        if not size:
            return ()
        return struct.unpack(f'<{size}I', self.il.memory.read(array + ARRAY_DATA, 4 * size))

    def _checkpoint_times(self, stats, laps_completed):
        """A player's checkpoint times, lap by lap (PlayerState.checkpoints), as far as TSU
        has written them (written_times). A finished lap is read once and kept, unless it was
        read with a time not yet written."""
        checkpoints = []
        laps = self.il.list_items(self._ref('stats', stats, 'm_checkpointTimesForLaps'))
        for index, lap in enumerate(laps):
            if not lap:
                continue
            passed = self._laps.get(lap)
            cut = False
            if passed is None:
                read = self._u32_list(self._ref('lap', lap, 'm_times'))
                passed = written_times(read, checkpoints[-1][-1] if checkpoints else 0)
                cut = len(passed) < len(read)
                if index < laps_completed and not cut:
                    self._laps[lap] = passed  # a finished lap does not change any more
            if passed:
                checkpoints.append(passed)
            if cut:
                break  # the laps after it are not written either
        return checkpoints

    def plan_read(self):
        """'full' or 'quick': what the coming read reads, for the page cache to fetch the right
        pages (turbohud.tsu.winmemory.CachedReader). A full read about every FULL_READ_EVERY."""
        now = self._clock()
        full = self._last_full is None or now - self._last_full >= FULL_READ_EVERY
        if full:
            self._last_full = now
        self._planned = full
        return 'full' if full else 'quick'

    def read(self):
        self._full = True if self._planned is None else self._planned  # unplanned: a full read
        self._planned = None
        state = self._read_race()
        if not self.wants_names:
            self._name_spots = None
        elif self._full or self._name_spots is None:
            self._find_names()
        if self._replay is None:
            return state
        # The driver the replay camera follows (the local player), for the auto director as while spectating.
        followed = state.followed or next((p.name for p in state.players if p.local), None)
        return dataclasses.replace(
            state,
            replay=True,
            paused=self.replay_paused(),
            followed=followed,
            replay_controls=self.replay_controls(),
        )

    def own_wheels(self):
        """(speed along the car, the layers under its wheels) of the car the player drives, at the place the last
        read found it, for the controller's rumble (core.rumble); None without one: watching, or a replay."""
        updater = self._own_updater
        if updater is None:
            return None
        speed, _grips, layers = self._wheels(updater)
        return speed, layers

    def _read_race(self):
        memory = self.il.memory
        self._own_updater = None
        state = self.event_state()
        if state != self._state:
            # A new event (or the first read): start the caches afresh.
            self._state, self._offsets, self._laps, self._gates = state, {}, {}, None
            self._sector_lines = ()
            self._reckoning = DeadReckoning()
            self._pit_stops = PitStops()
            self._fuel_rates = FuelRates()
            self._recorder_tick, self._recorder_moved = None, 0
            self._draft, self._draft_time, self._draft_clock = None, {}, None
            self._ghosted = None
            self._grips = {}
            self._fuel_history, self._wear_history, self._fuel_marks, self._types = {}, {}, {}, {}
            self._pit_laps, self._fuel_laps = set(), []
            self._player = self._watched = None
            self._kept_slow, self._full = {}, True
            self._lights = None  # whether the lights were still on at the last read (lights_out_seen)
            self.event_type, self._battle_mode_due = self._event_type(), False
            self.arena_kind = self._arena_kind()
            self._session, self._session_base = None, None  # read afresh (_session_standings)
        elif self._battle_mode_due and self._full:
            self.arena_kind = self._arena_kind()
        if self._replay is not None:
            if self._player != self._followed:
                # Another driver followed: the per-lap fuel, tires and draft were the last one's.
                self._fuel_history, self._wear_history, self._fuel_marks = {}, {}, {}
                self._pit_laps, self._fuel_laps = set(), []
                self._draft_time, self._draft_clock = {}, None
            self._player = self._followed
        elif self._player is None:
            self._player = self._local_in(state)  # looked for anew: a spectator may join
        player = self._player
        if player is None:
            # Spectating: the car the spectator camera follows, read as a driver's; without one (the
            # camera not read), the race only.
            watched = self._spectator_target(state)
            if watched is None:
                self._watched = None
                return self._watched_race(state)
            if watched != self._watched:
                # The camera turned to another car: the per-lap fuel, tires and draft were the last one's.
                self._fuel_history, self._wear_history, self._fuel_marks = {}, {}, {}
                self._pit_laps, self._fuel_laps = set(), []
                self._draft_time, self._draft_clock = {}, None
                self._watched = watched
            player = watched
        else:
            self._watched = None
        state_object = state
        times = state + self._offset('state', state, 'times')
        span = struct.unpack('<5i', memory.read(times + TIMES_NOW, TIMES_LIMIT - TIMES_NOW + 4))
        clock, time_limit = span[0], span[-1]  # one read for the clock and the time limit
        stats = self._ref('player', player, 'm_stats')
        laps_completed = memory.u16(stats + self._offset('stats', stats, 'm_lapsCompleted'))
        laps_to_finish = memory.u16(stats + self._offset('stats', stats, 'm_lapsToFinish'))
        try:
            finished = bool(memory.u8(stats + self._offset('stats', stats, 'm_finished')))
        except NotFound:
            finished = False
        checkpoints = self._checkpoint_times(stats, laps_completed)
        position, gates = self._position_and_gates(player)
        car = self._car(player, checkpoints)
        state = LapState(
            clock=clock,
            time_limit=time_limit,
            laps_completed=laps_completed,
            laps_to_finish=laps_to_finish,
            lap_starts=[passed[0] for passed in checkpoints],
            finished=finished,
            checkpoints=tuple(checkpoints),
            position=position,
            gates=gates,
            sector_lines=self._sector_lines,
            car=car,
            pit_laps=frozenset(self._pit_laps),
        )
        players = self._players_with_positions(state_object, gates, clock)
        if position is None:
            # Online, as a client, the game keeps no position: the delta and the fuel
            # trend use the worked-out one.
            position = next((p.position for p in players if p.local), None)
        pitch = self._soccer_pitch(state_object, players)
        balls = self._balls(
            clock
        )  # after the pitch, and before the match (_soccer_view), which looks at both
        state = dataclasses.replace(
            state,
            players=players,
            position=position,
            draft=self._draft_settings(),
            ghosted=self._is_ghosted(),
            on_a_track=self._on_a_track(),
            arena=self.arena_kind,
            special_stage=self._on_a_special_stage(),
            shortcut_seconds=self._shortcut_seconds(state_object),
            compounds=self._compounds_read(),
            track=self._track_name(state_object),
            sun_direction=self._sun,  # read with the track's name, just before
            hotlapping=self._hotlapping_event(state_object),
            cockpit=self.cockpit_camera(),
            native_hud=self.native_hud(),
            session=self._session_standings(players, gates, self._hotlapping_event(state_object)),
            team_score=self._team_score(state_object, players, clock),
            hill=self._hill_view(state_object, players, clock),
            sumo=self._sumo_view(state_object, players, clock),
            deathmatch=self._deathmatch_view(state_object, players, clock),
            tag_event=self._tag_view(state_object, players, clock),
            soccer=self._soccer_view(state_object, players, clock, balls),
            rockets=self._rockets(state_object, players),
            pitch=pitch,
            balls=balls,
        )
        self._fuel_rates.update(players)
        car = state.car
        if car is not None and car.fuel_per_lap is None:
            # Not watched through a whole lap yet (the camera has just turned to it): its use from its fuel read
            # each second for the Standings, so Finish has a number for the race.
            name = next((p.name for p in players if p.local), None)
            share = self._fuel_rates.per_lap(name) if name is not None else None
            if share:
                car = dataclasses.replace(car, fuel_per_lap=share * car.fuel_tank)
                state = dataclasses.replace(state, car=car)
        live = state.live_fuel_trend(self._fuel_marks, self._fuel_history, self._fuel_laps)
        if live is not None:
            state = dataclasses.replace(state, car=dataclasses.replace(car, fuel_trend=live))
        if state.car is not None and state.car.draft is not None:
            share = self._count_draft(state)
            state = dataclasses.replace(state, car=dataclasses.replace(state.car, draft_last_lap=share))
        self._lights = lights_out_seen(state, self._lights)
        if self._watched is not None:
            # Read as a driver's race, still a spectator's: its preset, banners and lap title.
            followed = next((p.name for p in players if p.local), None)
            state = dataclasses.replace(state, spectating=True, followed=followed)
        return state

    def _session_controller(self):
        """The session controller of the event (a TS.ClientSessionController or TS.HostSessionController), or None:
        the race controller's m_gameGUI.m_controller (found joined online on 2026-12-11; no search needed), else
        hosting Services.m_activeServer.m_listener (found hosting the same day)."""
        il = self.il
        try:
            controller = il.ref(self._listener, 'm_gameGUI', 'm_controller')
            if il.class_name(controller).endswith('SessionController'):
                return controller
        except (NotFound, OSError, ReadError, UnicodeDecodeError):
            pass
        try:
            services = il.static_ref(self.services_class, 'sm_instance')
            controller = il.ref(services, 'm_activeServer', 'm_listener')
            return controller if il.class_name(controller).endswith('SessionController') else None
        except (NotFound, OSError, ReadError, UnicodeDecodeError):
            return None

    def _session_standings(self, players=(), gates=(), hotlapping=False):
        """The session's points standings (core.session.SessionStandings), read on full reads (once a second) while
        read_session is on, else the last ones; None where the event has no session (a hotlap, a replay) or it is
        not read. TS.SessionStats (m_totalEventCount, m_finishedEventsCount, m_playerStats: each a
        TS.PlayerSessionStats with m_totalPoints, m_rank, m_player) and the event's points table
        (m_currentEventSettings.race.points, a TS.EventPoints: position1 to position20, pointsForFastestLap, given
        eventScoring times: core.eventpoints.SCORING), as experiments/README.md found them on 2026-12-11."""
        if not self.read_session or self._replay is not None:
            return None
        if not self._full and self._session is not None:
            return self._session
        self._session = None
        controller = self._session_controller()
        if controller is None:
            return None
        il, memory = self.il, self.il.memory
        try:
            stats = self._ref('session', controller, 'm_sessionStats')
            events = self._number('stats', stats, 'm_totalEventCount')
            finished = self._number('stats', stats, 'm_finishedEventsCount')
            drivers = []
            for row in il.list_items(self._ref('stats', stats, 'm_playerStats'))[:SESSION_DRIVERS_MOST]:
                if not row:
                    continue
                profile = memory.u64(row + self._offset('row', row, 'm_player'))
                name, flag = '', 0
                if profile:
                    name = self._string(memory.u64(profile + self._offset('profile', profile, 'm_name')))
                    flag = memory.i32(profile + self._offset('profile', profile, 'flag'))
                drivers.append(
                    SessionDriver(
                        profile,
                        self._number('row', row, 'm_totalPoints'),
                        self._number('row', row, 'm_rank'),
                        name,
                        flag,
                    )
                )
            table, fastest_lap = (), 0
            try:
                points = il.ref(controller, 'm_currentEventSettings', 'race', 'points')
                table = tuple(self._number('points', points, f'position{place}') for place in range(1, 21))
                fastest_lap = self._number('points', points, 'pointsForFastestLap')
                try:
                    kind = memory.u8(points + self._offset('points', points, 'eventScoring'))
                except NotFound:
                    kind = None
                times = SCORING.get(kind, 1)
                table, fastest_lap = tuple(times * given for given in table), times * fastest_lap
            except NotFound:
                pass
        except (NotFound, OSError, ReadError, UnicodeDecodeError) as error:
            log.debug('session standings not read: %s', error)
            return None
        if self._session_base is None:
            self._session_base = finished
            log.info(
                'session: event %s of %s, %s drivers, points %s', finished + 1, events, len(drivers), table
            )
        self._session = SessionStandings(
            events, finished, tuple(drivers), table, fastest_lap, counted=finished > self._session_base
        )
        self._check_points(self._session, players, gates, hotlapping)
        return self._session

    def _check_points(self, session, players, gates, hotlapping):
        """Once TSU has counted an event, the log says whether each driver got what was worked out just before (the user,
        2026-12-23: every kind of event, though TSU's own sums are not known): numbers only, no names. The event after
        may have begun by then."""
        before = self._expected
        if before is not None and session.finished != before[0]:
            self._expected = None
            _finished, kind, totals, gains, notes = before
            if session.finished == before[0] + 1:
                given = {d.profile: d.total - totals.get(d.profile, 0) for d in session.drivers}
                right, wrong = compared(gains, given)
                log.info(
                    'points check: event %s (%s): %s of %s drivers as worked out%s',
                    session.finished,
                    kind,
                    right,
                    right + len(wrong),
                    ''.join(
                        f'; {notes[key]}: worked out {ours}, TSU gave {theirs}' for key, ours, theirs in wrong
                    ),
                )
        if session.counted or not players:
            return
        order = ranked(players, hotlapping, gates)
        gains = event_gains(session, order, fastest_driver(players))
        notes = {
            player.profile: f'place {place}'
            + (f', extras {player.event_score.bonus:+d}' if player.event_score is not None else '')
            for place, player in enumerate(order, 1)
        }
        totals = {driver.profile: driver.total for driver in session.drivers}
        self._expected = (session.finished, self.arena_kind or 'race', totals, gains, notes)

    def _track_name(self, state):
        """The track's name: EventState.m_level (TS.Level) .m_properties (TS.LevelProperties)
        .name, found in the game's metadata on 2026-11-12. Read once an event; '' where missing."""
        # By value: the state's address is a new int at each read (`is not` read it again every time).
        if self._track_for != state:
            self._track_for, self._track, self._sun = state, '', None
            try:
                level = self._ref('state', state, 'm_level')
                properties = self._ref('level', level, 'm_properties')
                where = properties + self._offset('level properties', properties, 'name')
                self._track = self._string(self.il.memory.u64(where))
                self._sun = self._read_sun(level, properties)
            except (NotFound, OSError):
                pass
        return self._track

    def _read_sun(self, level, properties):
        """The track's sunDirection, once an event, logged with its time of day; None where not read.
        TS.Level .m_nature (TS.Nature) .m_locationProperties (TS.LocationProperties) .sunDirection
        (0 by default) and .time (10.0 by default), found in the game's metadata. TSU's sun sets at
        sunDirection, in the compass's degrees (clockwise from up on the map): it is west, and north
        is it + 90° (experiments/README.md, "TSU's sun"; the compass's north since 2026-11-20)."""
        values = {}
        try:
            nature = self._ref('level', level, 'm_nature')
            location = self._ref('nature', nature, 'm_locationProperties')
            for name in ('sunDirection', 'time'):
                try:
                    values[name] = f'{self._number("location properties", location, name):g}'
                except (NotFound, OSError) as error:
                    values[name] = f'not read ({error})'
        except (NotFound, OSError) as error:
            log.info('sun: not read (%s)', error)
            return None
        try:
            base = f'{self._number("level properties", properties, "location"):g}'
        except (NotFound, OSError):
            try:
                where = properties + self._offset('level properties', properties, 'location')
                base = repr(self._string(self.il.memory.u64(where)))
            except (NotFound, OSError) as error:
                base = f'not read ({error})'
        log.info(
            'sun: track %r, location %s, sunDirection %s, time %s',
            self._track,
            base,
            values['sunDirection'],
            values['time'],
        )
        try:
            return float(values['sunDirection'])
        except ValueError:  # 'not read (...)'
            return None

    def cockpit_camera(self):
        """Whether the race camera now sits at the driver, the view of the first person (asked
        for by the user on 2026-11-13: the proximity radar only there). The race controller's
        TS.EventController.m_audio (TS.Audio) .m_raceCameras (TS.RaceCameras) .m_cameras[0]
        (TS.RaceCamera, the player's) .m_cameraPropertiesUpdater .m_properties
        (TS.RaceCameraProperties): its cameraPosition is TS.CameraPositionMode, AlignTarget
        (COCKPIT_POSITION) for a camera that turns with the car, and its distance from it. Read
        in a replay on the user's PC (2026-11-13): keys 4 to 7 AlignTarget at 1.5 to 2.2, the
        rest following behind or from above at 12 to 80. None where it cannot be read."""
        try:
            audio = self._ref('event controller', self._listener, 'm_audio')
            cameras = self._ref('audio', audio, 'm_raceCameras')
            camera = next(c for c in self.il.list_items(self._ref('race cameras', cameras, 'm_cameras')) if c)
            updater = self._ref('race camera', camera, 'm_cameraPropertiesUpdater')
            properties = self._ref('camera updater', updater, 'm_properties')
            position = self.il.memory.i32(properties + self._offset('camera', properties, 'cameraPosition'))
            distance = self._number('camera', properties, 'distance')
            cockpit = position == COCKPIT_POSITION and distance <= COCKPIT_MOST_DISTANCE
        except (NotFound, OSError, StopIteration, TypeError):
            cockpit = None
        if cockpit != self._camera_logged:
            self._camera_logged = cockpit
            log.info('camera: %s', {True: 'at the driver', False: 'outside the car'}.get(cockpit, 'not read'))
        return cockpit

    def native_hud(self):
        """Whether TSU's own HUD shows: Space (TSU's "hide UI" key) runs TS.PlayerHUD.ToggleHUDVisibility,
        which sets m_hudVisible on its ranking list (found in the game's metadata on 2026-12-06). Reached
        as the race controller's TS.EventController.m_gameGUI (TS.GameGUI) .m_gameHUD (TS.GameHUD)
        .m_playerHUDs[0] (TS.PlayerHUD, the main player's) .m_rankingListGUI (TS.RankingListGUI)
        .m_hudVisible. None where it cannot be read (before the HUD is made, at an event's start). Read
        at the full reads only (about once a second): it changes only with a key press."""
        if not self._full and self._native_logged != 'unread':
            return self._native_logged
        try:
            gui = self._ref('event controller', self._listener, 'm_gameGUI')
            game_hud = self._ref('game gui', gui, 'm_gameHUD')
            huds = self._ref('game hud', game_hud, 'm_playerHUDs')
            player_hud = next(hud for hud in self._items(huds) if hud)
            ranking = self._ref('player hud', player_hud, 'm_rankingListGUI')
            shown = bool(self.il.memory.u8(ranking + self._offset('ranking list', ranking, 'm_hudVisible')))
        except (NotFound, OSError, StopIteration, TypeError):
            shown = None
        if shown != self._native_logged:
            self._native_logged = shown
            log.info("TSU's own HUD: %s", {True: 'shown', False: 'hidden'}.get(shown, 'not read'))
        return shown

    def _native(self, role, obj):
        """Unity's own object behind one of its script objects (UnityEngine.Object.m_CachedPtr)."""
        return self._ref(role, obj, 'm_CachedPtr')

    def _find_names(self):
        """Where car_names reads: the race camera's Unity camera (TS.RaceCamera.m_camera, of the camera cockpit_camera
        reads) and each car's transform (TS.VehicleState.transform), with the drivers' names. Looked up with the
        full reads, about once a second; cars out of the race are left out."""
        il, memory = self.il, self.il.memory
        self._name_spots = None
        try:
            audio = self._ref('event controller', self._listener, 'm_audio')
            cameras = self._ref('audio', audio, 'm_raceCameras')
            race_camera = next(c for c in il.list_items(self._ref('race cameras', cameras, 'm_cameras')) if c)
            camera = self._native('unity camera', self._ref('race camera', race_camera, 'm_camera'))
            players = il.list_items(self._ref('state', self._state, 'players'))
        except (NotFound, OSError, StopIteration) as error:
            self._say_names(f'no camera ({error or type(error).__name__})')
            return
        spots = []
        for player in players:
            if not player:
                continue
            try:
                profile = il.ref(self._ref('player', player, 'm_playerInfo'), 'm_profile')
                name = self._string(memory.u64(profile + self._offset('profile', profile, 'm_name')))
                vehicle = self._ref('player', player, 'm_vehicle')
                state = self._ref('vehicle', vehicle, 'm_state')
                if memory.u8(state + self._offset('vstate', state, 'disabled')):
                    continue
                transform = self._native('unity transform', self._ref('vstate', state, 'transform'))
                stats = vehicle + self._offset('vehicle', vehicle, 'm_statsNewPosition')
            except (NotFound, OSError):
                continue
            spots.append((name, player == self._player, transform, stats))
        self._name_spots = camera, spots

    def names_view(self):
        """The camera's view now, to tell a new frame by (CachedReader.car_names); None where there is none to read, and
        for the moment it is bare (carnames.blank)."""
        if self._name_spots is None:
            return None
        view = self.il.memory.read(self._name_spots[0] + carnames.CAMERA_MATRICES, carnames.VIEW_SIZE)
        return None if carnames.blank(struct.unpack('<16f', view)) else view

    def name_targets(self):
        """(the native camera, each car's native transform) where the names are read, for a reader that reads a
        frame of them in one go (the Rust reader's names_frame); None where they are not found."""
        if self._name_spots is None:
            return None
        camera, spots = self._name_spots
        return camera, [transform for _name, _own, transform, _stats in spots]

    def car_names(self, at=0.0):
        """The camera and every car's place as the game draws them now (carnames.NamesRead), for the names above the
        cars; None where they cannot be read. `at`: when (time.perf_counter). Read many times a second, so from the
        places _find_names found."""
        if self._name_spots is None:
            return None
        camera, spots = self._name_spots
        read = self.il.memory.read
        try:
            matrices = carnames.read_camera(read, camera)
        except OSError:
            matrices = None
        places = []
        for _name, _own, transform, _stats in spots:
            try:
                places.append(carnames.read_place(read, transform))
            except OSError:
                places.append(None)
        return self._names_found(matrices, places, at)

    def names_from(self, raw, places, at):
        """car_names from a frame read in one go: the camera's 128 bytes (None: not read) and each transform's place
        (None where it has none), in name_targets' order."""
        return self._names_found(None if raw is None else carnames.camera_matrices(raw), places, at)

    def _names_found(self, matrices, places, at):
        if self._name_spots is None:
            return None
        if matrices is None and self._names_kept is not None and self._names_missed < carnames.HELD_MOST:
            self._names_missed += 1
            return (
                self._names_kept
            )  # Unity is drawing with the camera (carnames.blank): the next read has it again
        if matrices is None:
            self._names_kept = None
            self._say_names("the camera's matrices are not where they were in TSU's Unity 2021.3.27")
            return None
        cars, own_stats = [], None
        for (name, own, _transform, stats), place in zip(self._name_spots[1], places, strict=True):
            if place is not None:
                turn = carnames.forward_of(place[3:7]) if len(place) == 7 else None  # the rotation, from Rust
                nose = (
                    carnames.nose_of(place[3:7]) if own and len(place) == 7 else None
                )  # for the moving mark
                cars.append(carnames.NamedCar(name, own, tuple(place[:3]), turn, nose))
                own_stats = stats if own else own_stats
        found = carnames.NamesRead(*matrices, tuple(cars), at)
        self._names_kept, self._names_missed = found, 0
        if cars and self._names_logged != 'read':
            self._say_names('read', self._names_facts(found, own_stats))
        return found

    def _names_facts(self, found, stats):
        """For the log, to tell from a race whether the places are right: where one's own car is in the picture (near the
        middle in most cameras) and how far that is from where the race itself has the car (next to nothing)."""
        own = next((car.place for car in found.cars if car.own), None)
        if own is None:
            return f'{len(found.cars)} cars, none your own'
        at = carnames.on_screen(own, found.view, found.projection, (100, 100))
        where = (
            'behind the camera' if at is None else f'{at[0]:.0f}% across and {at[1]:.0f}% down the picture'
        )
        try:
            place = struct.unpack('<3f', self.il.memory.read(stats, 12))
        except OSError:
            place = (0.0, 0.0, 0.0)
        apart = (
            f'{math.dist(place, own):.1f} from its race position'
            if any(place)
            else 'no race position to compare'
        )
        return f'{len(found.cars)} cars; your own {where}, {apart}'

    def _say_names(self, how, facts=''):
        if how != self._names_logged:
            self._names_logged = how
            log.info('names above the cars: %s%s', how, f' ({facts})' if facts else '')

    def _items(self, items):
        """The references in a List<T> or a T[] (an array: its length at ARRAY_LENGTH)."""
        if self.il.class_name(items).endswith('[]'):
            size = self.il.memory.i32(items + ARRAY_LENGTH)
            if not 0 <= size <= 64:
                raise NotFound('implausible array length')
            return list(struct.unpack(f'<{size}Q', self.il.memory.read(items + ARRAY_DATA, 8 * size)))
        return self.il.list_items(items)

    def _hotlapping_event(self, state):
        """Whether the event is hotlapping, as qualifying is run (the user, 2026-11-13: the
        player list and lap times kept race order in qualifying): EventState.m_eventStats
        (TS.EventStats) .raceStats (TS.RaceStats) .m_hotlappingOnCircuit, 1 in a hotlapping
        replay on the user's PC (2026-11-13). Read once an event; False where missing."""
        if self._hotlapping_for != state:  # by value: a new int at each read
            self._hotlapping_for, self._hotlapping = state, False
            try:
                stats = self._ref('state', state, 'm_eventStats')
                race_stats = self._ref('event stats', stats, 'raceStats')
                flag = race_stats + self._offset('race stats', race_stats, 'm_hotlappingOnCircuit')
                self._hotlapping = bool(self.il.memory.u8(flag))
            except (NotFound, OSError):
                pass
        return self._hotlapping

    def _shortcut_seconds(self, state):
        """How long TSU slows a car for a shortcut in this event: EventState's
        ShortcutSlowdownUpdater.m_slowdownTicks (150 on the user's track, 2026-11-11), in
        seconds at TICKS_PER_SECOND. Read once an event; 0.0 where it is missing."""
        if self._shortcut_for != state:  # by value: a new int at each read
            self._shortcut_for, self._shortcut_length = state, 0.0
            try:
                updater = self._ref('state', state, 'shortcutSlowdownUpdater')
                ticks = self._number('slowdown', updater, 'm_slowdownTicks')
                self._shortcut_length = max(float(ticks), 0.0) / TICKS_PER_SECOND
            except (NotFound, ReadError):
                pass
        return self._shortcut_length

    def _players_with_positions(self, state, gates, clock):
        """Every player, with a position from the replay recorder or worked out where
        the game keeps none."""
        players = self._players(state)
        if any(p.position is None for p in players):
            recorded = self._recorded_positions(clock)
            if recorded:
                players = tuple(
                    dataclasses.replace(p, position=recorded[i])
                    if p.position is None and i in recorded
                    else p
                    for p, i in zip(players, self._player_indices)
                )
        return self._pit_stops.update(self._reckoning.fill(players, gates, clock), clock)

    def _watched_race(self, state):
        """The race as a spectator sees it: all the players and no car of the player's
        own. The lap count is the leader's, the rest comes from the first driver with
        statistics, as the limit and the track are the same for all."""
        il, memory = self.il, self.il.memory
        times = state + self._offset('state', state, 'times')
        span = struct.unpack('<5i', memory.read(times + TIMES_NOW, TIMES_LIMIT - TIMES_NOW + 4))
        clock, time_limit = span[0], span[-1]
        laps_to_finish, gates = 0, ()
        for player in il.list_items(self._ref('state', state, 'players')):
            if not player:
                continue
            try:
                stats = self._ref('player', player, 'm_stats')
                laps_to_finish = memory.u16(stats + self._offset('stats', stats, 'm_lapsToFinish'))
                gates = self._position_and_gates(player)[1]
            except (NotFound, OSError):
                continue
            if gates or self._gates is not None:
                break
        players = self._players_with_positions(state, gates, clock)
        followed = self.spectated_driver(state, players)
        pitch = self._soccer_pitch(state, players)
        balls = self._balls(clock)
        return LapState(
            clock=clock,
            time_limit=time_limit,
            laps_completed=max((p.laps_completed for p in players), default=0),
            laps_to_finish=laps_to_finish,
            lap_starts=[],
            gates=gates,
            players=players,
            spectating=True,
            compounds=self._compounds_read(),
            track=self._track_name(state),
            sun_direction=self._sun,  # read with the track's name, just before
            on_a_track=self._on_a_track(),
            arena=self.arena_kind,
            special_stage=self._on_a_special_stage(),
            hotlapping=self._hotlapping_event(state),
            followed=followed,
            native_hud=self.native_hud(),
            session=self._session_standings(players, gates, self._hotlapping_event(state)),
            team_score=self._team_score(state, players, clock),
            hill=self._hill_view(state, players, clock),
            sumo=self._sumo_view(state, players, clock),
            deathmatch=self._deathmatch_view(state, players, clock),
            tag_event=self._tag_view(state, players, clock),
            soccer=self._soccer_view(state, players, clock, balls),
            rockets=self._rockets(state, players, followed),
            pitch=pitch,
            balls=balls,
        )

    def spectated_driver(self, state, players):
        """The name of the driver the spectator camera follows (_spectator_target), or None where it
        cannot be read."""
        target = self._spectator_target(state)
        if target is None:
            return None
        try:
            index = self.il.list_items(self._ref('state', state, 'players')).index(target)
        except (NotFound, OSError, ValueError):
            return None
        return next((p.name for p, i in zip(players, self._player_indices) if i == index), None)

    def _spectator_target(self, state):
        """The TS.EventPlayer the spectator camera follows, or None where it cannot be read. The race
        controller's m_audio.m_raceCameras.m_cameras[0] is the camera the cockpit view is read from
        (cockpit_camera); its m_targetChooser.m_target is the TS.EventPlayer it follows, as a replay's
        camera (_followed_driver). Seen live on 2026-12-06: the log says `spectating: the camera follows
        player N` at each change, or why it was not read (once at an event's first moment)."""
        il = self.il
        try:
            audio = self._ref('event controller', self._listener, 'm_audio')
            cameras = self._ref('audio', audio, 'm_raceCameras')
            camera = next(c for c in il.list_items(self._ref('race cameras', cameras, 'm_cameras')) if c)
            chooser = self._ref('spectator camera', camera, 'm_targetChooser')
            target = self._ref('chooser', chooser, 'm_target')
            seen = il.list_items(self._ref('state', state, 'players')).index(target)
        except (NotFound, OSError, StopIteration, ValueError) as error:
            target, seen = None, f'not read ({error or "no camera"})'
        if seen != self._spectated_logged:
            self._spectated_logged = seen
            log.info('spectating: the camera follows player %s', seen)
        return target

    def _count_draft(self, state):
        """Add the race time since the last read to this lap's time in a slipstream (when
        the draft is at least DRAFT_COUNTS); the share of the last lap spent in one, or
        None before a lap is done."""
        lap = len(state.checkpoints) - 1
        last_clock, self._draft_clock = self._draft_clock, state.clock
        moved = last_clock is not None and 0 < state.clock - last_clock <= UNITS_PER_SECOND
        if moved and lap >= 0 and state.car.draft >= DRAFT_COUNTS:
            self._draft_time[lap] = self._draft_time.get(lap, 0) + state.clock - last_clock
        times = state.lap_times
        if lap < 1 or len(times) < lap or times[lap - 1] <= 0:
            return None
        return min(self._draft_time.get(lap - 1, 0) / times[lap - 1], 1.0)

    def _car(self, player, checkpoints):
        """Fuel, tires and speed of the local car, or None where the game lacks them. `checkpoints`: its laps'
        checkpoint times so far."""
        memory = self.il.memory
        lap, checkpoint = len(checkpoints) - 1, len(checkpoints[-1]) - 1 if checkpoints else -1
        try:
            vehicle = self._ref('player', player, 'm_vehicle')
            state = self._ref('vehicle', vehicle, 'm_state')
            updater = self._ref('vehicle', vehicle, 'm_stateUpdater')
            self._read_compounds(updater)
            fuel_used = memory.i32(state + self._offset('vstate', state, 'fuelConsumption'))
            tire_wear = memory.i32(state + self._offset('vstate', state, 'tireWear'))
            fuel_on = bool(memory.u8(updater + self._offset('updater', updater, 'm_fuelEnabled')))
            tires_on = bool(memory.u8(updater + self._offset('updater', updater, 'm_tireWearEnabled')))
            speed = memory.f32(updater + self._offset('updater', updater, 'm_forwardSpeed'))
            settings = self._ref('updater', updater, 'm_fuelSettings')
            tank = memory.i32(settings + self._offset('fuel', settings, 'maxFuelConsumptionInEvent'))
        except NotFound:
            return None
        throttle, brake = self._pedals(updater)
        health, downforce_from, slowed_from = self._health(state, updater)
        draft, downforce_loss = self._drafting(updater)
        trend = None
        if lap_start_seen(self._fuel_history, lap, checkpoint):
            self._fuel_history[lap] = fuel_used
            self._wear_history[lap] = tire_wear
        in_pit_area = self._in_pit_area(state)
        if in_pit_area and lap >= 0:
            self._pit_laps.add(lap)
        times = times_of_laps(checkpoints)
        # Nothing to compare a lap in the pits with: a refuelling under way would look like fuel saved.
        uses = {} if lap in self._pit_laps else lap_uses(self._fuel_history, self._pit_laps)
        self._fuel_laps = usual_laps(uses, times)
        if lap >= 0:
            self._fuel_marks.setdefault(lap, {}).setdefault(checkpoint, fuel_used)
            trend = fuel_trend(
                self._fuel_marks, self._fuel_history, lap, checkpoint, fuel_used, self._fuel_laps
            )
        compound, tire_change = self._compound_and_change(state)
        return CarState(
            fuel_on=fuel_on,
            fuel_used=fuel_used,
            fuel_tank=tank,
            tires_on=tires_on,
            tire_wear=tire_wear,
            speed=speed,
            fuel_per_lap=per_lap(self._fuel_history, self._pit_laps, times),
            wear_per_lap=per_lap(self._wear_history, self._pit_laps, times),
            fuel_trend=trend,
            throttle=throttle,
            brake=brake,
            health=health,
            downforce_from=downforce_from,
            slowed_from=slowed_from,
            draft=draft,
            draft_downforce_loss=downforce_loss,
            tire_change=tire_change,
            tire_change_seconds=self._change_ticks / TICKS_PER_SECOND,
            tire_max=self._tire_limits[compound if compound is not None else 0],
            compound=compound,
            compounds=tuple(zip(self._compound_names, self._tire_limits, strict=True))[
                : self._compounds or 0
            ],
            **(self._pit_rates(state, updater, settings) if in_pit_area else {}),
            body=self._body(vehicle),
            **(self._gear(vehicle) if self.read_gear else {}),
            reversing=self.read_gear and self._reversing(state),
            steering=self._steering(updater) if self.read_steering else None,
            controller=self._controller_active(player) if self.read_steering else None,
        )

    def _in_pit_area(self, state):
        """Whether the car is anywhere in the pit area (TS.VehicleState.inPitArea); False where not read."""
        try:
            return bool(self.il.memory.u8(state + self._offset('vstate', state, 'inPitArea')))
        except (NotFound, ReadError):
            return False

    def _pit_rates(self, state, updater, fuel):
        """{'refuel_rate', 'repair_rate'} a second, read only for a car in the pit area: how fast TSU fills and
        repairs a car stopped in its box. TS.FuelSettings (`fuel`) .fuelPerEvenPitTick and .fuelPerOddPitTick, by turns;
        CarStateUpdater.m_pitHitPointRegenerationPerTick (from the game's metadata, 2026-12-16)."""
        rates = {}
        try:
            even = self._number('fuel', fuel, 'fuelPerEvenPitTick')
            rates['refuel_rate'] = (
                (even + self._number('fuel', fuel, 'fuelPerOddPitTick')) / 2 * TICKS_PER_SECOND
            )
        except (NotFound, ReadError):
            pass
        try:
            most = self._number('vstate', state, 'maxHitPoints')
            points = self._number('updater', updater, 'm_pitHitPointRegenerationPerTick')
            if most > 0:
                rates['repair_rate'] = points * TICKS_PER_SECOND / most
        except (NotFound, ReadError):
            pass
        return rates

    def _body(self, vehicle):
        """The number of the car's body (TS.VehicleModel.m_vehicleModelType, seen in a race on 2026-12-16 with
        experiments/tsu_livery_probe.py), for its picture in the Pit stop section; None where not read."""
        try:
            model = self._ref('vehicle', vehicle, 'm_vehicleModel')
            body = self.il.memory.u8(model + self._offset('vehicle model', model, 'm_vehicleModelType'))
        except (NotFound, ReadError):
            return None
        return body if body < VEHICLE_BODIES else None

    def _controller_active(self, player):
        """Whether TSU has the player's controller active: True a controller, False the keyboard, None
        where not read. TS.PlayerControlsSettings.m_joystickActive of EventPlayer.m_localControls (found
        with experiments/tsu_controls_probe.py on 2026-11-29: 1 with a Steam Controller in use; its
        left and right are the keys, 276 and 275, the arrows)."""
        try:
            controls = self._ref('player', player, 'm_localControls')
            return bool(
                self.il.memory.u8(controls + self._offset('local controls', controls, 'm_joystickActive'))
            )
        except (NotFound, ReadError):
            return None

    def _steering(self, updater):
        """-1 (full left) to 1 (full right), or None where not read: the player's steering input,
        TS.CarControls.steer (CarStateUpdater.m_controls), at once as it changes (asked for by the user
        on 2026-11-28). The wheels' turn, TS.RotationUpdater.m_steering, was tried first: TSU eases the
        wheels towards the input and back, so the bar kept showing a turn after the player had let go
        (reported by the user on 2026-11-29). It stays for where the input is not a fraction, over the
        car's full lock (TS.SteeringProperties.maxSteering) where found."""
        try:
            value = self._number('controls', self._ref('updater', updater, 'm_controls'), 'steer')
            full = 1.0
        except (NotFound, ReadError):
            value = None
        source = 'the input' if isinstance(value, float) else 'the wheels'
        if source != self._steering_from:
            self._steering_from = source
            log.info('steering: from %s (CarControls.steer: %s)', source, type(value).__name__)
        if not isinstance(value, float):
            try:
                rotation = self._ref('updater', updater, 'm_rotationUpdater')
                value = self._number('rotation', rotation, 'm_steering')
                full = self._full_lock(rotation)
            except (NotFound, ReadError):
                return None
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            return None
        return min(max(value / full, -1.0), 1.0)

    def _full_lock(self, rotation):
        """The car's full lock in m_steering's units (TS.SteeringProperties.maxSteering, through
        RotationUpdater.m_properties .steering), kept for the car; 1.0 where it is not there."""
        if self._steering_lock_for != rotation:
            self._steering_lock_for, self._steering_lock = rotation, 1.0
            try:
                properties = self._ref('rotation', rotation, 'm_properties')
                steering = self._ref('car physics', properties, 'steering')
                lock = self._number('steering', steering, 'maxSteering')
                if isinstance(lock, (int, float)) and math.isfinite(lock) and lock > 0:
                    self._steering_lock = float(lock)
            except (NotFound, ReadError):
                pass
            log.info('steering: full lock %s', self._steering_lock)
        return self._steering_lock

    def _reversing(self, state):
        """Whether the car is in reverse: TS.VehicleState.reversing (reported by the user on
        2026-11-13: reversing showed the engine sound's gear 2)."""
        try:
            return bool(self.il.memory.u8(state + self._offset('vstate', state, 'reversing')))
        except (NotFound, OSError):
            return False

    def _gear(self, vehicle):
        """{'gear', 'revs'} of the car's engine sound: TS.VehicleModel.m_engineAudio
        (TS.EngineAudio) .m_gear, from 0 for the first (it picks the gear's ratio from
        m_gearRatios: a replay on the user's PC, 2026-11-13, matched the ratios that way), and
        .m_enginePitch (about 0.55 to 0.9 driving, up to the shift at about 0.9). {} where
        not read (asked for by the user on 2026-11-13: the gear and the revs)."""
        try:
            model = self._ref('vehicle', vehicle, 'm_vehicleModel')
            audio = self._ref('vehicle model', model, 'm_engineAudio')
            gear = self.il.memory.i32(audio + self._offset('engine audio', audio, 'm_gear'))
            pitch = self._number('engine audio', audio, 'm_enginePitch')
        except (NotFound, OSError):
            return {}
        if not 0 <= gear < MAX_GEARS or not math.isfinite(pitch):
            return {}
        return {'gear': gear + 1, 'revs': pitch}

    def _compound_and_change(self, state):
        """(the car's tire compound's index or None, how far a tire change has come 0 to 1),
        both from tireCompoundAndChangeTicks: the compound in its lowest bits, the change's
        ticks above them, against the event's change length (_tire_change_ticks)."""
        try:
            value = self._number('vstate', state, 'tireCompoundAndChangeTicks')
        except (NotFound, ReadError):
            return None, 0.0
        ticks = value >> COMPOUND_BITS
        return value & COMPOUND_MASK, change_share(ticks, self._change_ticks)

    def _drafting(self, updater):
        """(draft 0 to 1, downforce lost 0 to 1) of the local car, or (None, 0.0) without
        drafting. TS.CarStateUpdater keeps the slipstream's effect as multipliers: on the
        air resistance (m_draftingViscosityFactor, 1 - speed effect x draft) and on the
        downforce (m_draftingDownforceFactor, 1 - downforce reduction x draft); checked
        online: 0.927 and 0.418 at 10 % and 80 %, both a draft of 0.73."""
        settings = self._draft_settings()
        if settings is None:
            return None, 0.0
        speed_effect = settings.speed_effect
        try:
            drag = self._number('updater', updater, 'm_draftingViscosityFactor')
            downforce = self._number('updater', updater, 'm_draftingDownforceFactor')
        except (NotFound, ReadError):
            return None, 0.0
        draft = min(max((1 - drag) / speed_effect, 0.0), 1.0)
        return draft, min(max(1 - downforce, 0.0), 1.0)

    def _health(self, state, updater):
        """(health, downforce_from, slowed_from), each 0 to 1, or Nones in an event without
        damage. Health is TS.VehicleState.hitPoints of maxHitPoints; the limits are the
        game's own (CarStateUpdater: hit points to relative health multipliers, which are
        1 / the hit points where the effect starts)."""
        try:
            most = self._number('vstate', state, 'maxHitPoints')
            points = self._number('vstate', state, 'hitPoints')
            enabled = self._number('updater', updater, 'm_gradualDamageEnabled')
        except (NotFound, ReadError):
            return None, None, None
        if most <= 0 or not (enabled or points < most):
            return None, None, None

        def limit(name):
            try:
                multiplier = self._number('updater', updater, name)
            except (NotFound, ReadError):
                return None
            return min(1 / multiplier / most, 1.0) if multiplier > 0 else None

        return (
            min(max(points / most, 0.0), 1.0),
            limit('m_hitPointsToRelativeHealthMultiplierForDownforceLoss'),
            limit('m_hitPointsToRelativeHealthMultiplierForAcceleration'),
        )

    def _string(self, address):
        if not address:
            return ''
        length = self.il.memory.i32(address + STRING_LENGTH)
        if not 0 <= length <= MAX_NAME:
            return ''
        return self.il.memory.read(address + STRING_CHARS, 2 * length).decode('utf-16-le', 'replace')

    def _players(self, state):
        """Every player of the race (PlayerState); empty where the game has no list."""
        il = self.il
        try:
            players = il.list_items(self._ref('state', state, 'players'))
        except (NotFound, OSError):
            return ()
        self._read_teams(state)
        found, indices = [], []
        self._position_spots = []  # (place in `found`, where its car's position is), for _positions_together
        self._vehicle_spots = {}
        for index, player in enumerate(players):
            if not player:
                continue
            try:
                self._players_found = len(found)  # its place in `found`, for _position_spots
                found.append(self._player_state(player))
                indices.append(index)
            except (NotFound, OSError):
                continue  # one unreadable player must not hide the others
        self._player_indices = indices  # each one's place in the game's list
        found = self._with_battle(state, self._positions_together(found), indices)
        scores = self._event_scores(state)
        if scores:
            found = [
                dataclasses.replace(player, event_score=scores[index]) if index in scores else player
                for player, index in zip(found, indices)
            ]
        return tuple(found)

    def _event_scores(self, state):
        """{player index: EventScore} of an arena event, from TSU's own ranking of it (core.eventpoints: the entries are in
        ranking order, seen in a King of the hill on 2026-12-23), read on full reads; {} on a track or where not read."""
        kind = self.arena_kind
        if kind not in RANKINGS:
            return {}
        if self._scores_for == state and not self._full:
            return self._scores
        self._scores_for, self._scores = state, {}
        stats_name, index_name = RANKINGS[kind]
        role = f'{stats_name} entry'
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), stats_name)
            ranking = self._ref(stats_name, stats, 'm_ranking')
            entries = [
                (entry, self._number(role, entry, index_name))
                for entry in self._items(self._ref(f'{stats_name} ranking', ranking, 'm_entries'))
                if entry
            ]
        except (NotFound, ReadError, OSError, struct.error) as error:
            self._say_scores(f'event ranking: {kind}: not read ({error})')
            return {}
        bonuses, by_place, rules = {}, True, 'the extras not read'
        try:
            bonuses, by_place, rules = self._event_bonuses(state, kind, stats, ranking, entries, role)
        except (NotFound, ReadError, OSError, struct.error) as error:
            rules = f'the extras not read ({error})'  # the places still count
        self._say_scores(f'event ranking: {kind}: {rules}')
        counts = self._event_counts(kind, stats, entries, role)
        self._scores = {
            index: EventScore(place, bonuses.get(index, 0), by_place, counts.get(index))
            for place, (_entry, index) in enumerate(entries, 1)
        }
        return self._scores

    def _event_counts(self, kind, stats, entries, role):
        """{player index: EventCounts} of an arena event, for the Arena standings' event columns (core.eventcolumns), each
        number None where it is not read; the log says which are."""
        if kind not in COLUMNS:
            return {}

        def number(entry, name):
            try:
                return int(self._number(role, entry, name))
            except (NotFound, ReadError, OSError, struct.error):
                return None

        spots = {index: spot for spot, index in enumerate(self._player_indices)}
        first_name, second_name = COLUMNS[kind][1]
        start = 0
        if kind == 'sumo':  # how long they lasted
            try:
                start = self._number('battle stats', stats, 'm_startTime')
            except (NotFound, ReadError, OSError, struct.error):
                pass
        found = {}
        for entry, index in entries:
            second = number(entry, second_name)
            found[index] = EventCounts(
                kind,
                number(entry, first_name),
                max(second - start, 0) if kind == 'sumo' and second else second,
                self._health_now(spots.get(index)) if kind in HEALTH_KINDS else None,
                kind in LIT_FIELDS and bool(number(entry, LIT_FIELDS[kind])),
                kind in OUT_FIELDS and (number(entry, OUT_FIELDS[kind]) or 0) > 0,
            )
        said = f'event columns: {kind}: ' + ', '.join(
            f'{name} {"read" if any(getattr(c, part) is not None for c in found.values()) else "not read"}'
            for name, part in ((first_name, 'first'), (second_name, 'second'))
        )
        if said != self._counts_said:
            self._counts_said = said
            log.info('%s', said)
        return found

    def _say_scores(self, said):
        if said != self._scores_said:
            self._scores_said = said
            log.info('%s', said)

    def _event_bonuses(self, state, kind, stats, ranking, entries, role):
        """({player index: points besides the place's}, whether places give points, the rules in words) of an arena event,
        by the host's settings (core.eventpoints.EXTRAS, IN_TEAMS)."""
        settings = self._ref('state', state, 'm_eventSettings')

        def setting(group, name):
            return self._number(f'{group} settings', self._ref('event settings', settings, group), name)

        bonuses, words = dict.fromkeys((index for _entry, index in entries), 0), []
        if kind in EXTRAS:
            group, counts = EXTRAS[kind]
            spread = True
            if kind == 'tag':
                tag = self._ref('event settings', settings, group)
                rules = self.il.memory.u8(tag + self._offset('tag settings', tag, 'tagRules'))
                spread = rules == SPREAD_TAG
                words.append(f'tagRules {rules}')
            for counted, worth_name, sign in counts if spread else ():
                worth = sign if worth_name is None else sign * setting(group, worth_name)
                words.append(f'{counted} x {worth}')
                for entry, index in entries:
                    bonuses[index] += int(self._number(role, entry, counted)) * worth
            if kind == 'tag' and spread:
                worth = setting(group, 'spreadTagSurvivalPoints')
                words.append(f'not tagged {worth}')
                for entry, index in entries:
                    if not self._number(role, entry, 'm_currentlyTagged'):
                        bonuses[index] += worth
        by_place = True
        if self._teams and kind in IN_TEAMS:
            place_group, place_name, win_group, win_name = IN_TEAMS[kind]
            if place_name is not None:
                by_place = bool(setting(place_group, place_name))
            worth = setting(win_group, win_name)
            words.append(f'the winning team {worth} each')
            if worth:
                first = self._leading_team(kind, stats, ranking)
                for entry, index in entries:
                    if first and self.il.memory.u8(entry + self._offset(role, entry, 'm_team')) == first:
                        bonuses[index] += worth
        words.append('points by place' if by_place else 'no points by place')
        return bonuses, by_place, ', '.join(words)

    def _leading_team(self, kind, stats, ranking):
        """The number of the team leading an arena event alone; 0 where none does."""
        teams = self._ref(f'{kind} ranking teams', ranking if kind != 'soccer' else stats, 'm_teamRanking')
        if kind == 'hill':  # not seen in teams yet: by each team's time on the hill
            return leading_team(
                (
                    self.il.memory.u8(entry + self._offset('hill team', entry, 'm_team')),
                    self._number('hill team', entry, 'm_time'),
                )
                for entry in self._items(self._ref('hill teams', teams, 'm_entries'))
                if entry
            )
        # Lists by team number, as seen in capture the flag.
        name = 'm_teamGoalsScoredTotal' if kind == 'soccer' else 'm_teamWins'
        first = leading_team(enumerate(self._small_numbers(self._ref(f'{kind} teams', teams, name))))
        if not first and kind == 'teamdeathmatch':  # one round: by the wrecks
            wrecks = self._small_numbers(self._ref(f'{kind} teams', teams, 'm_teamWreckPoints'))
            first = leading_team(enumerate(wrecks))
        return first

    def _battle_ranking(self, state):
        """The TS.BattleRanking of a team battle (capture the flag: EventState.m_eventStats.battleStats, with m_teamBattle
        set, .m_ranking; from the game's metadata on 2026-12-22), or 0. Looked for once a race and, while not found, at
        each full read, as TSU may fill the stats in only as the battle starts."""
        if self._battle_for == state and (self._battle or not self._full):
            return self._battle
        self._battle_for, self._battle = state, 0
        try:
            stats = self._ref('state', state, 'm_eventStats')
            battle = self._ref('event stats', stats, 'battleStats')
            if self._number('battle stats', battle, 'm_teamBattle'):
                self._battle = self._ref('battle stats', battle, 'm_ranking')
                log.info('battle: a team battle; who carries a flag read from its ranking')
        except (NotFound, ReadError, OSError):
            pass
        return self._battle

    def _with_battle(self, state, found, indices):
        """`found` with each driver's flag and captures in a team battle (TS.BattleRankingEntry: m_carryingFlag,
        m_multiRoundCapturesOrInfiltrations, by m_playerIndex, taken as the place in the game's player list: `indices`).
        Not yet seen in TSU: the log says what was read whenever it changes, numbers only."""
        ranking = self._battle_ranking(state)
        if not ranking:
            return found
        by_index = {}
        try:
            for entry in self._items(self._ref('battle ranking', ranking, 'm_entries')):
                if not entry:
                    continue
                index = self._number('battle entry', entry, 'm_playerIndex')
                carrying = self._number('battle entry', entry, 'm_carryingFlag')
                captures = self._number('battle entry', entry, 'm_multiRoundCapturesOrInfiltrations')
                try:
                    points = self._number('battle entry', entry, 'm_points')
                except NotFound:  # the flags still count without it
                    points = None
                by_index[index] = (carrying, captures, points)
        except (NotFound, ReadError, OSError):
            return found
        said = tuple(sorted(by_index.items()))
        if said != self._battle_said:
            self._battle_said = said
            log.info(
                'battle: by player index (flag, captures): %s; the list has players at %s',
                ', '.join(
                    f'{index} ({carrying}, {captures})' for index, (carrying, captures, _points) in said
                ),
                ', '.join(str(index) for index in indices),
            )
        return [
            dataclasses.replace(
                player,
                carrying_flag=by_index[index][0] > 0,
                captures=int(by_index[index][1]),
                battle_points=None if by_index[index][2] is None else int(by_index[index][2]),
            )
            if index in by_index
            else player
            for player, index in zip(found, indices)
        ]

    def _team_score(self, state, players, clock=0):
        """The TeamScoreView of a team battle (core.teamscore): from the battle ranking's TS.BattleTeamRanking
        (m_teamWins, m_teamFlagCarrierCount: lists by team number) and TS.BattleStats (m_maxMultiroundTeamBattleWins in
        a multi-round battle, m_startedRoundsCount); None outside one or where not read. The log says it as it
        changes."""
        ranking = self._battle_ranking(state)
        teams = self._teams  # read with the players (_read_teams)
        if not ranking or teams < 2:
            return None
        try:
            team_ranking = self._ref('battle ranking', ranking, 'm_teamRanking')
            wins = self._small_numbers(self._ref('team ranking', team_ranking, 'm_teamWins'))
            carriers = self._small_numbers(self._ref('team ranking', team_ranking, 'm_teamFlagCarrierCount'))
            battle = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'battleStats')
            target = 0
            if self._number('battle stats', battle, 'm_multiRoundTeamBattle'):
                target = self._number('battle stats', battle, 'm_maxMultiroundTeamBattleWins')
            started = self._number('battle stats', battle, 'm_startedRoundsCount')
        except (NotFound, ReadError, OSError, struct.error):
            return None
        mine = next((player.team for player in players if player.local), 0)
        numbers = {player.team for player in players} - {0}
        view = team_score_view(teams, wins, carriers, target, started, mine, numbers)
        if view is not None:
            view = dataclasses.replace(view, **self._battle_clock(battle, clock))
        said = (
            None if view is None else (view.target, view.round, *((t.score, t.carriers) for t in view.teams))
        )
        if said != self._score_said:
            self._score_said = said
            if view is not None:
                log.info(
                    'team score: %s (wins, carriers by team), first to %s, round %s',
                    ', '.join(f'{line.team} ({line.score}, {line.carriers})' for line in view.teams),
                    view.target or '-',
                    view.round,
                )
        return view

    def _battle_clock(self, battle, clock):
        """{'left', 'extra'} of a TeamScoreView: TS.BattleStats' start, regular time and extra time (from the game's metadata,
        not yet compared with TSU's own clock: the log says them as they change); {} where not read."""
        try:
            start = self._number('battle stats', battle, 'm_startTime')
            regular = self._number('battle stats', battle, 'm_maxRegularTimeWithoutStartTime')
            extra = self._number('battle stats', battle, 'm_maxExtraTime')
            in_extra = bool(self._number('battle stats', battle, 'm_extraTimeStarted'))
        except (NotFound, ReadError, OSError):
            return {}
        left = battle_left(clock, start, regular, extra, in_extra)
        said = (start, regular, extra, in_extra)
        if said != self._battle_clock_said:
            self._battle_clock_said = said
            log.info(
                'battle clock: at %s: start %s, regular %s, extra %s, extra time %s; left %s (0.1 ms)',
                clock,
                start,
                regular,
                extra,
                'on' if in_extra else 'off',
                left,
            )
        return {'left': left, 'extra': in_extra}

    def _hill_view(self, state, players, clock):
        """The HillView of a King of the hill (core.hill): TS.HillStats' ranking, in TSU's order, with the settings' length
        and the logic's last move of the hill. None in any other event or where the ranking is not read; the log says who is
        on the hill as it changes, numbers only."""
        if self.arena_kind != 'hill':
            return None
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'hillStats')
            ranking = self._ref('hill stats', stats, 'm_ranking')
            by_index = dict(zip(self._player_indices, players))
            drivers = []
            entries = self._items(self._ref('hill ranking', ranking, 'm_entries'))
            for place, entry in enumerate(entries, 1):
                player = by_index.get(self._number('hill entry', entry, 'm_playerIndex')) if entry else None
                if player is None:
                    continue
                drivers.append(
                    HillDriver(
                        place,
                        player.name,
                        max(int(self._number('hill entry', entry, 'm_totalOnHillTime')), 0),
                        bool(self._number('hill entry', entry, 'm_currentlyOnHill')),
                        player.local,
                        player.team,
                    )
                )
        except (NotFound, ReadError, OSError, struct.error):
            return None
        left = moves = None
        try:
            settings = self._ref('event settings', self._ref('state', state, 'm_eventSettings'), 'hill')
            start = self._number('hill stats', stats, 'm_startTime')
            left = time_left(clock, start, self._number('hill settings', settings, 'maxHillMinutes'))
            logic = self._ref('controller', self._listener, 'm_eventLogic')
            hills = len(self._items(self._ref('hill logic', logic, 'm_hillTops')))
            changed = self._number('hill logic', logic, 'm_hillLastChangedTime')
            seconds = self._number('hill settings', settings, 'secondsPerHill')
            moves = hill_moves(clock, changed, seconds, hills, left)
        except (NotFound, ReadError, OSError, struct.error):
            pass  # the times still count
        said = tuple(driver.place for driver in drivers if driver.on_hill)
        if said != self._hill_said:
            self._hill_said = said
            log.info(
                'hill: on it, by place: %s; left %s, moves in %s (0.1 ms)',
                ', '.join(map(str, said)) or 'nobody',
                left,
                moves,
            )
        return HillView(tuple(drivers), left, moves) if drivers else None

    def _sumo_view(self, state, players, clock):
        """The SumoView of a Sumo (core.sumo): TSU keeps it in a battle's statistics, TS.BattleStats' times and ranking, in
        TSU's order. None in any other event or where the ranking is not read; the log says who is out as it changes,
        numbers only."""
        if self.arena_kind != 'sumo':
            return None
        if self._sumo_for != state:
            self._sumo_for, self._pushed_out, self._sumo_said = state, PushedOut(), None
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'battleStats')
            start = self._number('battle stats', stats, 'm_startTime')
            limit = self._number('battle stats', stats, 'm_maxRegularTimeWithoutStartTime')
            entries = []
            for index, kills, last, deaths, out in self._battle_entries(
                stats, 'm_kills', 'm_lastKillTime', 'm_deaths', 'm_permanentDeathTime'
            ):
                entries.append((index, kills, last, out if deaths > 0 else None))
        except (NotFound, ReadError, OSError, struct.error):
            return None
        by_index = dict(zip(self._player_indices, players))
        causes = self._pushed_out.update((index, last, out) for index, _kills, last, out in entries)
        drivers = tuple(
            SumoDriver(
                place,
                by_index[index].name,
                kills,
                None if out is None else max(out - start, 0),
                by_index[causes[index]].name if causes.get(index) in by_index else '',
                by_index[index].local,
                by_index[index].team,
            )
            for place, (index, kills, _last, out) in enumerate(entries, 1)
            if index in by_index
        )
        last_out = max((out for _index, _kills, _last, out in entries if out is not None), default=None)
        said = tuple((index, causes.get(index)) for index, _kills, _last, out in entries if out is not None)
        if said != self._sumo_said:
            self._sumo_said = said
            log.info(
                'sumo: %d of %d in; out, the last first (by player index, by whom): %s; start %s, limit %s, clock %s',
                len(entries) - len(said),
                len(entries),
                ', '.join(f'{index} ({cause})' for index, cause in said) or 'nobody',
                start,
                limit,
                clock,
            )
        if not drivers:
            return None
        return SumoView(
            drivers,
            sumo_time_left(clock, start, limit),
            last_out is not None and 0 <= clock - last_out < FRESH_FOR,
            playing=self._replay is None and self._watched is None,
        )

    def _battle_entries(self, stats, *names):
        """[(player index, the numbers `names`), ...] of a battle's ranking (TS.BattleStats `stats`), in TSU's order."""
        ranking = self._ref('battle ranking', self._ref('battle stats', stats, 'm_ranking'), 'm_entries')
        return [
            tuple(self._number('battle entry', entry, name) for name in ('m_playerIndex', *names))
            for entry in self._items(ranking)
            if entry
        ]

    def _health_now(self, spot):
        """The health, 0 to 1, of the car of the player at place `spot` of those read: at every read, where _slow_state's is up
        to a second old. None where not read or without damage."""
        try:
            car = self._ref('vehicle', self._vehicle_spots[spot], 'm_state')
            most = self._number('vstate', car, 'maxHitPoints')
            points = self._number('vstate', car, 'hitPoints')
        except (KeyError, NotFound, ReadError, OSError, struct.error):
            return None
        return min(max(points / most, 0.0), 1.0) if most > 0 else None

    def _deathmatch_view(self, state, players, clock):
        """The DeathmatchView of a deathmatch, with teams or without (core.deathmatch), from TS.BattleStats. None in any other
        event or where the ranking is not read; the log says the rules, and who is out as it changes, numbers only."""
        if self.arena_kind not in ('deathmatch', 'teamdeathmatch'):
            return None
        if self._deathmatch_for != state:
            self._deathmatch_for, self._deathmatch_said = state, None
            self._wrecked_by, self._last_wreck = PushedOut(), LastWreck()
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'battleStats')
            start = self._number('battle stats', stats, 'm_startTime')
            regular = self._number('battle stats', stats, 'm_maxRegularTimeWithoutStartTime')
            extra = self._number('battle stats', stats, 'm_maxExtraTime')
            in_extra = bool(self._number('battle stats', stats, 'm_extraTimeStarted'))
            respawning = bool(self._number('battle stats', stats, 'm_respawningAllowed'))
            rounds = bool(self._number('battle stats', stats, 'm_multiRoundTeamBattle'))
            started = self._number('battle stats', stats, 'm_startedRoundsCount') if rounds else 0
            entries = self._battle_entries(
                stats, 'm_kills', 'm_lastKillTime', 'm_currentRoundDeathTime', 'm_permanentDeathTime'
            )
            wins = ()
            if rounds:
                ranking = self._ref('battle stats', stats, 'm_ranking')
                team_ranking = self._ref('battle ranking', ranking, 'm_teamRanking')
                wins = tuple(
                    enumerate(self._small_numbers(self._ref('team ranking', team_ranking, 'm_teamWins')))
                )
        except (NotFound, ReadError, OSError, struct.error):
            return None
        self._wrecked_by.update(
            (index, kill, max(now, good) or None) for index, _kills, kill, now, good in entries
        )
        last = self._last_wreck.update(
            [(max(now, good), index) for index, _kills, _kill, now, good in entries], clock
        )
        spots = {index: spot for spot, index in enumerate(self._player_indices[: len(players)])}
        drivers = []
        for place, (index, kills, _kill, now, good) in enumerate(entries, 1):
            if index not in spots:
                continue
            player = players[spots[index]]
            out = good > 0 or (rounds and not respawning and now > 0)
            drivers.append(
                DeathmatchDriver(
                    place,
                    player.name,
                    kills,
                    self._health_now(spots[index]),
                    out,
                    max(good - start, 0) if good > 0 and not rounds else None,
                    player.local,
                    player.team,
                )
            )
        wreck = cause = None
        if last is not None:
            when, victim = last
            cause = self._wrecked_by.found.get((victim, when))
            if victim in spots:
                by = players[spots[cause]].name if cause in spots else ''
                wreck = Wreck(players[spots[victim]].name, by, players[spots[victim]].local)
        said = (respawning, rounds, started, regular, extra, in_extra, wins, last, cause)
        if said != self._deathmatch_said:
            self._deathmatch_said = said
            log.info(
                'deathmatch: respawning %s, rounds %s (%s started), regular %s, extra %s (%s), wins by team %s; last wreck '
                '(when, player index) %s by %s; %d of %d in at %s',
                *said,
                sum(not driver.out for driver in drivers),
                len(entries),
                clock,
            )
        if not drivers:
            return None
        left = battle_left(clock, start, regular, extra, in_extra)
        return DeathmatchView(
            tuple(drivers),
            None if left is None else -(-left // UNITS_PER_SECOND) * UNITS_PER_SECOND,
            in_extra,
            wreck,
            last is not None and 0 <= clock - last[0] < FRESH_FOR,
            respawning,
            started,
            wins,
            playing=self._replay is None and self._watched is None,
        )

    def _tag_view(self, state, players, clock):
        """The TagView of a Tag (core.tagevent), from TS.TagStats, in TSU's order. None in any other event or where the
        ranking is not read; the log says the rules, and who is it as it changes, numbers only."""
        if self.arena_kind != 'tag':
            return None
        if self._tag_for != state:
            self._tag_for, self._tag_watch, self._tag_said = state, TagWatch(), None
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'tagStats')
            start = self._number('tag stats', stats, 'm_startTime')
            limit = self._number('tag stats', stats, 'm_maxTimeWithoutStartTime')
            settings = self._ref('event settings', self._ref('state', state, 'm_eventSettings'), 'tag')
            rules = self.il.memory.u8(settings + self._offset('tag settings', settings, 'tagRules'))
            entries = [
                TagEntry(
                    self._number('tag entry', entry, 'm_playerIndex'),
                    bool(self._number('tag entry', entry, 'm_currentlyTagged')),
                    self._number('tag entry', entry, 'm_lastTaggedTime'),
                    self._number('tag entry', entry, 'm_lastUntaggedTime'),
                    self._number('tag entry', entry, 'm_taggedOthersCount'),
                )
                for entry in self._items(
                    self._ref('tag ranking', self._ref('tag stats', stats, 'm_ranking'), 'm_entries')
                )
                if entry
            ]
        except (NotFound, ReadError, OSError, struct.error):
            return None
        by_index = dict(zip(self._player_indices, players))
        index, when, cause = self._tag_watch.update(entries) or (None, 0, None)
        said = (index, cause, sum(entry.it for entry in entries))
        if said != self._tag_said:
            self._tag_said = said
            log.info(
                'tag: rules %s, player %s it last, by %s, at %s; %d of %d it; start %s, limit %s, clock %s',
                rules,
                index,
                cause,
                when,
                said[2],
                len(entries),
                start,
                limit,
                clock,
            )
        drivers = tuple(
            TagDriver(
                place,
                by_index[entry.index].name,
                entry.it,
                entry.tagged,
                seconds_it(entry, clock),
                by_index[entry.index].local,
                by_index[entry.index].team,
            )
            for place, entry in enumerate(entries, 1)
            if entry.index in by_index
        )
        if not drivers:
            return None
        return TagView(
            drivers,
            rules == SPREAD_TAG,
            sumo_time_left(clock, start, limit),
            by_index[index].name if index in by_index else '',
            by_index[cause].name if cause in by_index else '',
            index in by_index and by_index[index].local,
            index is not None and 0 <= clock - when < FRESH_FOR,
            playing=self._replay is None and self._watched is None,
        )

    def _soccer_view(self, state, players, clock, balls=()):
        """The SoccerView of a Soccer match (core.soccer): TS.SoccerStats' times and goals, each player's from its ranking,
        and the goals seen so far (GoalList). None in any other event or where they are not read; the log says each change
        of the score, numbers only."""
        if self.arena_kind != 'soccer':
            return None
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'soccerStats')
            by_index = dict(zip(self._player_indices, players))
            tallies, places = (
                {},
                {},
            )  # player index -> (name, goals, assists); team number -> its place among the teams
            for entry in self._items(
                self._ref('soccer ranking', self._ref('soccer stats', stats, 'm_ranking'), 'm_entries')
            ):
                if not entry:
                    continue
                index = self._number('soccer entry', entry, 'm_playerIndex')
                team = self._number('soccer entry', entry, 'm_team')
                if 1 <= team <= TEAMS_MOST:
                    places[team] = self._number('soccer entry', entry, 'm_eventTeamIndex')
                tallies[index] = (
                    by_index[index].name if index in by_index else '',
                    self._number('soccer entry', entry, 'm_goals'),
                    self._number('soccer entry', entry, 'm_assists'),
                )
            ranking = self._ref('soccer stats', stats, 'm_teamRanking')
            totals = self._small_numbers(self._ref('soccer teams', ranking, 'm_teamGoalsScoredTotal'))
            own_drivers = self._small_numbers(self._ref('soccer teams', ranking, 'm_teamGoalsScoredSelf'))
            start = self._number('soccer stats', stats, 'm_startTime')
            regular = self._number('soccer stats', stats, 'm_maxRegularTimeWithoutStartTime')
            extra_time = self._number('soccer stats', stats, 'm_maxExtraTime')
            extra = bool(self._number('soccer stats', stats, 'm_extraTimeStarted'))
            target = self._number('soccer stats', stats, 'm_maxGoals')
            last_goal = self._number('soccer stats', stats, 'm_lastGoalTime')
        except (NotFound, ReadError, OSError, struct.error) as error:
            if self._soccer_said != 'unread':
                self._soccer_said = 'unread'
                log.info('soccer: the score not read (%s)', error)
            return None
        # By team number where the lists are longer than the teams, as the battles' are; else by the team's place.
        numbered = len(totals) > max(self._teams, len(places))

        def by_team(values):
            found = {team: team if numbered else place for team, place in places.items()}
            return {team: int(values[at]) for team, at in found.items() if 0 <= at < len(values)}

        tally = Tally(by_team(totals), by_team(own_drivers), tallies, last_goal)
        if numbered or not places:
            scores = totals
        else:
            scores = [tally.totals.get(team, 0) for team in range(TEAMS_MOST + 1)]
        mine = next((player.team for player in players if player.local), 0)
        score = team_score_view(self._teams, scores, (), target, 0, mine, set(places))
        if score is None:
            return None
        goals = self._goal_list.update(stats, clock, start, tally, self._ball_speeds)
        said = (tuple(totals), tuple(own_drivers), len(goals), extra)
        if said != self._soccer_said:
            self._soccer_said = said
            log.info(
                'soccer: goals %s, by the own drivers %s, by %s, teams at %s; %s listed%s; start %s, regular %s, extra %s, '
                'last goal %s, clock %s',
                list(totals),
                list(own_drivers),
                'team number' if numbered else 'place',
                places,
                len(goals),
                f' (the last: scorer {"known" if goals[-1].scorer else "not known"}, own {goals[-1].own})'
                if goals
                else '',
                start,
                regular,
                f'{extra_time} (running)' if extra else extra_time,
                last_goal,
                clock,
            )
        return SoccerView(
            score.teams,
            match_left(clock, start, regular, extra_time, extra),
            extra,
            score.target,
            goals,
            fresh_goal(goals, clock, start),
            tuple((name, scored) for name, scored, _assists in tallies.values() if name and scored),
            tuple(name for name, _scored, _assists in tallies.values()),  # as the ranking lists them
            extra_fresh=self._extra_time.update(stats, clock, extra),
            play=self._soccer_play(state, players, clock, balls, (stats, start, last_goal)),
        )

    def _soccer_play(self, state, players, clock, balls, times):
        """The kickoff, a save or a clear called out now (core.soccerplay.Plays), or None; the log says each, no names.
        `times`: the match, its start and its last goal."""
        match, start, last_goal = times
        releases = ()
        if last_goal and 0 <= clock - last_goal < WAITED:  # only then asked for
            try:
                tick = UNITS_PER_SECOND // TICKS_PER_SECOND
                cars = self._items(
                    self._ref('weapons', self._ref('state', state, 'weapons'), 'm_playerWeapons')
                )
                releases = tuple(
                    (
                        self._number('player weapons', own, 'm_nextLaunchTick')
                        - self._number('player weapons', own, 'm_launchIntervalInTicks')
                    )
                    * tick
                    for own in cars
                    if own and self._number('player weapons', own, 'm_canHaveBoosters')
                )
            except (NotFound, ReadError, OSError, struct.error):
                pass  # without boosters: told by the cars
        play = self._plays.update(match, clock, start, last_goal, players, balls, self._pitch, releases)
        if play is not self._play_said:
            self._play_said = play
            if play is not None:
                log.info('soccer: %s team %s, clock %s', play.kind, play.team or '-', clock)
        return play

    def _rockets(self, state, players, followed=None):
        """The Rockets (core.rockets) of the player's car, or while spectating of the one `followed`: EventState.weapons
        (TS.Weapons) has a TS.PlayerWeapons for each player, in the players' order. None in an event without boosters and
        rockets or where they are not read; the log says each change of what is left, numbers only."""
        try:
            at = next(
                (
                    index
                    for player, index in zip(players, self._player_indices)
                    if player.local or (followed and player.name == followed)
                ),
                None,
            )
            if at is None:
                return None
            weapons = self._ref('state', state, 'weapons')
            own = self._items(self._ref('weapons', weapons, 'm_playerWeapons'))[at]
            boosts = self._number('player weapons', own, 'm_canHaveBoosters')
            shoots = self._number('player weapons', own, 'm_canHaveWeapons')
            if not (boosts or shoots):
                return None
            rules = self._ref('weapons', weapons, 'm_settings')
            kinds = [
                Load(
                    min(self._number('player weapons', own, left), UNLIMITED),
                    min(self._number('weapon rules', rules, most), UNLIMITED),
                )
                if has
                else None
                for has, left, most in (
                    (boosts, 'm_boosterAmountLeft', 'm_boostersCount'),
                    (shoots, 'm_weaponAmountLeft', 'm_missilesCount'),
                )
            ]
            tick = UNITS_PER_SECOND // TICKS_PER_SECOND
            ready_at = self._number('player weapons', own, 'm_nextLaunchTick') * tick
            loading = self._number('player weapons', own, 'm_launchIntervalInTicks') * tick
        except (NotFound, ReadError, OSError, IndexError, struct.error) as error:
            said = f'not read ({error})'
            found = None
        else:
            facts = self._facts_of(weapons, rules, own)
            found = Rockets(*kinds, ready_at, loading, facts)
            said = 'boosters {}, to shoot {} (left, of; 15 no limit), {:.1f} s a load'.format(
                *((load.left, load.most) if load else 'none' for load in kinds),
                loading / UNITS_PER_SECOND,
            )
            said += f'; {found.text}; types {facts.types}, selected {facts.selected}'
        if said != self._rockets_said:
            self._rockets_said = said
            log.info('rockets: %s', said)
        return found

    def _facts_of(self, weapons, rules, own):
        """The Facts (core.rockets) of the car whose TS.PlayerWeapons `own` is; its defaults for what is not read. The
        event's own are read every 2 seconds (seen live on 2026-12-30: demo 11 and a Soccer recording), the kind selected each
        time."""
        key = weapons, rules, own, int(time.monotonic() / 2)
        if self._rocket_facts[0] != key:
            facts = Facts()
            try:
                facts = dataclasses.replace(
                    facts,
                    damage=round(self._number('weapon rules', rules, 'missileDamage')),
                    jump=self._number('weapon rules', rules, 'boosterJump') > 0,
                    pushes=self._number('weapon rules', rules, 'boosterAcceleration') > 0,
                )
                listed = self._ref('player weapons', own, 'm_availableMissileTypes')
                facts = dataclasses.replace(facts, types=self._missile_types(listed))
            except (NotFound, ReadError, OSError, struct.error) as error:
                if str(error) != self._rocket_error:
                    self._rocket_error = str(error)
                    log.info('rockets: what they do not read (%s)', error)
            self._rocket_facts = key, facts
        facts = self._rocket_facts[1]
        if len(facts.types) < 2:
            return facts
        try:
            chosen = self._number('player weapons', own, 'm_selectedMissileTypeIndex')
        except (NotFound, ReadError, OSError, struct.error):
            return facts
        return dataclasses.replace(facts, selected=chosen)

    def _missile_types(self, listed):
        """A TS.MissileType[]: its enum lies in 4 bytes or in one (only arrays of one were seen live, which do not tell)."""
        size = self.il.memory.i32(listed + ARRAY_LENGTH)
        if not 0 < size <= 3:
            return ()
        data = self.il.memory.read(listed + ARRAY_DATA, 4 * size)
        for found in (struct.unpack(f'<{size}i', data), tuple(data[:size])):
            if set(found) <= {FRONT, REAR, BOOST}:
                return found
        return ()

    def _soccer_pitch(self, state, players=()):
        """The Pitch (core.pitch) of a Soccer match, made from the level's parts and the goal lines once an event (some
        50 to 150 ms) and kept; asked for again each second until it is there. None in any other event."""
        if self.arena_kind != 'soccer':
            return None
        try:
            level = self._ref('state', state, 'm_level')
            if self._pitch_for == (state, level) and (self._pitch is not None or not self._full):
                return self._with_teams(state, players)
            if self._pitch_for != (state, level):
                self._pitch_for, self._pitch = (state, level), None
            logic = self._ref('controller', self._listener, 'm_eventLogic')
            goals = self._goal_lines(logic)
            objects = self._ref('soccer level', level, 'm_objects')
            parts = self._pitch_parts(objects)
            self._pitch = make_pitch(parts, goals, self._playable_areas(objects))
            said = 'no goals yet'
            if self._pitch is not None:
                said = 'from {} of the level\'s parts: {} corners, {} lines, {} blocks, goals of teams {}'.format(
                    len(parts),
                    len(self._pitch.walls),
                    len(self._pitch.lines),
                    len(self._pitch.blocks),
                    ', '.join(str(goal.team) for goal in self._pitch.goals),
                )
        except (NotFound, ReadError, OSError, IndexError, struct.error) as error:
            said = f'not read ({error})'
        if said != self._pitch_said:
            self._pitch_said = said
            log.info('pitch: %s', said)
        self._goal_numbers = tuple(goal.team for goal in self._pitch.goals) if self._pitch is not None else ()
        return self._with_teams(state, players, look=True)

    def _with_teams(self, state, players, look=False):
        """The pitch with each goal its team's (core.pitch.goals_of), looked at again on full reads (or `look`): the teams may
        be there only after the level, and a player may change theirs."""
        if self._pitch is None or not (look or self._full):
            return self._pitch
        playing = {player.team for player in players if 1 <= player.team <= TEAMS_MOST}
        teams = sorted(playing)
        try:
            stats = self._ref('event stats', self._ref('state', state, 'm_eventStats'), 'soccerStats')
            ranking = self._ref('soccer stats', stats, 'm_teamRanking')
            listed = list(self._small_numbers(self._ref('soccer teams', ranking, 'm_teams')))
            listed = [team for team in dict.fromkeys(listed) if 1 <= team <= TEAMS_MOST]
            if playing and playing <= set(listed):  # also a team without a car; not numbers of another kind
                teams = listed
        except (NotFound, ReadError, OSError, struct.error):
            pass  # the cars' teams
        found = goals_of(self._goal_numbers, teams)
        if found != tuple(goal.team for goal in self._pitch.goals):
            goals = tuple(
                dataclasses.replace(goal, team=team) for goal, team in zip(self._pitch.goals, found)
            )
            self._pitch = dataclasses.replace(self._pitch, goals=goals)
        said = (self._goal_numbers, tuple(teams), found)
        if said != self._goals_said:
            self._goals_said = said
            log.info('pitch: goal list %s, teams playing %s: the goals of teams %s', *said)
        return self._pitch

    def _goal_lines(self, logic):
        """((team, (x, y, z), (x, y, z)), ...): each goal line's ends and the team that defends it (checked on 2026-12-23: its
        cars start on that side)."""
        teams = self._small_numbers(self._ref('soccer logic', logic, 'm_goalTeams'))
        found = []
        for line, team in zip(self._items(self._ref('soccer logic', logic, 'm_goalLines')), teams):
            gate = self._ref('goal line', line, 'm_properties')
            ends = [
                struct.unpack('<3f', self.il.memory.read(gate + self._offset('goal gate', gate, name), 12))
                for name in ('position1', 'position2')
            ]
            if all(math.isfinite(value) for end in ends for value in end):
                found.append((int(team), *ends))
        return tuple(found)

    def _playable_areas(self, objects):
        """The corners of the level's playable areas, ((x, z), ...) each; () where it has none."""
        try:
            areas = self._items(self._ref('level objects', objects, 'm_playableAreas'))
            return tuple(
                tuple(
                    struct.unpack(
                        '<2f',
                        self.il.memory.read(area + self._offset('playable area', area, f'm_corner{n}'), 8),
                    )
                    for n in range(1, 5)
                )
                for area in areas
                if area
            )
        except (NotFound, ReadError, OSError, struct.error):
            return ()

    def _pitch_parts(self, objects):
        """The level's parts whose size is known, as core.pitch.Parts: simple solids, painted lines, and the level's own
        meshes. TSU's ready-made models are left out: how large one is is not in the level."""
        il, memory = self.il, self.il.memory
        meshes, found = None, []
        for item in self._items(self._ref('level objects', objects, 'm_objects')):
            if not item:
                continue
            prefab = memory.u16(item + self._offset('level object', item, 'm_prefabId'))
            own = self._ref('level object', item, 'm_properties')
            try:
                shape = memory.u64(own + self._offset(f'part {il.class_name(own)}', own, 'dynamicMesh'))
            except NotFound:
                shape = 0
            name = il.class_name(shape).rsplit('.', 1)[-1] if shape else ''
            kind = (
                'box'
                if name in PITCH_BOXES
                else 'round'
                if name == 'SphereMesh'
                else 'mesh'
                if name == 'CustomMesh'
                else 'mark'
                if prefab in PITCH_MARKS
                else None
            )
            if kind is None:
                continue
            # Position, rotation and scale follow each other in every part's properties.
            place = struct.unpack(
                '<9f', memory.read(own + self._offset(f'part {il.class_name(own)}', own, 'position'), 36)
            )
            if not all(math.isfinite(value) for value in place):
                continue
            if kind != 'mesh':
                found.append(Part(kind, place, prefab))
                continue
            if meshes is None:
                meshes = self._level_meshes(objects)
            at = memory.u8(shape + self._offset('custom mesh', shape, 'customMesh')) - 1
            if 0 <= at < len(meshes) and meshes[at] is not None:
                found.append(Part(kind, place, prefab, *meshes[at]))
        return found

    def _level_meshes(self, objects):
        """The level's own meshes, (corners, triangles) each (core.pitch.Part), None for one that is empty or not read."""
        memory = self.il.memory
        try:
            own = self._ref('level objects', objects, 'm_levelMeshes')
            own = self._ref('level meshes', own, 'm_customMeshes')
            datas = self._items(self._ref('custom meshes', own, 'm_datas'))
        except (NotFound, ReadError, OSError):
            return ()

        def values(data, name, code, each):
            array = memory.u64(data + self._offset('mesh data', data, name))
            if not array:
                return ()
            count = memory.i32(array + ARRAY_LENGTH)
            if not 0 <= count <= MESH_MOST * each:
                raise NotFound('implausible mesh')
            return struct.unpack(f'<{count * each}{code}', memory.read(array + ARRAY_DATA, 4 * count * each))

        found = []
        for data in datas:
            try:
                flat = values(data, 'm_vertices', 'f', 3) if data else ()
                corners = tuple(zip(flat[::3], flat[1::3], flat[2::3]))
                triangles = (
                    values(data, 'm_triangles', 'i', 1) + values(data, 'm_triangles2', 'i', 1) if data else ()
                )
                right = corners and all(0 <= at < len(corners) for at in triangles)
                found.append((corners, triangles) if right else None)
            except (NotFound, ReadError, OSError, struct.error):
                found.append(None)
        return found

    def _balls(self, clock):
        """Each ball of a Soccer match, (x, y, z, velocity x, velocity z): the first of the dynamic objects' last states, as the
        event's recorder keeps them (a replay's recording the same), about 12 times a second. () where there are none."""
        if self._pitch is None or self.arena_kind != 'soccer':
            return ()
        memory = self.il.memory
        try:
            logic = self._ref('controller', self._listener, 'm_eventLogic')
            count = len(self._items(self._ref('soccer logic', logic, 'm_balls')))
            if self._replay is not None:
                keeper = self._ref('replay', self._replay, 'm_recording')
                states = self._ref('recording', keeper, 'm_lastQuantizedObjectStates')
            else:
                keeper = self._ref('ball keeper', self._listener, 'm_eventRecorder')
                states = self._ref('recorder', keeper, 'm_lastQuantizedObjectStates')
            found, speeds = [], []
            for state in self._items(states)[:count]:
                if not state:
                    continue
                x, y, z = struct.unpack(
                    '<3I', memory.read(state + self._offset('object state', state, 'm_positionX'), 12)
                )
                if not (x or z):
                    continue
                vx, vy, vz = struct.unpack(
                    '<3I', memory.read(state + self._offset('object state', state, 'm_velocityX'), 12)
                )
                found.append(
                    (
                        (x - QUANTIZED_ZERO) / QUANTIZED_SCALE,
                        (y - QUANTIZED_LEVEL) / QUANTIZED_SCALE,
                        (z - QUANTIZED_ZERO) / QUANTIZED_SCALE,
                        (vx - QUANTIZED_STILL) / QUANTIZED_SPEED,
                        (vz - QUANTIZED_STILL) / QUANTIZED_SPEED,
                    )
                )
                speeds.append(math.hypot(*(v - QUANTIZED_STILL for v in (vx, vy, vz))) / QUANTIZED_SPEED)
            self._ball_speeds.add(clock, speeds)
            return tuple(found)
        except (NotFound, ReadError, OSError, struct.error):
            return ()

    def _small_numbers(self, lst):
        """The numbers in a List<T> or a T[] of a simple type (bytes or ints: TSU keeps both, as its element array's
        class says)."""
        memory = self.il.memory
        if self.il.class_name(lst).endswith('[]'):
            array, size = lst, memory.i32(lst + ARRAY_LENGTH)
        else:
            array, size = struct.unpack('<Qi', memory.read(lst + LIST_ITEMS, 12))
        if not array or not 0 <= size <= 64:
            raise NotFound('implausible list')
        kind = self.il.class_name(array).rsplit('.', 1)[-1]  # 'System.Int32[]'
        code = {
            'Byte[]': 'B',
            'SByte[]': 'b',
            'Int16[]': 'h',
            'UInt16[]': 'H',
            'Int32[]': 'i',
            'UInt32[]': 'I',
        }.get(kind)
        if code is None:
            raise NotFound(f'a list of {kind}')
        width = struct.calcsize(code)
        return struct.unpack(f'<{size}{code}', memory.read(array + ARRAY_DATA, width * size)) if size else ()

    def _positions_together(self, found):
        """Every car's position read again at the end, all in one request, so that they are of the
        same moment. Read in turn with the rest of each car, a car's came up to a read's length after
        another's (33-41 ms in a race of 20 cars on Linux), varying from read to read: the proximity
        radar's cars, placed from the gap to one's own, jumped forward and back (reported by the user
        on 2026-11-20). Where the batch cannot be read, the positions read in turn stay."""
        spots = self._position_spots
        if not spots:
            return found
        try:
            data = self.il.memory.read_many([where for _place, where in spots], 12)
        except OSError:
            return found
        for (place, _where), raw in zip(spots, data):
            if raw is None:
                continue
            x, _y, z = struct.unpack('<3f', raw)
            position = _known_position(x, z)
            if position is not None:
                found[place] = dataclasses.replace(found[place], position=position)
        return found

    def _recorded_positions(self, clock):
        """{place in the game's player list: (x, z)} from the replay recorder of an
        online race the game runs as a client, which keeps no other car positions.

        TS.EventRecorder.m_lastQuantizedVehicleStates holds each car's last recorded
        state, in the order of the player list, with the position in whole numbers:
        (value - 2**20) / 1024 (checked online: cars crossing a checkpoint line were
        0.8 from it on average). Empty when the recorder does not run (its tick stands
        still for RECORDER_STALE) or has no states."""
        if self._online_controller is None and self._replay is None:
            return {}
        memory = self.il.memory
        try:
            if self._replay is not None:
                # A replay keeps them the same way, in its TS.EventRecording (seen 2026-11-12).
                recording = self._ref('replay', self._replay, 'm_recording')
                tick = memory.i32(recording + self._offset('recording', recording, 'm_currentTick'))
                states = self._ref('recording', recording, 'm_lastQuantizedVehicleStates')
            else:
                recorder = self._ref('client', self._online_controller, 'm_eventRecorder')
                tick = memory.i32(recorder + self._offset('recorder', recorder, 'm_stateTick'))
                states = self._ref('recorder', recorder, 'm_lastQuantizedVehicleStates')
            count = memory.u64(states + ARRAY_LENGTH)
            if not 0 < count <= 256:
                return {}
            elements = struct.unpack(f'<{count}Q', memory.read(states + ARRAY_DATA, 8 * count))
            first = next((e for e in elements if e), None)
            if first is None:
                return {}
            to_position = self._offset('qstate', first, 'm_positionX')
        except (NotFound, OSError):  # optional: the race reads on without it
            return {}
        if tick != self._recorder_tick:
            self._recorder_tick, self._recorder_moved = tick, clock
        elif clock - self._recorder_moved > RECORDER_STALE:
            return {}
        found = {}
        for index, (element, data) in enumerate(
            zip(elements, memory.read_many([e + to_position for e in elements], 12))
        ):
            if not element or data is None:
                continue
            x, _y, z = struct.unpack('<3I', data)
            if x or z:
                found[index] = (
                    (x - QUANTIZED_ZERO) / QUANTIZED_SCALE,
                    (z - QUANTIZED_ZERO) / QUANTIZED_SCALE,
                )
        return found

    def _kept_text(self, kept, key, read):
        """`read()`'s text, kept in `kept` for key and read again once LABEL_REFRESH seconds
        have passed (seen 2026-11-11: a clan tag changed between races, and kept for good, never
        showed; an object's address may also come back as another car in a later race)."""
        now = self._clock()
        entry = kept.get(key)
        if entry is None or now - entry[1] >= LABEL_REFRESH:
            try:
                text = read()
            except (NotFound, ReadError, OSError, UnicodeDecodeError):
                text = ''
            if len(kept) > 512:
                kept.clear()
            kept[key] = entry = (text, now)
        return entry[0]

    def _team_tag(self, profile):
        """The profile's clan tag (TS.PlayerProfile.teamTag, found in a race on 2026-11-11:
        'FTR' for [FTR]), kept a few seconds so a race read seldom asks the game for it."""
        return self._kept_text(
            self._tags,
            profile,
            lambda: self._string(self.il.memory.u64(profile + self._offset('profile', profile, 'teamTag'))),
        )

    def _car_name(self, vehicle):
        """The car's name (TS.Vehicle.m_vehicleModel.m_properties.name, found in a race on
        2026-11-11; each car has its own model object, so the name tells cars apart), kept
        a few seconds."""

        def read():
            model = self._ref('vehicle', vehicle, 'm_vehicleModel')
            properties = self._ref('model', model, 'm_properties')
            return self._string(self.il.memory.u64(properties + self._offset('carprops', properties, 'name')))

        return self._kept_text(self._cars, vehicle, read)

    def _player_state(self, player):
        il, memory = self.il, self.il.memory
        local = memory.i32(player + self._offset('player', player, 'm_localHumanIndex')) >= 0
        if self._replay is not None:
            local = player == self._followed  # in a replay "you" is the driver followed
        elif self._watched is not None:
            local = player == self._watched  # spectating: "you" is the car the camera follows
        name, flag, tag, profile, team = '', 0, '', 0, 0
        try:
            info = self._ref('player', player, 'm_playerInfo')
            profile = il.ref(info, 'm_profile')
            name = self._string(memory.u64(profile + self._offset('profile', profile, 'm_name')))
            flag = memory.i32(profile + self._offset('profile', profile, 'flag'))
            tag = self._team_tag(profile)
            if self._teams:
                team = memory.u8(info + self._offset('player info', info, 'm_team'))
                team = team if 0 < team <= TEAMS_MOST else 0  # any of TSU's ten: two teams were 1 and 7
        except NotFound:  # (a ReadError leaves the driver out of this read: _players)
            pass
        stats = self._ref('player', player, 'm_stats')
        laps_completed = memory.u16(stats + self._offset('stats', stats, 'm_lapsCompleted'))
        try:
            finished = bool(memory.u8(stats + self._offset('stats', stats, 'm_finished')))
        except NotFound:
            finished = False
        checkpoints = self._checkpoint_times(stats, laps_completed)
        in_pit, position, velocity, forward, draft_drag = False, None, None, None, None
        forward_speed = wheel_grips = wheel_layers = spawns = compound = in_box = disabled = tires_left = None
        fuel_left = None
        car = ''
        shortcut = jump_start = wrecked = False
        try:
            vehicle = self._ref('player', player, 'm_vehicle')
        except NotFound:
            vehicle = None
        if vehicle is not None:
            self._vehicle_spots[self._players_found] = vehicle
            car = self._car_name(vehicle)
            updater = None
            try:
                updater = self._ref('vehicle', vehicle, 'm_stateUpdater')
                in_pit = in_box = bool(memory.u8(updater + self._offset('updater', updater, 'inPit')))
            except (NotFound, ReadError):
                pass
            if player == self._player and self._replay is None:
                self._own_updater = updater
            # The slow state: every read for the player's own car, else once a second (FULL_READ_EVERY).
            slow = self._kept_slow.get(player)
            if self._full or local or slow is None:
                slow = self._kept_slow[player] = self._slow_state(vehicle, updater)
            (
                area,
                wrecked,
                compound,
                spawns,
                jump_start,
                wheel_grips,
                wheel_layers,
                disabled,
                tires_left,
                fuel_left,
            ) = slow
            in_pit = in_pit or area
            if updater is not None:
                velocity, forward = (
                    self._flat(updater, 'm_oldVelocity3d'),
                    self._flat(updater, 'm_oldForwardDirection'),
                )
                try:
                    draft_drag = self._number('updater', updater, 'm_draftingViscosityFactor')
                except (NotFound, ReadError):
                    pass
                forward_speed = self._wheels(updater, surfaces=False)[0]
                self._read_compounds(updater)
                try:
                    # Found 2026-11-11 (a race recorded with shortcuts taken): no limit (the
                    # largest float) normally, a speed of about 28 while TSU slows the car.
                    cap = self._number('updater', updater, 'm_shortuctMaxSpeedWithoutLimitedGas')
                    shortcut = math.isfinite(cap) and cap < SHORTCUT_NO_LIMIT
                except (NotFound, ReadError):
                    pass
            try:
                where = vehicle + self._offset('vehicle', vehicle, 'm_statsNewPosition')
                x, _y, z = struct.unpack('<3f', memory.read(where, 12))
                position = _known_position(x, z)
                # Read again with every other car's at the end (_positions_together): this player's
                # place in the list being built is how many are in it now.
                self._position_spots.append((self._players_found, where))
            except (NotFound, ReadError):
                pass
        return PlayerState(
            name,
            flag,
            laps_completed,
            tuple(checkpoints),
            finished,
            in_pit,
            local,
            position,
            velocity,
            forward,
            draft_drag=draft_drag,
            forward_speed=forward_speed,
            wheel_grips=wheel_grips,
            wheel_layers=wheel_layers,
            spawns=spawns,
            tag=tag,
            car=car,
            team=team,
            shortcut=shortcut,
            jump_start=jump_start,
            wrecked=wrecked,
            compound=compound,
            in_box=in_box,
            disabled=disabled,
            tires_left=tires_left,
            fuel_left=fuel_left,
            profile=profile,
        )

    def _read_teams(self, state):
        """Keeps in `_teams` the event's number of teams (TS.EventSettings.teams.teamCount, probed in a capture the flag replay on
        2026-12-22: 2 there, each car's EventPlayerInfo.m_team 1 or 2), read once a race and, while that fails, again at each
        full read; 0 outside a team event, where TSU keeps fewer than 2 and the cars' teams count for nothing."""
        if self._teams_for == state and (self._teams_read or not self._full):
            return
        self._teams_for, self._teams, self._teams_read = state, 0, False
        try:
            settings = self._ref('state', state, 'm_eventSettings')
            teams = self._ref('event settings', settings, 'teams')
            count = self.il.memory.u8(teams + self._offset('team settings', teams, 'teamCount'))
        except (NotFound, ReadError):
            return
        self._teams_read = True
        self._teams = count if 2 <= count <= TEAMS_MOST else 0
        log.info('teams: %s', f'{count}, in TSU\'s colours' if self._teams else f'none ({count})')

    def _read_compounds(self, updater):
        """The event's number of tire compounds (TS.EventSettings.tireWear.tireCompoundCount,
        1 to 3, found in the game's metadata on 2026-11-12) and the wear at which each is worn
        out (tire_limits, from its endurance), from a car's updater: read once an event, kept in
        self._compounds and self._tire_limits."""
        try:
            settings = self._ref('updater', updater, 'm_eventSettings')
            if settings == self._compounds_for:
                return
            self._compounds_for, self._compounds = settings, None
            self._tire_limits = tire_limits((None,) * MAX_COMPOUNDS)
            self._compound_names = ('',) * MAX_COMPOUNDS
            self._change_ticks = TIRE_CHANGE_END
            tires = self._ref('event settings', settings, 'tireWear')
            count = self._number('tire settings', tires, 'tireCompoundCount')
        except (NotFound, ReadError):
            return
        self._compounds = count if 0 < count <= MAX_COMPOUNDS else None
        endurances = []
        for name in ENDURANCE_FIELDS:
            try:
                endurances.append(self._number('tire settings', tires, name))
            except (NotFound, ReadError):
                endurances.append(None)
        self._tire_limits = tire_limits(endurances)
        self._change_ticks = self._tire_change_ticks(tires)
        log.info(
            'tires: %s compounds, endurance %s s, worn out at %s',
            count,
            ', '.join('?' if e is None else str(e) for e in endurances[: self._compounds or MAX_COMPOUNDS]),
            ', '.join(f'{w:,}' for w in self._tire_limits[: self._compounds or MAX_COMPOUNDS]),
        )
        log.info('tires: a change takes %.1f s', self._change_ticks / TICKS_PER_SECOND)
        self._compound_names = tuple(self._compound_name(tires, name) for name in COMPOUND_NAME_FIELDS)
        log.info('tires: named %s', ', '.join(n or '?' for n in self._compound_names[: self._compounds or 0]))

    def _compounds_read(self):
        """The event's compounds for the rings' letters (LapState.compounds): their names where all are read, else
        how many, or None."""
        names = self._compound_names[: self._compounds or 0]
        return names if names and all(names) else self._compounds

    def _compound_name(self, tires, field):
        """A compound's name from its TireWearSettings `tires`, or '' where not read. An enum, whatever its size:
        its lowest byte."""
        try:
            index = self.il.memory.u8(tires + self._offset('tire settings', tires, field))
        except (NotFound, ReadError):
            return ''
        return COMPOUND_NAMES[index] if index < len(COMPOUND_NAMES) else ''

    def _tire_change_ticks(self, tires):
        """The event's tire change length in ticks, from its TireWearSettings `tires` (TIRE_CHANGE_FIELDS);
        TIRE_CHANGE_END where not read."""
        for name, ticks_each in TIRE_CHANGE_FIELDS:
            try:
                value = self._number('tire settings', tires, name)
            except (NotFound, ReadError):
                continue
            ticks = round(value * ticks_each)
            if 0 < ticks <= MAX_CHANGE_TICKS:
                return ticks
        return TIRE_CHANGE_END

    def _slow_state(self, vehicle, updater):
        """(in the pit area, wrecked, tire compound, respawns, jump start, wheel grips, wheel
        layers, disabled flags, tires left, fuel left) of a car: what changes slowly, read once a second for
        the other cars."""
        memory = self.il.memory
        area = wrecked = jump_start = False
        compound = spawns = grips = layers = disabled = tires_left = fuel_left = None
        try:
            # The whole pit area, from its entrance to its exit, not only the pit box.
            state = self._ref('vehicle', vehicle, 'm_state')
            area = bool(memory.u8(state + self._offset('vstate', state, 'inPitArea')))
            try:
                # Without damage the hit points stay at the most: never wrecked.
                most = self._number('vstate', state, 'maxHitPoints')
                wrecked = most > 0 and self._number('vstate', state, 'hitPoints') <= 0
            except (NotFound, ReadError):
                pass
            try:
                value = self._number('vstate', state, 'tireCompoundAndChangeTicks')
                compound = value & COMPOUND_MASK
                tires_left = self._tires_left(state, updater, compound, value >> COMPOUND_BITS)
            except (NotFound, ReadError):
                pass
            try:
                fuel_left = self._fuel_left(state, updater)
            except (NotFound, ReadError):
                pass
            spawns = self._number('vstate', state, 'spawnCount')
            # Seen 2026-11-11 for half a second on the player's car at a start.
            jump_start = bool(memory.u8(state + self._offset('vstate', state, 'startPenaltyOn')))
            try:
                # TS.DisabledFlags (DISABLED_RETIRED, DISABLED_DISQUALIFIED ...), found in the game's
                # metadata on 2026-11-20: why the car is out, as TSU has it. One byte: its flags end at 64.
                disabled = memory.u8(state + self._offset('vstate', state, 'disabled'))
            except (NotFound, ReadError):
                pass
        except (NotFound, ReadError):
            pass
        if updater is not None:
            grips, layers = self._wheels(updater)[1:]
        return area, wrecked, compound, spawns, jump_start, grips, layers, disabled, tires_left, fuel_left

    def _fuel_left(self, state, updater):
        """How much fuel a car has left, 0 to 1: its VehicleState.fuelConsumption against the event's tank
        (CarStateUpdater.m_fuelSettings' maxFuelConsumptionInEvent), as the player's own Fuel. None where the
        event has no fuel (m_fuelEnabled) or it is not read."""
        memory = self.il.memory
        if updater is None or not memory.u8(updater + self._offset('updater', updater, 'm_fuelEnabled')):
            return None
        settings = self._ref('updater', updater, 'm_fuelSettings')
        tank = memory.i32(settings + self._offset('fuel', settings, 'maxFuelConsumptionInEvent'))
        if tank <= 0:
            return None
        used = memory.i32(state + self._offset('vstate', state, 'fuelConsumption'))
        return min(max(1 - used / tank, 0.0), 1.0)

    def _tires_left(self, state, updater, compound, ticks):
        """How much of its tires a car has left, 0 to 1: its VehicleState.tireWear against its compound's
        limit (tire_limits), as the player's own Tires; a tire change under way counts as done so far, as
        the game holds the wear until it ends (CarState.tire_wear_shown). None where the event has no tire
        wear (its CarStateUpdater.m_tireWearEnabled) or it is not read."""
        if updater is None or not self.il.memory.u8(
            updater + self._offset('updater', updater, 'm_tireWearEnabled')
        ):
            return None
        wear = self.il.memory.i32(state + self._offset('vstate', state, 'tireWear'))
        change = change_share(ticks, self._change_ticks)
        most = self._tire_limits[compound if compound < len(self._tire_limits) else 0]
        return min(max(1 - wear * (1 - change) / most, 0.0), 1.0) if most else None

    def _wheels(self, updater, surfaces=True):
        """(speed along the car, the grip under each of its four wheels, those surfaces'
        layers) from a car's TS.CarStateUpdater, for the yellow flags; None for what is
        missing. Each wheel's surface is a TS.TSMaterialProperties shared by every car on it,
        so its grip and layer are read once (seen 2026-11-11: 1.0 on tarmac, 0.93 or 0.8 on
        kerbs, 0.9 on plastic, 0.5 on grass, 0 for a wheel in the air), and also come through
        for other cars online. The layers are None where one could not be read."""
        speed = grips = layers = None
        try:
            speed = self._number('updater', updater, 'm_forwardSpeed')
        except (NotFound, ReadError):
            pass
        if not surfaces:
            return speed, None, None
        try:
            wheels = self._ref('updater', updater, 'wheels')
            found = []
            for name in WHEEL_SURFACES:
                material = self.il.memory.u64(wheels + self._offset('wheels', wheels, name))
                if not material:
                    found.append((0.0, None))  # nothing under it
                    continue
                surface = self._grips.get(material)
                if surface is None:
                    grip = float(self._number('material', material, 'grip'))
                    try:
                        layer = int(self._number('material', material, 'm_layer'))
                    except (NotFound, ReadError):
                        layer = None
                    surface = self._grips[material] = (grip, layer)
                found.append(surface)
            grips = tuple(grip for grip, _layer in found)
            if all(layer is not None or grip == 0.0 for grip, layer in found):
                layers = tuple(layer for _grip, layer in found)
        except (NotFound, ReadError):
            pass
        return speed, grips, layers

    def _flat(self, obj, name):
        """A Vector3 field of a CarStateUpdater as (x, z), or None where it is missing."""
        try:
            x, _y, z = struct.unpack('<3f', self.il.memory.read(obj + self._offset('updater', obj, name), 12))
        except (NotFound, ReadError):
            return None
        return (x, z) if math.isfinite(x) and math.isfinite(z) else None

    def _number(self, role, obj, name):
        """A simple field read by the type the game gives it (int, float, ...)."""
        key = (role, name)
        if key not in self._types:
            found = {
                n: (offset, code)
                for n, offset, static, code in self.il.field_list(self.il.memory.u64(obj))
                if not static
            }
            if name not in found or found[name][1] not in SIMPLE_TYPES:
                raise NotFound(f'no simple field {name}')
            self._types[key] = found[name]
        offset, code = self._types[key]
        fmt = SIMPLE_TYPES[code][1]
        return struct.unpack(fmt, self.il.memory.read(obj + offset, struct.calcsize(fmt)))[0]

    def _pedals(self, updater):
        """(throttle, brake), 0 to 1, from TS.CarControls (CarStateUpdater.m_controls):
        `gas` and `brake` where they are fractions, else the whole thirds TSU also keeps."""
        try:
            controls = self._ref('updater', updater, 'm_controls')
            values = []
            for name in ('gas', 'brake'):
                value = self._number('controls', controls, name)
                if isinstance(value, float):
                    values.append(min(max(value, 0.0), 1.0))
                else:
                    values.append(
                        min(max(self._number('controls', controls, f'{name}InThirds') / 3, 0.0), 1.0)
                    )
            return tuple(values)
        except (NotFound, ReadError):
            return None, None  # optional: the rest of the race reads on without it

    def _read_gates(self, player):
        """The track's checkpoint lines, in a few batched reads (120 checkpoints, each
        with its properties object). Also keeps which checkpoints are sector lines
        (`_sector_lines`): a track's maker can make any of them one."""
        il, memory = self.il, self.il.memory
        track = il.ref(self._ref('player', player, 'm_statsUpdater'), 'm_checkpoints')
        checkpoints = [c for c in il.list_items(il.ref(track, 'm_checkpoints')) if c]
        if not checkpoints:
            return ()
        to_properties = self._offset('checkpoint', checkpoints[0], 'm_properties')
        properties = []
        for data in memory.read_many([c + to_properties for c in checkpoints], 8):
            if data is None:
                raise NotFound('checkpoint not readable')
            properties.append(struct.unpack('<Q', data)[0])
        one = self._offset('properties', properties[0], 'position1')
        two = self._offset('properties', properties[0], 'position2')
        gates = []
        ends = zip(
            memory.read_many([p + one for p in properties], 12),
            memory.read_many([p + two for p in properties], 12),
        )
        for first, second in ends:
            if first is None or second is None:
                raise NotFound('checkpoint line not readable')
            x1, _, z1 = struct.unpack('<3f', first)
            x2, _, z2 = struct.unpack('<3f', second)
            gates.append(((x1, z1), (x2, z2)))
        self._sector_lines = self._read_sector_lines(properties)
        return tuple(gates)

    def _read_sector_lines(self, properties):
        """The checkpoints whose `type` (TS.CheckpointType, one byte) is Sector; () where
        the game has no such field or it cannot be read: the bars then split the lap evenly."""
        memory = self.il.memory
        try:
            to_type = self._offset('properties', properties[0], 'type')
        except NotFound:
            return ()
        lines = []
        for number, data in enumerate(memory.read_many([p + to_type for p in properties], 1)):
            if data is None:
                return ()
            if data[0] == CHECKPOINT_SECTOR:
                lines.append(number)
        return tuple(lines)

    def _position_and_gates(self, player):
        """The car's (x, z) and the track's checkpoint lines, for the live delta; (None,
        ()) where the game does not have them."""
        memory = self.il.memory
        try:
            vehicle = self._ref('player', player, 'm_vehicle')
            x, _y, z = struct.unpack(
                '<3f', memory.read(vehicle + self._offset('vehicle', vehicle, 'm_statsNewPosition'), 12)
            )
            if self._gates is None:
                self._gates = self._read_gates(player)
            return _known_position(x, z), self._gates
        except NotFound:
            return None, ()


@dataclass(frozen=True)
class DraftSettings:
    """An event's drafting (TS.DraftingSettings): the most it takes off the air
    resistance and the downforce (0 to 1), and how far behind and how far off a car's
    line (degrees) the slipstream reaches (None where not read)."""

    speed_effect: float
    downforce: float
    reach: float | None = None
    angle: float | None = None


ANCHOR_WEIGHT = 0.4  # how much a checkpoint line's anchor moves to the newest crossing


def _on_segment(gate, point):
    """The point of a checkpoint line piece nearest to `point`."""
    (x1, z1), (x2, z2) = gate
    dx, dz = x2 - x1, z2 - z1
    length = dx * dx + dz * dz
    along = 0.0 if not length else min(max(((point[0] - x1) * dx + (point[1] - z1) * dz) / length, 0.0), 1.0)
    return (x1 + along * dx, z1 + along * dz)


class DeadReckoning:
    """Positions for cars whose position the game does not keep (online, when the game
    is a client and the race is not recorded: it stays at (0, 0)), worked out for the
    live delta and gaps. Each car starts at the checkpoint line it passed last, at the
    moment it passed it (its checkpoint time), and moves on by its velocity (which the
    game does keep) until the next line starts it again: about a second, so it cannot
    drift far. Where across the track it is stays unsure, so the radar does not use
    these.

    Where on the line: a car followed from its last line goes on from where its
    worked-out position meets the new line (the line's nearest point). That removes
    the error across the line's direction at every line, and the error along a line
    shrinks in every bend (the next line points another way), so a car's place settles
    onto the road within about a lap, even where the lines are long and set off to one
    side (on some tracks their middles lie far off the road). Once a car has been
    followed for a whole lap, each of its crossings also moves the line's anchor towards
    it (recent ones count most); a car seen for the
    first time, or after missing lines, starts at the anchor, which is the line's middle
    until cars have crossed it."""

    def __init__(self):
        self.cars = {}  # name -> (checkpoints passed, (x, z), race clock, lines followed in a row)
        self.anchors = {}  # line index -> (x, z): where cars cross it, recent crossings counting most

    def anchor(self, gates, index):
        """Where cars cross checkpoint line `index` (0 to len(gates) - 1)."""
        known = self.anchors.get(index)
        if known is not None:
            return known
        (x1, z1), (x2, z2) = gates[index]
        return ((x1 + x2) / 2, (z1 + z2) / 2)

    def _learn(self, gates, index, point, settled):
        """Where a car followed from its last line meets line `index`. A car followed
        for a whole lap (`settled`) has settled onto the road: the line's anchor moves
        towards where it crosses."""
        crossed = _on_segment(gates[index], point)
        if not settled:
            return crossed
        known = self.anchors.get(index)
        if known is None:
            self.anchors[index] = crossed
        else:
            ax, az = known
            self.anchors[index] = (
                ax + (crossed[0] - ax) * ANCHOR_WEIGHT,
                az + (crossed[1] - az) * ANCHOR_WEIGHT,
            )
        return crossed

    def position(self, player, gates, clock):
        passed = player.passed
        if player.velocity is None or not gates or not passed or passed[-1] == NO_CHECKPOINT:
            return None
        vx, vz = player.velocity
        count = len(passed)
        known = self.cars.get(player.name)
        followed = known[3] if known is not None else 0
        if known is not None and known[0] == count and clock >= known[2]:
            _count, (x, z), since, _followed = known
        else:
            index = (count - 1) % len(gates)
            if known is not None and known[0] == count - 1:
                # Followed from its last line to this one: it goes on from where its
                # worked-out place meets the line (which keeps where across the road it
                # is), and that teaches the line's anchor.
                _count, (x, z), since, _followed = known
                seconds = (passed[-1] - since) / UNITS_PER_SECOND
                followed += 1
                x, z = self._learn(gates, index, (x + vx * seconds, z + vz * seconds), followed > len(gates))
            else:
                x, z = self.anchor(gates, index)  # new, or lines missed: where cars cross
                followed = 0
            since = passed[-1]
        seconds = max(clock - since, 0) / UNITS_PER_SECOND
        x, z = x + vx * seconds, z + vz * seconds
        self.cars[player.name] = (count, (x, z), clock, followed)
        return (x, z)

    def fill(self, players, gates, clock):
        """`players` with a worked-out position where the game gave none."""
        filled = []
        for player in players:
            if player.position is None:
                worked_out = self.position(player, gates, clock)
                if worked_out is not None:
                    player = dataclasses.replace(player, position=worked_out, estimated=True)
            filled.append(player)
        return tuple(filled)


class PitStops:
    """Two timers for each car in the pits: from pit entry to pit exit, and how long it
    stood still in a pit box (PlayerState.in_box), both live and kept for PIT_TIME_SHOWN after
    the exit. A car standing still anywhere in the pit area for over PIT_IDLE_AFTER shows
    neither for the rest of that visit: its driver is away or out. Timed with the race clock
    from the pit area and the velocity, which every car has, online too."""

    def __init__(self):
        # name: [race clock at entry, seconds stood in a box, race clock when it stopped there or None,
        # race clock since when it stands anywhere or None, whether it stood too long (PIT_IDLE_AFTER)]
        self._visits = {}
        self._kept = {}  # name: (seconds in the pits, seconds stood, race clock when to stop showing them)

    def update(self, players, clock):
        """`players` with the pit timers set on those to show them. Call once per read."""
        return tuple(self._updated(player, clock) for player in players)

    def _updated(self, player, clock):
        name = player.name
        visit = self._visits.get(name)
        if player.in_pit:
            self._kept.pop(name, None)
            if visit is None:
                visit = self._visits[name] = [clock, 0.0, None, None, False]
            self._stand(visit, player, clock)
            if visit[4]:
                return player  # stood too long: plain PIT for the rest of the visit
            seconds, stood = (clock - visit[0]) / UNITS_PER_SECOND, _stood(visit, clock)
            return dataclasses.replace(player, pit_seconds=seconds, pit_stopped=stood)
        if visit is not None:
            del self._visits[name]
            seconds, stood = (clock - visit[0]) / UNITS_PER_SECOND, _stood(visit, clock)
            if not visit[4]:
                self._kept[name] = (seconds, stood, clock + PIT_TIME_SHOWN * UNITS_PER_SECOND)
        kept = self._kept.get(name)
        if kept is None:
            return player
        if clock >= kept[2]:
            del self._kept[name]
            return player
        return dataclasses.replace(player, pit_seconds=kept[0], pit_stopped=kept[1])

    @staticmethod
    def _stand(visit, player, clock):
        """Note in `visit` whether the car stands now in a pit box: standing elsewhere in the
        pit area, where TSU services nothing, is no stop (reported by the user on 2026-11-13: a
        car stopped in the pit lane outside a box had its stop timed). Without a velocity it
        goes on as it was; where the box is not known, standing anywhere in the area counts."""
        if player.velocity is None:
            return
        still = math.hypot(*player.velocity) < PIT_STOPPED_SPEED
        if still and visit[3] is None:
            visit[3] = clock
        elif not still:
            visit[3] = None
        if visit[3] is not None and (clock - visit[3]) / UNITS_PER_SECOND > PIT_IDLE_AFTER:
            visit[4] = True  # away or out: no timers for the rest of this visit
        standing = still and player.in_box is not False
        if standing and visit[2] is None:
            visit[2] = clock
        elif not standing and visit[2] is not None:
            visit[1], visit[2] = _stood(visit, clock), None


def _stood(visit, clock):
    """The seconds a car in the pits has stood still so far."""
    return visit[1] + ((clock - visit[2]) / UNITS_PER_SECOND if visit[2] is not None else 0.0)


def _known_position(x, z):
    """(x, z), or None where the game does not keep it: in online races the position
    field stays at (0, 0), and the HUD then works without it."""
    if not (math.isfinite(x) and math.isfinite(z)) or (x == 0.0 and z == 0.0):
        return None
    return (x, z)


def format_time(units):
    """'1:24.095' for a time in 0.1 ms steps; '-' for None."""
    if units is None:
        return '-'
    sign, units = ('-' if units < 0 else ''), abs(units)
    minutes, rest = divmod(units, 60 * UNITS_PER_SECOND)
    return f'{sign}{minutes}:{rest / UNITS_PER_SECOND:06.3f}'


def format_delta(units, places=3):
    """'-0.412' ahead, '+1.230' behind, '0.000' when too small to show; with `places` 2,
    '-0.41', '+1.23' and '0.00'."""
    if abs(units) * 10**places < UNITS_PER_SECOND / 2:
        return f'{0:.{places}f}'
    return f'{"-" if units < 0 else "+"}{abs(units) / UNITS_PER_SECOND:.{places}f}'


DELTA_BAR_FULL = 1.0  # seconds of delta that fill the bar to its end
# The colour turns once the delta is this many seconds the other way from the best it reached in
# its colour (the lowest while green, the highest while red), however slowly it got there: a turn
# that needed 0.05 s a second kept a slow loss green until a big jump (the user, 2026-11-14).
DELTA_SWITCH = 0.05
DELTA_SWITCH_HOLD = 0.25  # seconds it has to stay past DELTA_SWITCH before it does: no flicker
DELTA_COLOUR_EASE = 0.15  # the fade between green and red: most of the way in about 0.4 s
# The fill glides towards the delta instead of jumping at each read (asked for by the user on
# 2026-11-11): most of the way in about 0.2 s, trailing a steady change by under 0.1 s.
DELTA_FILL_EASE = 0.08
# The bar's number eases too (asked for by the user on 2026-11-12: it jumped at each read, more
# so in replays): most of the way in about 0.3 s, so a jumpy delta reads calmly.
DELTA_TEXT_EASE = 0.1


@dataclass(frozen=True)
class DeltaBarView:
    """The delta bar: the live delta to the best lap as a bar from the middle."""

    fill: float  # -1 to 1: how far it reaches, right when ahead of the best lap, left when behind
    trend: float  # -1 gaining (green) to 1 losing (red); in between only while fading over
    text: str  # the delta, as the delta section shows it


class DeltaBar:
    """Follows the live delta through a lap to give the delta bar (a DeltaBarView), or None
    without a delta. The colour is green while gaining and red while losing, and keeps its
    colour while steady: it turns only once the delta has gone DELTA_SWITCH the other way from
    the best it reached in its colour, and stayed there for DELTA_SWITCH_HOLD, then fades over
    (asked for by the user on 2026-11-11: white while steady hid the text and showed more than
    the colours; on 2026-11-14 a slow loss stayed green). A new lap
    starts afresh, green when ahead and red when behind: the delta jumps there, which is not
    the driver gaining or losing."""

    def __init__(self):
        self._lap = self._clock = self._view = None
        self._against_lap = None  # the lap compared with at the last look
        self._extreme = None  # the best delta in this colour: the lowest while green, highest while red
        self._side = None  # -1 green, 1 red: the colour the bar goes towards
        self._against = None  # the race clock since when the delta has been DELTA_SWITCH the other way
        self._trend = 0.0  # the colour shown, easing towards the side
        self._fill = None  # the fill shown, gliding towards the delta
        self._shown = None  # the number shown (0.1 ms), gliding towards the delta

    def update(self, state, against=None):
        """The view for the race `state`; at most once a read does it work anything out. `against`: the lap to compare with
        (LapState.delta_to), None the best of this race."""
        if state.clock == self._clock and state.laps_completed == self._lap and against == self._against_lap:
            return self._view
        delta = state.delta_to(against) if against else state.delta_to_best
        if state.laps_completed != self._lap or delta is None or against != self._against_lap:
            self._side = self._extreme = self._against = self._fill = self._shown = None
        self._against_lap = against
        last_clock = self._clock if self._side is not None else None
        self._lap, self._clock, self._view = state.laps_completed, state.clock, None
        if delta is None:
            return None
        if self._side is None:
            self._side = 1 if delta > 0 else -1
            self._trend = float(self._side)
            self._extreme = delta
        # Green (-1) keeps the lowest delta, red (1) the highest: losing raises the delta.
        self._extreme = min(self._extreme, delta) if self._side < 0 else max(self._extreme, delta)
        if (delta - self._extreme) * -self._side >= DELTA_SWITCH * UNITS_PER_SECOND:  # gone the other way
            if self._against is None:
                self._against = state.clock
            if state.clock - self._against >= DELTA_SWITCH_HOLD * UNITS_PER_SECOND:
                self._side, self._extreme, self._against = -self._side, delta, None
        else:
            self._against = None
        seconds = delta / UNITS_PER_SECOND
        target = min(max(-seconds / DELTA_BAR_FULL, -1.0), 1.0)  # ahead (improving) to the right
        if last_clock is not None and state.clock > last_clock and self._fill is not None:
            # Eased, so that a turn fades over and the fill glides rather than jumps.
            elapsed = (state.clock - last_clock) / UNITS_PER_SECOND
            self._trend += (self._side - self._trend) * (1 - math.exp(-elapsed / DELTA_COLOUR_EASE))
            self._fill += (target - self._fill) * (1 - math.exp(-elapsed / DELTA_FILL_EASE))
            self._shown += (delta - self._shown) * (1 - math.exp(-elapsed / DELTA_TEXT_EASE))
        else:
            self._fill, self._shown = target, delta  # a lap's start: where the delta is, at once
        self._view = DeltaBarView(
            self._fill,
            self._trend,
            format_delta(round(self._shown), DELTA_PLACES).replace('-', '\u2212'),
        )
        return self._view


def format_tenths(units):
    """'0:36.5' for a running time: tenths, cut off rather than rounded, so it never
    shows a value the clock has not reached yet."""
    if units is None:
        return '-:--.-'
    tenths = max(0, units) // 1000
    minutes, tenths = divmod(tenths, 600)
    return f'{minutes}:{tenths // 10:02d}.{tenths % 10}'


@dataclass(frozen=True)
class Snapshot:
    """The latest result of the live reader."""

    status: str = WAITING_FOR_GAME
    state: LapState | None = None
    running: bool = False  # the race clock moved since the read before
    read_at: float = 0.0  # time.monotonic() of the read
    detail: str = ''  # why it is waiting, for the log
    moved_at: float = 0.0  # time.monotonic() when the race clock last moved


def current_lap_now(snapshot, now):
    """The current lap at monotonic time `now`: the last read value, run on by the time
    since the read while the race clock is moving (reads come a few times a second, the
    HUD draws ten)."""
    current = snapshot.state.current_lap
    if current is None or not snapshot.running:
        return current
    ahead = min(max(now - snapshot.read_at, 0.0), MAX_EXTRAPOLATION)
    return current + int(ahead * UNITS_PER_SECOND)


def clock_now(snapshot, now):
    """The race clock at monotonic time `now`, run on like current_lap_now."""
    clock = snapshot.state.clock
    if not snapshot.running:
        return clock
    return clock + int(min(max(now - snapshot.read_at, 0.0), MAX_EXTRAPOLATION) * UNITS_PER_SECOND)


STILL_SECONDS = 2.0  # a race clock standing this long: not on the grid (lobby, pause)


def on_grid(snapshot, now=None):
    """Whether the cars stand on the grid or race: the race exists and its clock runs
    (it starts when the grid is set, before the lights). Not in the menus, while a race
    loads, or in the lobby, where a finished race may linger with its clock standing.
    `now` (time.monotonic()) checks that the clock moved lately; without it, only that
    it has started."""
    if snapshot.status != RACING or snapshot.state is None or snapshot.state.clock <= 0:
        return False
    if snapshot.state.paused:
        return True  # a replay paused: the HUD stays (asked for by the user on 2026-11-12)
    return now is None or now - snapshot.moved_at < STILL_SECONDS


class StandingsRoom:
    """Room in the Standings for its two optional columns, the clan tag (or class code) and the
    overall place, only where the event in view has something for them (reported by the user on
    2026-12-04: without clan tags the box was wider than its last column, as if broken). It keeps
    facts about the drivers (standings_facts), not the rows on the screen, so every view (the
    narrow one and the full one) knows them at once and a switch fits in one step.

    Within an event the facts only grow: a tagged driver who joins widens the box once, to the
    right, and it stays so when they leave, so it never goes back and forth; the next event
    starts afresh once its drivers are read. The other columns keep room for their widest text
    whatever the rows hold, so a name, a lap time or a pit stop moves nothing."""

    def __init__(self):
        self.facts = frozenset()
        self.stale = False  # a new event whose drivers are not read yet

    def reset(self):
        """A new event: its first drivers set the facts afresh (fewer too). Until they come the box
        keeps its width, so it does not shrink for an empty list and grow back."""
        self.stale = True

    def seen(self, facts, made_up=False):
        """Note `facts` (standings_facts of the drivers now; None where there are none); True when
        the facts changed. `made_up`: they are move mode's preview race's, taken as they are but not kept
        once a real read comes (reported by the user on 2026-12-08: the preview's classes left the room for
        the overall place in an AI race without classes, the box wider than its panel)."""
        if facts is None:
            return False
        if self.stale or made_up:
            self.stale = made_up
            changed, self.facts = facts != self.facts, facts
            return changed
        if facts <= self.facts:
            return False
        self.facts = self.facts | facts
        return True

    def used(self, columns, clan_tags=True, classes=True):
        """The optional columns ('tag', 'overall', 'fuel') a view showing `columns` needs room for, as
        lap_times_rows fills them: the overall place in a race with classes; the tag column with a
        driver in a class and the Class code column, or a driver of no class with a clan tag and
        the clan tags shown; the fuel bars with the Fuel column in an event with fuel. `classes`: the option; off, only a
        team event's teams divide the list."""
        used = set()
        grouped = classes or 'teams' in self.facts
        if 'classes' in self.facts and grouped and 'overall' in columns:
            used.add('overall')
        if ('classed' in self.facts and classes and 'class' in columns) or (
            'tagged' in self.facts and clan_tags
        ):
            used.add('tag')
        if 'fuel' in self.facts and 'fuel' in columns:
            used.add('fuel')
        if 'session' in self.facts and 'points' in columns:
            used.add('points')
        if {
            'session',
            'standing',
        } & self.facts and SESSION_PLACE in columns:  # 'standing': the preview's alone
            used.add('standing')
        if 'event' in self.facts and has_event_columns(columns):
            used.add('event')  # a box from before they came is fitted to them (app.fit_standings_room)
        if 'health' in self.facts and EVENT in columns and has_event_columns(columns):
            used.add('health')
        if 'grid' in self.facts and 'moved' in columns:
            used.add('moved')
        if 'hotlap' in self.facts and 'sectors' in columns:
            used.add('sectors')
        return frozenset(used)


def standings_facts(
    players, order, class_tags=(), session=None, top_down=(), grid_places=None, hotlap_sectors=None
):
    """What the Standings' optional columns need to know of the drivers shown (StandingsRoom):
    'classes' in a race with classes, 'classed' with a driver shown in a class, 'tagged' with a
    driver shown of no class (or in a team) who has a clan tag, 'teams' in a team event, 'fuel' with a driver shown whose fuel is read, 'grid' where
    the places on the grid are known (`grid_places`), 'hotlap' where `hotlap_sectors` has the drivers' sectors. Whatever the
    columns shown, so each view can tell from them."""
    order = list(ranked(players) if order is None else order)
    classes = car_classes(order, class_tags)
    facts = {'classes'} if classes else set()
    if grid_places is not None and grid_places.places(class_tags):
        facts.add('grid')
    if hotlap_sectors is not None and hotlap_sectors.colours:
        facts.add('hotlap')
    if worth_showing(session):
        facts.add('session')  # a session of several events: the Points column gets room
    if classes:
        order, _places = by_class(order, classes, top_down)
    for _position, player in shown_players(players, MAX_LAP_TIME_ROWS, order):
        if getattr(player, 'fuel_left', None) is not None:
            facts.add('fuel')
        counts = event_counts(player)
        if counts is not None:
            facts.add('event')
            if counts.health is not None:
                facts.add('health')  # a deathmatch: its third event column gets room
        group = classes.get(id(player))
        if group in TEAM_TAGS:  # a team event: its clan tag shows, in the team's colour (_tag_column)
            facts.add('teams')
        elif group is not None and group != OTHER_CLASS:
            facts.add('classed')
            continue
        if (player.tag or '').strip():
            facts.add('tagged')
    return frozenset(facts)


class RaceStarts:
    """Tells once when a race the player drives begins: the grid is set and its clock starts
    (on_grid turns on), not in a replay nor while spectating. Move mode then ends by itself
    (asked for by the user on 2026-11-13: a click elsewhere no longer ends it, so a forgotten
    move mode would last into the race). A race already running when TurboHUD starts, or
    when move mode begins, is no start."""

    def __init__(self):
        self._driving = None  # whether the player drove a race at the look before; None: no look yet

    def started(self, snapshot, now):
        state = snapshot.state
        driving = on_grid(snapshot, now) and not state.spectating and not state.replay
        began = driving and self._driving is False
        self._driving = driving
        return began


def is_rally(players):
    """Whether the race is a rally: at least half of its drivers wear the clan tag of a rally class (class_registry's
    Rally & Off-Road: WRC, R5, RX1 ...). TSU has no such mode (the user, 2026-12-23: by the class tags, else the player
    loads the layout by hand), and the track says nothing: from A to B, or a stage of several laps."""
    wearing = sum(class_tag(player.tag or '') in RALLY_TAGS for player in players)
    return wearing > 0 and wearing * 2 >= len(players)


def event_mode(state, rallies=True):
    """The kind of event `state` (a LapState) is, as the presets by mode know it (settings.EVENT_MODES): its arena mode
    ('ctf', 'sumo' ...: LapState.arena; 'arena' for one not told apart), else 'hotlapping' (how qualifying is run),
    'teamrace' (a race whose teams TSU sets: two teams or more among the cars), 'rally' (is_rally, on any track; not told
    without `rallies`), 'specialevent' (a track from A to B), or 'race'. Watched
    (a replay, or spectating), with settings.WATCHING after it ('ctf/watch'): since 2026-12-22 a recording is no kind
    of its own (the user: "CTF loads CTF")."""
    if state.arena or not state.on_a_track:
        kind = state.arena or 'arena'
    elif state.hotlapping:
        kind = 'hotlapping'
    elif len({getattr(player, 'team', 0) for player in state.players} - {0}) >= 2:
        kind = 'teamrace'
    elif rallies and is_rally(state.players):
        kind = 'rally'
    elif state.special_stage:
        kind = 'specialevent'
    else:
        kind = 'race'
    return kind + WATCHED_KIND if state.replay or state.spectating else kind


RALLY_SETTLE = (
    10.0  # seconds from an event's start within which its drivers' tags may make it a rally, or not
)


class EventModes:
    """Tells once when an event begins whose mode (event_mode) differs from the last one told:
    the preset for it then loads (asked for by players on 2026-11-15). So a section moved during
    an event stays through the next ones of the same mode, and a replay that was rewound (TSU
    rebuilds it for a moment) does not count as a new one. An event already running when TurboHUD
    starts counts. A mode read late (an arena's, after the first look) is told when it is known. Whether it is a rally hangs on
    who is in it, so that is settled RALLY_SETTLE seconds after it began: drivers who come and go later move no layout
    in the middle of a race."""

    def __init__(self):
        self._told = None  # the mode told last
        self._event = None  # the event in view (its mode without rallies, its track), and when it began
        self._since = 0.0

    def reset(self):
        """A new session: its first event is told whatever its mode."""
        self._told = self._event = None

    def began(self, snapshot, now):
        """The new event's mode, or None."""
        if not on_grid(snapshot, now):
            self._event = None
            return None
        event = (event_mode(snapshot.state, rallies=False), snapshot.state.track)
        if event != self._event:
            self._event, self._since = event, now
        elif now - self._since > RALLY_SETTLE:
            return None
        mode = event_mode(snapshot.state)
        if mode == self._told:
            return None
        self._told = mode
        return mode


SESSION_GAP = 5.0  # seconds with no session in TSU (its menu) before a session counts as over
# Kinds of event the player only watches, whose Load by itself choice always wins over one loaded by hand (the user,
# 2026-12-07: "it should always use the Recording layout or Spectating layout ... if the user saved it as such").


class SessionPresets:
    """The preset each kind of event (event_mode) loads in this session: the player's Load by
    itself choice, until they load another by hand during an event of that kind, which then stays
    for that kind until the session is over (asked for by the user on 2026-11-20: they loaded
    preset 5 by hand at every event). An event watched (a recording or spectating: event_mode with
    settings.WATCHING) whose kind, or its group, has a Watching layout always takes that one: a preset loaded by hand
    there is for that event only. Without one it takes the one loaded by hand there this session, else
    the driving choice, its kind's or its group's (settings.auto_preset_key), else none (the layout stays). A session is over once TSU has had no session at all (its menu, or no TSU) for
    SESSION_GAP seconds; between its events TSU sets the next race up."""

    def __init__(self, gap=SESSION_GAP):
        self.gap = gap
        self.mode = None  # the kind of the event that began last in this session
        self.chosen = {}  # kind of event -> preset loaded by hand during one this session
        self._away_since = None

    def began(self, mode):
        self.mode = mode

    def by_hand(self, number, usual=None):
        """A preset loaded by hand: kept for the kind of event this session is in; the kind, or None
        when it is only loaded: outside a session (in TSU's menu), or in a recording or spectating
        whose Load by itself choice (`usual`, the settings' auto_presets) wins."""
        if self.mode is None or self._watching_choice(self.mode, usual or {}):
            return None
        self.chosen[self.mode] = number
        return self.mode

    def preset(self, mode, usual):
        """The preset for an event of `mode`, from `usual` (the settings' auto_presets) and what was
        chosen by hand this session (the class's order); None for none. Also whether it was chosen
        by hand."""
        if mode in self.chosen and not self._watching_choice(mode, usual):
            return self.chosen[mode], True
        return usual.get(auto_preset_key(mode, usual)), False

    @staticmethod
    def _watching_choice(mode, usual):
        """Whether an event of `mode` takes a Watching layout."""
        key = auto_preset_key(mode, usual)
        return key is not None and watched_mode(key)

    def over(self, status, now):
        """Whether the session has just ended (`status`: the reader's): it then forgets."""
        if status not in (WAITING_FOR_RACE, WAITING_FOR_GAME):
            self._away_since = None
            return False
        if self._away_since is None:
            self._away_since = now
        if now - self._away_since < self.gap or (self.mode is None and not self.chosen):
            return False
        self.mode, self.chosen = None, {}
        return True


def status_text(snapshot, platform=sys.platform):
    """What TurboHUD is waiting for, for the tray icon's tooltip. On the Mac TurboHUD
    finds TSU by itself, so what is in the way is the reader's own message."""
    if snapshot.status == WAITING_FOR_GAME:
        if platform == 'darwin':
            return f'waiting: {snapshot.detail or "TSU is not running in CrossOver"}'
        return 'waiting for TSU (start it with the launch option)'
    if on_grid(snapshot, time.monotonic()):
        if snapshot.state.replay:
            return 'replay, paused' if snapshot.state.paused else 'replay'
        return 'spectating' if snapshot.state.spectating else 'racing'
    if snapshot.status in (STARTING, RACING):
        return 'race being set up'
    return 'waiting for a race'


BLUE_FROM = 2.0  # seconds: a car about to lap the local player this close shows the flag


def race_sections(
    snapshot,
    now,
    speed_unit='kmh',
    standings=None,
    radar=None,
    track_map=None,
    blue_within=BLUE_FROM,
    delta_bar=None,
    sector_bars=True,
    yellow_flags=None,
    class_tags=(),
    shortcuts=None,
    clan_tags=True,
    columns=LAP_COLUMNS,
    retirements=None,
    radar_cockpit_only=False,
    nearby_short=False,
    lead_changes=None,
    battles=None,
    watched=None,
    fastest_name=False,
    compass_sun=False,
    fastest_laps=None,
    position_arrows=None,
    driver_codes=None,
    nearby_codes=None,
    points_changes=None,
    team_tags=False,
    nearby_fuel=False,
    tyre_wear=True,
    nearby_tyre_wear=True,
    leader_row=True,
    best_gap=False,
    poses=None,
    flag_alerts=None,
    pitch_motion=None,
    points_all=False,
    class_order=None,
    grid_places=None,
    hotlap_sectors=None,
    flag_feed=None,
    delta_lap=(None, 'best'),
    arena_map=None,
):
    """{section name: rows} for a live-reader snapshot (see core.hud.RACE_SECTIONS); a
    section with nothing to show has no rows. Nothing before the grid: in the menus, the
    lobby and while a race loads the HUD keeps out of the way (status_text says why).
    `standings` (a Standings) holds the player list's order steady while cars pass;
    `radar` (a Radar) follows the cars' movement for the proximity radar; `track_map`
    (a core.trackmap.TrackMap) gives the track map, in the player list's order;
    `blue_within` is how many seconds behind a car shows the blue flag; `delta_bar` (a
    DeltaBar) gives the delta bar, under 'deltaview'; `sector_bars` False leaves the sector
    bars out (an option); `yellow_flags` (a YellowFlags) gives the yellow flag section and
    the cars ringed on the track map; `nearby_short`: Nearby cars' short list; `class_tags`: the clan tags that name a class, for the
    lap times of a multi-class race (none: no classes); `shortcuts` (a ShortcutPenalties)
    gives the shortcut section and CUT in the lap times; `retirements` (a Retirements) DNF in
    the lists; `lead_changes` (a core.leader.LeadChanges) the race leader banner, under 'leader'
    and its Banner under 'banner'; `battles` (a core.battle.Battles) the battle warning while
    watching (a replay, or spectating), under 'battle' and its Battle under 'battlebanner';
    `watched` (a core.watched.WatchedDriver) the watched driver's banner while watching, under
    'watched' and its Watched under 'watchedbanner'. `fastest_name`: the standings name the fastest
    lap's holder in purple without the Best column as while watching (move mode's preview).
    `compass_sun`: the compass's north from the track's sun (sun_north), else up on the map.
    `flag_alerts` (a core.flagalerts.FlagAlerts) the flag alerts of capture the flag, under 'flagalert' and its FlagAlert
    under 'flagalertbanner', and `flag_feed` (a FlagFeed) its last moves, under 'flagfeed'; `fastest_laps` (a core.fastest.FastestLaps) the fastest lap banner, under 'fastest' and its
    FastestBanner under 'fastestbanner'. `position_arrows` (a core.arrows.PositionArrows) the Standings'
    overtake arrows. `driver_codes` (a core.codes.DriverCodes): the Standings name each driver by their three-letter
    code (F1's way), else by name; `nearby_codes` (the same) Nearby cars. `points_changes` (a core.arrows.PointsChanges):
    when each driver's Standings points came, for their transition. `team_tags`: drivers sharing a clan tag in their
    team's colour in a race of one class (team_colors). `nearby_fuel`: each car's fuel bar in Nearby cars.
    `pitch_motion` (a core.pitch.PitchMotion): the two pitch sections of a Soccer match.
    `tyre_wear`, `nearby_tyre_wear`: the tires left on the compound rings in the Standings and in Nearby cars, each
    its own option (the user, 2026-12-15). `class_order` (a core.classorder.ClassOrder): the faster class on top.
    `grid_places` (a core.gridplaces.GridPlaces): the places on the grid, for the Standings' +/- column;
    `hotlap_sectors` (a core.hotlapsectors.HotlapSectors): each driver's sectors while hotlapping, for its Sectors column.
    `delta_lap`: the lap the delta compares with (core.savedlaps) and its word, None for this race's best.
    `arena_map` (a core.arenamap.ArenaMap): the Arena map, in an arena event but Soccer."""
    if not on_grid(snapshot, now):
        return {}
    state = snapshot.state
    top_down = classes_by_speed(state, class_tags, class_order, now)
    if grid_places is not None:
        grid_places.update(state)
    if hotlap_sectors is not None:
        hotlap_sectors.update(state)
    retired = retirements.update(state) if retirements is not None and state.players else frozenset()
    if state.spectating and not any(player.local for player in state.players):
        # Spectating without the camera's car read: the race only. With it (LapReader._watched), what a
        # driver sees, for that car, as in a replay (asked for by the user on 2026-12-06).
        return _watching_sections(
            snapshot,
            now,
            standings,
            track_map,
            class_tags,
            clan_tags,
            columns,
            retired,
            nearby_short,
            lead_changes,
            battles,
            watched,
            fastest_laps,
            position_arrows,
            driver_codes,
            nearby_codes,
            points_changes,
            team_tags,
            nearby_fuel,
            tyre_wear,
            nearby_tyre_wear,
            leader_row=leader_row,
            best_gap=best_gap,
            speed_unit=speed_unit,
            flag_alerts=flag_alerts,
            pitch_motion=pitch_motion,
            points_all=points_all,
            top_down=top_down,
            grid_places=grid_places,
            hotlap_sectors=hotlap_sectors,
            flag_feed=flag_feed,
            arena_map=arena_map,
        )
    if state.finished or state.laps_to_finish and state.laps_completed >= state.laps_to_finish:
        # Finished: the lap sections say so, and the rest stays (the player list above
        # all) while the others race on, until the race is over and the clock stops.
        sections = {
            'lap': [Row(f'Finished - {state.laps_completed} laps', 'title')],
            'current': [Row(format_time(state.best_lap), 'big', 'accent')],
            'times': [
                Row(
                    'Best lap   ',
                    'medium',
                    tail=f'Last {format_time(state.last_lap)}',
                    tail_color=_last_colour(state),
                )
            ],
        }
    else:
        sections = _racing_sections(snapshot, now, *delta_lap)
        if state.spectating:
            sections['lap'] = [lap_title_row(state, 'Spectating  -  ')]  # the watched car's lap
        view = delta_bar.update(state, delta_lap[0]) if delta_bar is not None else None
        if view is not None:
            sections['deltaview'] = view
    sections.update(car_sections(state.car, state.laps_to_go, speed_unit))
    sectors = lap_sectors(state) if sector_bars else None
    if sectors is not None:
        sections['levels'] = {**sections.get('levels', {}), 'times': sectors}
    fastest = fastest_lap_row(state)
    if fastest is not None:
        sections['fastestlap'] = [fastest]
    if 'carstatus' in sections and state.car.body is not None:  # for the Turbo style's car between its rows
        sections['carstatus'] = [
            dataclasses.replace(row, body=state.car.body) for row in sections['carstatus']
        ]
    sections['eventkind'] = [Row(event_kind(state), 'small')]
    if state.arena or not state.on_a_track:  # no flag at all there in an arena event (the user, 2026-12-31)
        sections['noflags'] = [Row('ARENA', 'small')]
    if state.before_lights_out:  # no GREEN FLAG on the Cockpit Standings' head bar until the lights go out
        sections['onthegrid'] = [Row('GRID', 'small')]
    elif on_final_lap(state):  # FINAL LAP there in its place
        sections['finallap'] = [Row('FINAL LAP', 'small')]
    if 'draft' in sections and state.draft is not None:
        sections['draft'] = sections['draft'] + draft_rows(state)
    stop = pit_stop_rows(state)
    if stop:
        sections['pitstop'] = stop
        sections['pitlane'] = pit_lane_row(state)
    if state.players:
        order = (
            standings.order(state.players, now, state.hotlapping, state.gates)
            if standings is not None
            else ranked(state.players, state.hotlapping, state.gates)
        )
        place = next((index for index, player in enumerate(order, 1) if player.local), None)
        if place is not None:  # for the Turbo style's Race progress
            sections['place'] = [Row(f'Place {place}/{len(order)}', 'small', 'accent')]
        sections['players'] = players_rows(
            state.players,
            order,
            state.clock,
            state.gates,
            class_tags=class_tags,
            clan_tags=clan_tags,
            compounds=state.compounds,
            wet=is_wet(state.track),
            retired=retired,
            short=nearby_short,
            codes=_codes(state.players, nearby_codes),
            fuel=nearby_fuel,
            wear=nearby_tyre_wear,
            arrows=position_arrows.current(now) if position_arrows is not None else None,
            team_tags=team_tags,
        )
        points = session_rows(
            state.session, state.players, order, _codes(state.players, nearby_codes), points_all
        )
        if points:
            sections['points'] = points
        cuts = shortcuts.left(state) if shortcuts is not None else None
        jumped = shortcuts.jump_starts(state) if shortcuts is not None else frozenset()
        sections['standingsfacts'] = standings_facts(
            state.players, order, class_tags, state.session, top_down, grid_places, hotlap_sectors
        )
        sections['laptimes'] = lap_times_rows(
            state.players,
            order,
            clock_now(snapshot, now),
            class_tags,
            cuts,
            jumped,
            clan_tags,
            columns,
            state.compounds,
            is_wet(state.track),
            retired,
            watching=state.replay or state.spectating or fastest_name,
            arrows=position_arrows,
            now=now,
            codes=_codes(state.players, driver_codes),
            session=state.session,
            points_changes=points_changes,
            team_tags=team_tags,
            wear=tyre_wear,
            leader_row=leader_row,
            best_gap=best_gap,
            top_down=top_down,
            grid_places=grid_places,
            hotlap_sectors=hotlap_sectors,
            hotlapping=state.hotlapping,
        )
        rows = shortcut_rows(state, cuts or {}, jumped)
        if rows:
            sections['shortcut'] = rows
        line = lap_line(state, order, clock_now(snapshot, now), retired)
        if line is not None:
            sections['lapline'] = line  # in the section's own slot: a LapLineView, not rows
        if state.team_score is not None:
            sections['teamscore'] = state.team_score  # a TeamScoreView, not rows
        sections.update(flag_alert(state, clock_now(snapshot, now), flag_alerts))
        feed = flag_feed_rows(state, clock_now(snapshot, now), flag_feed)
        if feed:
            sections['flagfeed'] = feed
        if state.hill is not None:
            sections['hill'] = state.hill  # a HillView, not rows
        if state.sumo is not None:
            sections['sumo'] = state.sumo  # a SumoView, not rows
        if state.deathmatch is not None:
            sections['deathmatch'] = state.deathmatch  # a DeathmatchView, not rows
        if state.tag_event is not None:
            sections['tagevent'] = state.tag_event  # a TagView, not rows
        if state.soccer is not None:
            sections['soccer'] = soccer_shown(
                state, speed_unit == 'mph', pitch_motion
            )  # a SoccerView, not rows
        sections.update(teams_shown(state, pitch_motion))
        sections.update(rockets_shown(state, clock_now(snapshot, now)))
        sections['crosshair'] = CrosshairView(state.rockets is not None and bool(state.rockets.shots))
        sections.update(pitch_shown(snapshot, now, pitch_motion))
        sections.update(arena_shown(state, now, arena_map))
        sections.update(leader_banner(state, order, clock_now(snapshot, now), lead_changes))
        sections.update(fastest_banner(state, clock_now(snapshot, now), fastest_laps, class_tags))
        if state.replay or state.spectating:
            sections.update(
                battle_banner(state, order, clock_now(snapshot, now), battles, retired, class_tags, top_down)
            )
            local = next((player.name for player in state.players if player.local), None)
            sections.update(watched_banner(state, order, clock_now(snapshot, now), watched, local))
        seconds = lapper = None
        if not state.ghosted:  # ghosts drive through each other: nobody to let by (the user, 2026-12-20)
            seconds, lapper = lapping_car(state.players, clock_now(snapshot, now), blue_within)
        opacity = blue_flag_opacity(seconds, blue_within)
        if opacity is not None:
            sections['blue'] = opacity
            sections['blueflag'] = blue_flag_rows(lapper, order)
        heading = track_map.heading if track_map is not None and state.on_a_track else None
        gate_at = track_map.gate_at if heading is not None else None
        # None in an arena event: spinning and wrecking are the game there, not trouble ahead (the user, 2026-12-31).
        racing = state.on_a_track and not state.arena
        incidents = (
            yellow_flags.update(state, heading, gate_at) if yellow_flags is not None and racing else ()
        )
        hazard = None
        if yellow_flags is not None and track_map is not None and state.on_a_track:
            hazard = yellow_flags.hazard(state, incidents, track_map.road_ahead)
        rows = yellow_rows(incidents, state, hazard)
        if rows:
            sections['yellowflag'] = rows
        view = (
            radar.update(
                state.players,
                snapshot.read_at,
                state.draft,
                car_classes(state.players, class_tags),
                poses,
                ghosted=state.ghosted,
                flags=carried_flags(state.players) if state.arena == 'ctf' else None,
            )
            if radar is not None
            else None
        )
        # With `radar_cockpit_only`, the radar shows only while the camera sits at the driver
        # (asked for by the user on 2026-11-13); where the camera is not read it shows, as before.
        # It follows the cars all the same, so it comes back at once.
        if view is not None and not (radar_cockpit_only and state.cockpit is False):
            sections['radar'] = view
        compass = compass_view(state.players, sun_north(state.sun_direction) if compass_sun else None)
        if compass is not None:
            sections['compass'] = compass  # in the section's own slot: a CompassView, not rows
        if track_map is not None and state.on_a_track:  # no map, nor a track learnt, in an arena
            shown = track_map.update(
                state,
                order if order is not None else ranked(state.players, state.hotlapping, state.gates),
                yellow=frozenset(incident.name for incident in incidents),
                yellow_sectors=yellow_sector_spans(incidents, state),
            )
            if shown is not None:
                flash = lap_flash(state)
                sections['trackmap'] = dataclasses.replace(shown, road=flash) if flash else shown
    return sections


def _watching_sections(
    snapshot,
    now,
    standings,
    track_map,
    class_tags=(),
    clan_tags=True,
    columns=LAP_COLUMNS,
    retired=frozenset(),
    nearby_short=False,
    lead_changes=None,
    battles=None,
    watched=None,
    fastest_laps=None,
    position_arrows=None,
    driver_codes=None,
    nearby_codes=None,
    points_changes=None,
    team_tags=False,
    nearby_fuel=False,
    tyre_wear=True,
    nearby_tyre_wear=True,
    leader_row=True,
    best_gap=False,
    flag_alerts=None,
    pitch_motion=None,
    points_all=False,
    speed_unit='kmh',
    top_down=(),
    grid_places=None,
    hotlap_sectors=None,
    flag_feed=None,
    arena_map=None,
):
    """What a spectator sees: the race, with the leader's lap, the player list with the
    gaps to the leader, the lap times and the map; nothing about a car of their own. The watched
    driver's banner names the driver the spectator camera follows (LapState.followed)."""
    state = snapshot.state
    sections = {'lap': [lap_title_row(state, 'Spectating  -  ')]}
    if on_final_lap(state):
        sections['finallap'] = [Row('FINAL LAP', 'small')]
    if state.players:
        order = (
            standings.order(state.players, now, state.hotlapping, state.gates)
            if standings is not None
            else ranked(state.players, state.hotlapping, state.gates)
        )
        sections['players'] = players_rows(
            state.players,
            order,
            state.clock,
            state.gates,
            watching=True,
            retired=retired,
            short=nearby_short,
            codes=_codes(state.players, nearby_codes),
            fuel=nearby_fuel,
            wear=nearby_tyre_wear,
            compounds=state.compounds,
            wet=is_wet(state.track),
            arrows=position_arrows.current(now) if position_arrows is not None else None,
        )
        points = session_rows(
            state.session, state.players, order, _codes(state.players, nearby_codes), points_all
        )
        if points:
            sections['points'] = points
        sections['standingsfacts'] = standings_facts(
            state.players, order, class_tags, state.session, top_down, grid_places, hotlap_sectors
        )
        sections['laptimes'] = lap_times_rows(
            state.players,
            order,
            clock_now(snapshot, now),
            class_tags,
            clan_tags=clan_tags,
            columns=columns,
            compounds=state.compounds,
            wet=is_wet(state.track),
            retired=retired,
            watching=True,
            arrows=position_arrows,
            now=now,
            codes=_codes(state.players, driver_codes),
            session=state.session,
            points_changes=points_changes,
            team_tags=team_tags,
            wear=tyre_wear,
            leader_row=leader_row,
            best_gap=best_gap,
            top_down=top_down,
            grid_places=grid_places,
            hotlap_sectors=hotlap_sectors,
            hotlapping=state.hotlapping,
        )
        sections.update(leader_banner(state, order, clock_now(snapshot, now), lead_changes))
        sections.update(fastest_banner(state, clock_now(snapshot, now), fastest_laps, class_tags))
        sections.update(
            battle_banner(state, order, clock_now(snapshot, now), battles, retired, class_tags, top_down)
        )
        sections.update(watched_banner(state, order, clock_now(snapshot, now), watched, state.followed))
        line = lap_line(state, order, clock_now(snapshot, now), retired)
        if line is not None:
            sections['lapline'] = line
        if state.team_score is not None:
            sections['teamscore'] = state.team_score
        sections.update(flag_alert(state, clock_now(snapshot, now), flag_alerts))
        feed = flag_feed_rows(state, clock_now(snapshot, now), flag_feed)
        if feed:
            sections['flagfeed'] = feed
        if state.hill is not None:
            sections['hill'] = state.hill
        if state.sumo is not None:
            sections['sumo'] = state.sumo
        if state.deathmatch is not None:
            sections['deathmatch'] = state.deathmatch
        if state.tag_event is not None:
            sections['tagevent'] = state.tag_event
        if state.soccer is not None:
            sections['soccer'] = soccer_shown(state, speed_unit == 'mph', pitch_motion)
        sections.update(teams_shown(state, pitch_motion))
        sections.update(rockets_shown(state, clock_now(snapshot, now)))
        sections['crosshair'] = CrosshairView(state.rockets is not None and bool(state.rockets.shots))
        sections.update(pitch_shown(snapshot, now, pitch_motion))
        sections.update(arena_shown(state, now, arena_map))
        if track_map is not None and state.on_a_track:
            shown = track_map.update(state, order)
            if shown is not None:
                sections['trackmap'] = shown
    return sections


def soccer_shown(state, mph=False, motion=None):
    """The Soccer score's SoccerView, its teams on the sides they have on the Pitch map (core.pitch.as_on_map), also while that is
    off; None outside a Soccer match."""
    if state.soccer is None:
        return None
    teams = state.soccer.teams
    if state.pitch is not None:
        picture = motion.side.turned if motion is not None else None
        teams = as_on_map(teams, state.pitch, PitchView(state.pitch, picture=picture).turned)
    return dataclasses.replace(state.soccer, teams=teams, mph=mph)


def teams_shown(state, motion=None):
    """{'teams': LineupView} of a team event; {} in any other."""
    view = lineup_view(state.players, state.team_score, soccer_shown(state, motion=motion))
    return {} if view is None else {'teams': view}


def rockets_shown(state, clock):
    """{section: RocketsView} of the four Rockets sections at `clock`; {} in an event without them."""
    return {} if state.rockets is None else dict.fromkeys(ROCKETS_SECTIONS, state.rockets.at(clock))


def arena_shown(state, now, arena_map):
    """{'arenamap': ArenaView} in an arena event but Soccer, where any of its floor is known; else {}."""
    if arena_map is None or state.on_a_track:
        return {}
    view = arena_map.view(state, now, carried_flags(state.players) if state.arena == 'ctf' else None)
    return {} if view is None else {'arenamap': view}


def pitch_shown(snapshot, now, motion):
    """{section: PitchView} of the Pitch map and, with a car to follow, the Pitch close-up; {} outside a Soccer match."""
    state = snapshot.state
    if motion is None:
        return {}
    view = motion.view(
        state.pitch,
        state.players,
        state.balls,
        state.followed,
        now,
        state.clock,
    )
    if view is None:
        return {}
    return {'pitchmap': view, 'pitchclose': view} if view.me is not None else {'pitchmap': view}


def leader_banner(state, order, clock, lead_changes):
    """{'leader': [its row], 'banner': Banner} while the race leader banner shows, else {}:
    only in a race on a track (no leader in hotlapping, nor in an arena event). "New Race Leader"
    is not shown for the player's own car taking the lead while driving (asked for by the user on
    2026-11-19: they know); "Final Lap" (final_lap_began) and "Race Winner" are, and in a replay the camera's driver is named as any.
    `clock`: the race clock in its units (clock_now)."""
    if lead_changes is None or state.hotlapping or not state.on_a_track:
        return {}

    def finish_at(player):
        finish = player.finish_time
        return None if finish is None else finish / UNITS_PER_SECOND

    if order is None:
        order = ranked(state.players, False, state.gates)
    final = final_lap_began(state)
    final_at = None if final is None else final / UNITS_PER_SECOND
    banner = lead_changes.update(order, clock / UNITS_PER_SECOND, finish_at, final_at)
    if banner is None:
        return {}
    if not banner.winner and not banner.final and not state.replay and not state.spectating:
        own = next((player.name for player in state.players if player.local), None)
        if own is not None and banner.name == own:
            return {}
    name = banner.name or '?'
    if len(name) > MAX_NAME_SHOWN:
        name = name[: MAX_NAME_SHOWN - 1] + '…'
    return {
        'leader': [Row(f'{banner.title}  -  {name}', 'title', BANNER_TEXT, centred=True)],
        'banner': banner,
    }


def fastest_banner(state, clock, fastest_laps, class_tags=()):
    """{'fastest': [its row], 'fastestbanner': FastestBanner} while the fastest lap banner shows (a
    driver beat the race's fastest lap), else {}: on a track (no laps in an arena event), in a race or
    a hotlapping session alike. The time in the fastest lap's purple. `clock`: the race clock in its
    units (clock_now). In a multi-class race (car_classes, from `class_tags`) each class's own; TSU's teams are no classes here."""
    if fastest_laps is None or not state.on_a_track:
        return {}
    laps = [(player.name or '?', player_lap_times(player)) for player in state.players]
    classes = car_classes(state.players, class_tags)
    groups = {player.name or '?': classes[id(player)] for player in state.players} if classes else {}
    if any(group in TEAM_TAGS for group in groups.values()):
        groups = {}
    banner = fastest_laps.update(laps, clock / UNITS_PER_SECOND, groups)
    if banner is None:
        return {}
    return {'fastest': fastest_rows(banner.name, banner.time, banner.group), 'fastestbanner': banner}


def flag_alert(state, clock, flag_alerts):
    """{'flagalert': [its row], 'flagalertbanner': FlagAlert} while a flag alert shows (core.flagalerts), in capture the
    flag only; else {}. `clock`: the race clock in its units (clock_now)."""
    if flag_alerts is None or state.arena != 'ctf':
        return {}
    watching = state.replay or state.spectating  # no flag is "yours" then
    mine = 0 if watching else next((player.team for player in state.players if player.local), 0)
    number = state.team_score.round if state.team_score is not None else 0
    alert = flag_alerts.update(state.players, clock / UNITS_PER_SECOND, mine, number)
    if alert is None:
        return {}
    return {'flagalert': flag_alert_rows(alert.title, alert.name), 'flagalertbanner': alert}


def flag_feed_rows(state, clock, flag_feed):
    """The Flag feed's rows (core.flagalerts.FlagFeed), in capture the flag only: the flag, who (in their team's colour), what they
    did with it, and when on the race clock; the newest on top."""
    if flag_feed is None or state.arena != 'ctf':
        return []
    watching = state.replay or state.spectating
    mine = 0 if watching else next((player.team for player in state.players if player.local), 0)
    number = state.team_score.round if state.team_score is not None else 0
    return [
        flag_feed_row(move, mine)
        for move in flag_feed.update(state.players, clock / UNITS_PER_SECOND, number, state.track)
    ]


def flag_feed_row(move, mine=0):
    def colour(team, other):
        return class_colors({team_tag(team)}).popitem()[1] if team else other

    name = move.name if len(move.name) <= MAX_NAME_SHOWN else move.name[: MAX_NAME_SHOWN - 1] + '…'
    minutes, seconds = divmod(int(move.clock), 60)
    return Row(
        name,
        'small',
        colour(move.team, 'text'),
        tail=f'  {feed_words(move, mine)}',
        flag=carried_mark(colour(flag_team(move), FLAG_OF_SOMEONE)),
        right=f'{minutes}:{seconds:02d}',
    )


def flag_alert_rows(title, name):
    if len(name) > MAX_NAME_SHOWN:
        name = name[: MAX_NAME_SHOWN - 1] + '…'
    return [Row(f'{title}  -  {name}', 'title', BANNER_TEXT, centred=True)]


def fastest_rows(name, time, group=None):
    """The fastest lap banner's row: the title (with the class it is the fastest of, `group`) and the driver, the time
    after them in purple."""
    title = f'{FASTEST_TITLE} {_class_name(group)}' if group else FASTEST_TITLE
    if len(name) > MAX_NAME_SHOWN:
        name = name[: MAX_NAME_SHOWN - 1] + '…'
    return [
        Row(
            f'{title}  -  {name}',
            'title',
            BANNER_TEXT,
            centred=True,
            tail=f'  {format_time(time)}',
            tail_color=SESSION_BEST_COLOR,
        )
    ]


def battle_gap(battle):
    """A live battle's gap as its banner shows it between the names: '0.62', after the pass the passer's lead '+0.21'."""
    return f'{"+" if battle.passed else ""}{battle.gap:.2f}'


def battle_class_place(battle, order, classes):
    """(the place fought for in its class, the class's name or None for OTHER_CLASS) in a multi-class race, where
    every car of the battle is in the same class; (None, None) else: one class, or a fight between cars of two
    classes, whose place overall is what they fight for. `order`: the race order Battles.update had."""
    names = battle.group or (battle.ahead, battle.behind)
    found = {classes.get(name) for name in names}
    if not classes or len(found) != 1 or None in found:
        return None, None
    (name,) = found
    ahead = order[: battle.place - 1]
    place = 1 + sum(1 for player in ahead if classes.get(player.name) == name)
    return place, (None if name == OTHER_CLASS else name)


def battle_banner(state, order, clock, battles, retired=frozenset(), class_tags=(), top_down=()):
    """{'battle': its three rows, 'battlebanner': Battle} while the battle warning shows, else {}:
    only in a race on a track (none in hotlapping, nor in an arena event). The caller asks only
    while watching. `clock`: the race clock in its units (clock_now)."""
    if battles is None or state.hotlapping or not state.on_a_track:
        return {}
    if order is None:
        order = ranked(state.players, False, state.gates)

    def gap_of(ahead, behind):
        found = gap(behind, ahead, clock, state.gates)
        if found is None or found[0] != 'time' or found[1] < 0:
            return None
        return found[1] / UNITS_PER_SECOND

    # Each car's class in a multi-class race (as the Standings have them), for the auto director's classes in turn.
    found = car_classes(state.players, class_tags)
    if set(found.values()) & set(TEAM_TAGS):
        found = {}  # a team event: battles between the teams, not within them
    classes = {player.name: found[id(player)] for player in state.players if id(player) in found}
    battle = battles.update(order, clock / UNITS_PER_SECOND, gap_of, retired, classes)
    battles.top_down = top_down
    if battle is None:
        return {}
    title = class_title(battle, *battle_class_place(battle, order, classes), clock / UNITS_PER_SECOND)
    if battle.group:
        # The group's first driver in the middle row, the ones behind it below, up to GROUP_LISTED.
        behind = [shown_name(name) for name in battle.group[1 : 1 + GROUP_LISTED]]
        more = len(battle.group) - 1 - len(behind)
        if more > 0:
            behind.append(f'+{more}')
        middle = GROUP.format(name=shown_name(battle.ahead))
        names = '  ·  '.join(behind)
    else:  # no middle row: "Possible Overtake" said nothing the two names did not (the user, 2026-12-10)
        middle = ''
        between = (
            'vs' if battle.gap is None else battle_gap(battle)
        )  # a live battle's gap (window draws a box)
        names = f'{shown_name(battle.ahead)}  {between}  {shown_name(battle.behind)}'
    return {
        'battle': [
            Row(title, 'title', BANNER_TEXT, centred=True),
            *([Row(middle, 'title', OVERTAKE_COLOUR, centred=True)] if middle else []),
            Row(names, 'title', BANNER_TEXT, centred=True),
        ],
        'battlebanner': battle,
    }


def watched_banner(state, order, clock, watched, followed):
    """{'watched': its two rows, 'watchedbanner': Watched} while the watched driver's banner shows,
    else {}: "Watching" and "P<n>  <name>"; in an arena event only the name, in a section of its own ('arenawatched' and
    'arenawatchedbanner': the user, 2026-12-24). The caller asks only while
    watching: `followed` is the name of the driver the camera follows (in a replay the local player,
    spectating LapState.followed), None where not known. `clock`: the race clock in its units
    (clock_now)."""
    if watched is None:
        return {}
    shown = watched.update(followed, clock / UNITS_PER_SECOND)
    if shown is None:
        return {}
    name = shown_name(shown.name)
    if state.arena:
        return {
            'arenawatched': [Row(name, 'title', BANNER_TEXT, centred=True)],
            'arenawatchedbanner': shown,
        }
    if state.on_a_track:
        if order is None:
            order = ranked(state.players, state.hotlapping, state.gates)
        place = next((index for index, player in enumerate(order, 1) if player.name == shown.name), None)
        if place is not None:
            name = f'P{place}  {name}'
    return {
        'watched': [
            Row(WATCHING, 'title', OVERTAKE_COLOUR, centred=True),
            Row(name, 'title', BANNER_TEXT, centred=True),
        ],
        'watchedbanner': shown,
    }


GROUP_LISTED = 3  # drivers named behind a group's first; more as "+2" (a longer row is drawn smaller to fit)


def shown_name(name):
    """A driver's name as a banner shows it: cut with … past MAX_NAME_SHOWN letters."""
    name = name or '?'
    return name[: MAX_NAME_SHOWN - 1] + '…' if len(name) > MAX_NAME_SHOWN else name


def leader_lap(state):
    """The lap the race's furthest driver is on, or None without players."""
    lap = max((player_lap_number(player) for player in state.players), default=None)
    if lap is None:
        return None
    return min(lap, state.laps_to_finish) if state.laps_to_finish else lap


# The label at the end of the lap title as the leader crosses the line (asked for by the user on
# 2026-11-13): the leader's lap where it is ahead of the player's, or "Final lap" as the final lap
# begins (final_lap_began); shown this long from the crossing, fading in and out.
LEADER_SHOWN = 6.0  # seconds
LEADER_FADE = 0.5  # seconds of fading in, and of fading out at the end


def lap_title_row(state, prefix=''):
    """The lap title: the lap and the time left, and at the end, for LEADER_SHOWN after the leader
    crossed the line, the leader's lap where it is ahead of the player's, or "Final lap" as the
    final lap begins (final_lap_began). At the end, so nothing before it moves, and fading in and out."""
    title = prefix + (
        f'Lap {state.lap_number}/{state.laps_to_finish}'
        if state.laps_to_finish
        else f'Lap {state.lap_number}'
    )
    left = state.time_left
    if left is not None:
        title += f'  -  {clock(math.ceil(left / UNITS_PER_SECOND))} left' if left > 0 else '  -  time is up'
    label = _leader_label(state)
    if label is None:
        return Row(title, 'title')
    text, share = label
    return Row(title, 'title', tail=f' · {text}', tail_color=f'text@{share:.2f}')


def _leader_label(state):
    """(the label's text, how far it is faded in, 0 to 1) while it shows, else None."""
    if any(player.finished for player in state.players):
        return None  # the race is ending: the winner is in
    lap = leader_lap(state)
    final = final_lap_began(state)
    began = _leader_crossed(state, lap) if final is None else final
    if lap is None or began is None:
        return None
    seconds = (state.clock - began) / UNITS_PER_SECOND
    if not 0 <= seconds < LEADER_SHOWN:
        return None
    if final is not None:
        text = 'Final lap'
    elif lap > state.lap_number:  # the player's own lap says it otherwise
        text = f'Leader {lap}'
    else:
        return None
    share = min(seconds / LEADER_FADE, (LEADER_SHOWN - seconds) / LEADER_FADE, 1.0)
    return text, max(share, 0.0)


def final_lap_began(state):
    """When the race's final lap began (race clock), or None before it and where there is none: in hotlapping, an
    arena event (over as its time runs out) and a race of one lap. By the lap limit as the leader begins the last
    lap; by the time limit the moment the time is up: every car finishes the lap it is on, however lately it began
    it, and drives no other (TSU's rule, seen in every timed race of the user's recordings, 2026-12-15; until then
    the label waited for a lap begun after the time was up, which never comes). The sooner of the two."""
    if state.hotlapping or not state.on_a_track:
        return None
    began = []
    if state.time_limit > 0 and state.clock >= state.time_limit:
        began.append(state.time_limit)
    if state.laps_to_finish > 1:
        lap = leader_lap(state)
        if lap is not None and lap >= state.laps_to_finish:
            crossed = _leader_crossed(state, lap)
            if crossed is not None:
                began.append(crossed)
    return min(began) if began else None


def on_final_lap(state):
    """Whether the race is on its final lap: from its start (final_lap_began) until it is over, also once the winner
    is in (the others then finish at their next crossing of the line)."""
    if state.hotlapping or not state.on_a_track:
        return False
    return final_lap_began(state) is not None or any(player.finished for player in state.players)


def _leader_crossed(state, lap):
    """When the leader began lap `lap` (race clock): the first car to begin it, so the moment stays
    the same as the others follow (taking whichever car was first in the list made the label
    flicker: reported by the user on 2026-11-13). None where not known."""
    if lap is None:
        return None
    began = [
        player.checkpoints[-1][0]
        for player in state.players
        if player_lap_number(player) == lap and player.checkpoints and player.checkpoints[-1]
    ]
    began = [time for time in began if time != NO_CHECKPOINT]
    return min(began) if began else None


def _racing_sections(snapshot, now, against=None, word='best'):
    """The lap sections while the local player races. `against`: the lap the delta compares with, `word` what it is called;
    None: the best of this race."""
    state = snapshot.state
    delta = state.delta_to(against) if against else state.delta_to_best
    if delta is None:
        delta_row = Row(f'vs {word}  -', 'medium')
    else:
        color = 'text' if abs(delta) < DELTA_EVEN else 'ahead' if delta < 0 else 'behind'
        # The number on its own, with a true minus, as wide as a plus: only the number changes.
        number = format_delta(delta, DELTA_PLACES).replace('-', '\u2212')
        delta_row = Row(number, 'medium', color, tail=f' vs {word}', tail_color=color, slot=DELTA_SLOT)
    return {
        'lap': [lap_title_row(state)],
        'current': [current_lap_row(snapshot, now)],
        'delta': [delta_row],
        'times': [times_row(state)],
    }


def current_lap_row(snapshot, now):
    """The Current lap section's row (asked for by the user on 2026-12-04): the lap being driven in
    white, counting up; for LAP_FLASH after the start line, the lap just ended instead, in its
    colour: purple the race's fastest lap, green the player's own best, yellow (the accent) slower."""
    state = snapshot.state
    ended = len(state.lap_times)
    if (
        state.lap_times
        and ended < len(state.lap_starts)
        and 0 <= state.clock - state.lap_starts[ended] < LAP_FLASH
    ):
        last = lap_colours(state)[0]
        colour = 'accent' if last in (None, 'text') else last
        return Row(format_time(state.last_lap), 'big', colour)
    return Row(format_tenths(current_lap_now(snapshot, now)), 'big', 'text')


def _best_and_when(times, starts):
    """The fastest of `times` and when it was set (the start of the lap after it), or
    (None, None); the first of equal times counts, as it was set first."""
    if not times:
        return None, None
    index = times.index(min(times))
    return times[index], starts[index + 1] if index + 1 < len(starts) else None


def _player_best_and_when(player):
    """As _best_and_when, from a player's start-line passes (see player_lap_times)."""
    starts = [lap[0] if lap else NO_CHECKPOINT for lap in player.checkpoints[: player.laps_completed + 1]]
    best = None
    for start, end in itertools.pairwise(starts):
        if NO_CHECKPOINT not in (start, end) and end > start and (best is None or end - start < best[0]):
            best = (end - start, end)
    return best or (None, None)


EVENT_WORDS = {  # settings.ARENA_MODES' keys, short; 'arena', one not told apart, is not in it
    'ctf': 'CTF',
    'infiltration': 'INFILTRATION',
    'deathmatch': 'DEATHMATCH',
    'teamdeathmatch': 'TEAM DM',
    'sumo': 'SUMO',
    'tag': 'TAG',
    'hill': 'KOTH',
    'soccer': 'SOCCER',
    'collector': 'COLLECTOR',
}


def event_kind(state):
    """What the event in view is, in a word for the Cockpit Standings' head bar (asked for by the user on
    2026-12-09): an arena event by its name, also watched (EVENT_WORDS: KOTH, SUMO ...; the user, 2026-12-23), else
    REPLAY, LIVE (spectating), HOTLAP (hotlapping, as TSU runs practice and qualifying), EVENT (an arena mode not told
    apart) or RACE. Short: the head bar must not be wider than the drivers' rows."""
    if state.arena in EVENT_WORDS:
        return EVENT_WORDS[state.arena]
    if state.replay:
        return 'REPLAY'
    if state.spectating:
        return 'LIVE'
    if state.hotlapping:
        return 'HOTLAP'
    if not state.on_a_track:
        return 'EVENT'
    return 'RACE'


def fastest_lap_row(state):
    """The race's fastest lap, anyone's (the local player's too), in purple: 'Fastest 1:21.058', for the Cockpit My
    laps card (styles.times_contents; asked for by the user on 2026-12-09). None before anyone has done a lap."""
    times = [time for time in (_best_and_when(state.lap_times, state.lap_starts)[0],) if time is not None]
    times.extend(
        best
        for best, _when in (_player_best_and_when(p) for p in state.players if not p.local)
        if best is not None
    )
    if not times:
        return None
    return Row(f'Fastest {format_time(min(times))}', 'medium', SESSION_BEST_COLOR)


def lap_colours(state):
    """(last lap's colour, best lap's colour) for the local player, as on F1's timing
    screens: the best lap is purple while no one else in the race has gone faster (a time
    as fast counts for whoever set it first), else green. The last lap is the best's
    colour when it is the player's best lap, else white: no better than the best before.
    (None, None) before the first lap is done."""
    best, best_at = _best_and_when(state.lap_times, state.lap_starts)
    if best is None:
        return None, None
    session = True
    for player in state.players:
        if player.local:
            continue
        theirs, theirs_at = _player_best_and_when(player)
        if theirs is None:
            continue
        if theirs < best or (
            theirs == best and theirs_at is not None and best_at is not None and theirs_at < best_at
        ):
            session = False
            break
    best_colour = SESSION_BEST_COLOR if session else 'ahead'
    last_is_best = state.best_lap_index == len(state.lap_times) - 1
    return (best_colour if last_is_best else 'text'), best_colour


def _last_colour(state):
    return lap_colours(state)[0] or 'text'


def lap_flash(state):
    """The track map road's colour for LAP_FLASH after the local player ends a lap: purple
    for the race's fastest lap, green for a best of their own; '' otherwise (a slower
    lap, or after that time)."""
    if not state.lap_times or len(state.lap_starts) <= len(state.lap_times):
        return ''
    if not 0 <= state.clock - state.lap_starts[len(state.lap_times)] < LAP_FLASH:
        return ''
    last = lap_colours(state)[0]
    return (
        SESSION_BEST_COLOR if last == SESSION_BEST_COLOR else PERSONAL_BEST_COLOR if last == 'ahead' else ''
    )


def sector_starts(count, lines=()):
    """The checkpoint each sector starts at, for a lap of `count` checkpoints (the start
    line is checkpoint 0): at the start line and at each of the track's sector `lines`
    (checkpoints its maker made sector lines; TSU's own split times use them). A track
    without any is split into SECTORS_WITHOUT_LINES even sectors, as on F1's screens."""
    count = max(count, 0)
    marked = sorted({line for line in lines if 0 < line < count})
    if marked:
        return (0, *marked)
    parts = min(SECTORS_WITHOUT_LINES, count)
    return tuple(sorted({count * part // parts for part in range(parts)}))


def _sector_times(laps, index, starts):
    """[(time, when it ended) or None] for each sector of lap `index` of `laps` (each a
    lap's checkpoint times); the last sector ends at the next lap's start line. None for a
    sector not driven yet, or with a missed checkpoint."""
    passes = laps[index]
    line = laps[index + 1][0] if index + 1 < len(laps) and laps[index + 1] else None
    times = []
    for number, start in enumerate(starts):
        begin = passes[start] if start < len(passes) else None
        if number + 1 < len(starts):
            end = passes[starts[number + 1]] if starts[number + 1] < len(passes) else None
        else:
            end = line
        known = begin is not None and end is not None and NO_CHECKPOINT not in (begin, end) and end > begin
        times.append((end - begin, end) if known else None)
    return times


def sector_colours(state):
    """The sector bars' colours (lap_sectors), or None."""
    sectors = lap_sectors(state)
    return sectors.colours if sectors else None


def lap_sectors(state):
    """The colours of the sector bars below the last and best lap, or None: for the lap
    being driven, and for LAP_FLASH after the start line the lap just ended (until a
    sector of the new one is done). Each sector as on F1's timing screens: purple while
    faster than anyone else in the race has driven it (a time as fast counts for whoever
    set it first) and than the driver's own earlier laps, green when only the latter, dark
    yellow when slower than the driver's best; None while still to come. A purple sector
    turns green once someone else goes faster, as the best lap does (asked for by the
    user on 2026-11-11: it stayed purple, so two drivers showed a purple first sector)."""
    laps = state.checkpoints
    count = len(state.gates) or max((len(lap) for lap in laps[: state.laps_completed]), default=0)
    starts = sector_starts(count, state.sector_lines)
    if not starts or not laps:
        return None
    current = state.laps_completed
    driving = current < len(laps) and not state.finished
    shown = current if driving else None
    if current >= 1 and current - 1 < len(laps):
        ended = state.lap_starts[current] if current < len(state.lap_starts) else None
        recent = ended is not None and 0 <= state.clock - ended < LAP_FLASH
        if recent and not (driving and any(_sector_times(laps, current, starts))):
            shown = current - 1
    if shown is None:
        return None
    mine = _sector_times(laps, shown, starts)
    earlier = [_sector_times(laps, index, starts) for index in range(shown)]
    others = []
    for player in state.players:
        if not player.local:
            theirs = player.checkpoints[: player.laps_completed + 1]
            others.extend(_sector_times(theirs, index, starts) for index in range(len(theirs)))
    colours = []
    for number, sector in enumerate(mine):
        if sector is None:
            colours.append(None)
            continue
        time, end = sector
        own = [lap[number][0] for lap in earlier if lap[number] is not None]
        personal = not own or time < min(own)
        beaten = any(
            lap[number] is not None and (lap[number][0], lap[number][1]) < (time, end) for lap in others
        )
        if personal and not beaten:
            colours.append(SESSION_BEST_COLOR)
        else:
            colours.append(PERSONAL_BEST_COLOR if personal else SECTOR_SLOW_COLOR)
    times = tuple('' if sector is None else sector_text(sector[0]) for sector in mine)
    return Sectors(tuple(colours), times=times)


def sector_text(units):
    """A sector's time short, to a tenth: '24.1', '1:04.1'."""
    minutes, tenths = divmod(units * 10 // UNITS_PER_SECOND, 600)
    return f'{minutes}:{tenths / 10:04.1f}' if minutes else f'{tenths / 10:.1f}'


def times_row(state):
    """The last and best lap, each in its colour (see lap_colours)."""
    last_colour, best_colour = lap_colours(state)
    return Row(
        f'Last {format_time(state.last_lap)}   ',
        'medium',
        last_colour or 'text',
        tail=f'Best {format_time(state.best_lap)}',
        tail_color=best_colour or 'text',
    )


MINUS = '−'  # the minus sign, as wide as a plus in the fonts: a hyphen is narrower


def signed(text):
    """`text` with its minus as the minus sign (MINUS): a number shown with its sign keeps its place as it goes from
    plus to minus (reported by the user on 2026-12-07: the fuel finish label jumped as the sign changed; a hyphen
    is up to 31 px narrower than a plus at 100 px, the minus sign as wide or nearly)."""
    return text.replace('-', MINUS)


def laps_number(laps, sign=False):
    """`laps` with one decimal, or whole from 100 on: the sections' samples have room for '100.0'
    (hud.WIDE_LAPS), so up to 9999 laps the text is never wider than its box and drawn smaller
    (reported by the user on 2026-11-20: a tire's ~100.0 laps made it smaller than the others). With `sign`, its
    plus or minus sign (signed)."""
    text = f'{laps:{"+" if sign else ""}.{1 if abs(laps) < 100 else 0}f}'
    return signed(text) if sign else text


def _laps_text(laps):
    return f'  ~{laps_number(laps)} laps' if laps is not None else ''


def fuel_margin(car, laps_to_go):
    """Laps of fuel beyond what the rest of the race needs at the recent use: plus is
    to spare, minus is short (save or stop for fuel). None when not known yet."""
    if car is None or car.fuel_laps is None or laps_to_go is None:
        return None
    return car.fuel_laps - laps_to_go


def _balance_text(car):
    """'  +0.18%': fuel saved this lap so far against the recent laps, in % of the tank
    (minus: burnt more); empty without a comparison."""
    if car.fuel_trend is None or car.fuel_tank <= 0:
        return ''
    balance = -car.fuel_trend / car.fuel_tank * 100
    return f'  {"+" if balance >= 0 else MINUS}{abs(balance):.2f}%'


# The gear's rev bar (asked for by the user on 2026-11-13), from the engine sound's pitch: read in a
# replay, it rose from about 0.55 to 0.9 in each gear and dropped to about 0.75 at each upshift.
MAX_GEARS = 12  # a gear read beyond this is no gear: not read right
REVS_LOW, REVS_TOP = 0.55, 0.9  # the pitch at the bar's start and where the sound shifts up
# The rev bar's segments, lit one by one as the revs rise, like a GT car's or an F1 car's lights (asked
# for by the user on 2026-11-13): green, then yellow, then red.
REV_LIGHTS = ('#5ee07a',) * 5 + ('#ffe14d',) * 3 + ('#ff6b6b',) * 2


def rev_lights(share):
    """The rev bar's segment colours for a bar `share` full (rev_share): the lit ones in their
    colour, the rest None (unlit, grey)."""
    lit = round(min(max(share, 0.0), 1.0) * len(REV_LIGHTS))
    return tuple(colour if index < lit else None for index, colour in enumerate(REV_LIGHTS))


def gear_colour(share):
    """The gear's colour for a rev bar `share` full, in step with the rev lights: 'text' (the theme's white)
    until the red lights, then a blend gliding to their red (hud.gear_blend), back the same way as the revs fall
    (asked for by the user on 2026-12-07, white until the red since 2026-12-09)."""
    if share <= GEAR_STOPS[0][0]:
        return 'text'
    return gear_blend(share, '#ffffff', REV_LIGHTS[-1])


def rev_share(pitch):
    """How full the rev bar is, 0 to 1, for an engine sound pitch (REVS_LOW to REVS_TOP)."""
    if pitch is None:
        return 0.0
    return min(max((pitch - REVS_LOW) / (REVS_TOP - REVS_LOW), 0.0), 1.0)


SPEED_SLOT = '000'  # the speed's number is right-aligned in this much room
# The gear shown (asked for by the user on 2026-11-13): R only while the car goes backwards in reverse,
# 1 while it stands, whatever the engine sound's gear and TSU's reversing flag (on at a standstill too).
GEAR_STANDING = 0.5  # game units a second either way: slower, the car stands
GEAR_REVERSING = 0.5  # ... and faster than this backwards, in reverse: R


def shown_gear(car):
    """The gear to show for `car` (a CarState with a gear): 'R' while it goes backwards in reverse,
    '1' while it stands, else the engine sound's gear."""
    if car.reversing and car.speed < -GEAR_REVERSING:
        return 'R'
    if abs(car.speed) < GEAR_STANDING:
        return '1'
    return str(car.gear)


CAR_STATUS_ORDER = ('health', 'tires', 'fuel', 'fuelfinish')  # the user's order (2026-11-20)


STEERING_LOG_FIRST = 60.0  # seconds of steering before the log first lists its values
STEERING_LOG_EVERY = 300.0  # then at most this often, while new values turn up
STEERING_VALUES_KEPT = 256  # different values kept per device, at most
STEERING_VALUES_SHOWN = 40  # values listed in a log line, at most


class SteeringValues:
    """The different steering values TSU gave, a controller's apart from the keyboard's, for the log:
    how fine TSU's steering input is (asked for by the user on 2026-11-29: measured before reading the
    controller's stick itself; it was in thirds). Kept to see it change with a game update. Which
    device: whether the controller's stick is in use (the app knows; None where no controller is read)."""

    def __init__(self):
        self.values = {}  # 'controller', 'keyboard' or 'device not read' -> the values TSU gave
        self._first = None  # when the first value came
        self._logged_at = None  # when they were last logged
        self._logged = None  # how many there were of each then

    def seen(self, pad, value, now):
        """Note `value` from a controller (`pad` True), the keyboard (False) or either (None); a log
        line when one is due and something new turned up since the last, else None."""
        device = {True: 'controller', False: 'keyboard'}.get(pad, 'device not read')
        kept = self.values.setdefault(device, set())
        if len(kept) < STEERING_VALUES_KEPT:
            kept.add(round(value, 4))
        if self._first is None:
            self._first = now
        since = now - (self._first if self._logged_at is None else self._logged_at)
        due = STEERING_LOG_FIRST if self._logged_at is None else STEERING_LOG_EVERY
        counts = {name: len(found) for name, found in self.values.items()}
        if since < due or counts == self._logged:
            return None
        self._logged_at, self._logged = now, counts
        return self.summary()

    def summary(self):
        """'steering values seen: controller: 17 values, smallest step 0.125: -1, ...; keyboard: ...'."""
        parts = []
        for device, found in sorted(self.values.items()):
            ordered = sorted(found)
            steps = [b - a for a, b in itertools.pairwise(ordered)]
            step = f'{min(steps):g}' if steps else '-'
            listed = ', '.join(f'{v:g}' for v in ordered[:STEERING_VALUES_SHOWN])
            more = ', ...' if len(ordered) > STEERING_VALUES_SHOWN else ''
            plus = '+' if len(ordered) >= STEERING_VALUES_KEPT else ''
            parts.append(f'{device}: {len(ordered)}{plus} values, smallest step {step}: {listed}{more}')
        return 'steering values seen: ' + '; '.join(parts)


def car_status_rows(sections, levels):
    """The Vehicle status section's rows (asked for by the user on 2026-11-20): health, tires, fuel and
    fuel to finish, each with its level bar under it, of those the event has, with no gap for the
    others. `sections` and `levels`: what car_sections made for the separate sections."""
    return [
        dataclasses.replace(row, level=(*levels[name], name)) if isinstance(levels.get(name), tuple) else row
        for name in CAR_STATUS_ORDER
        for row in sections.get(name, [])
    ]


def pit_stop_rows(state):
    """The Pit stop section's rows (asked for by the user on 2026-12-16), from the pit lane's entry until the pit
    times go (PitStops: 6 s after the exit); [] otherwise, on the grid, or for a car left standing in the pits.
    The time in the pits and how long until all is done, then each job of those the event has, with its bar and its
    own seconds left: fuel (and until it is enough to finish), tires, repairs. With several compounds, each with the
    laps a new set lasts at the car's own wear, the one picked marked: TSU picks by steering left and right while
    stopped in the box (its own tip says so), and TurboHUD only shows it. Before the box the seconds are what the
    stop will need; after it, only the times it took."""
    car, me = state.car, next((player for player in state.players if player.local), None)
    if car is None or me is None or me.pit_seconds is None or state.before_lights_out:
        return []
    in_box = me.in_pit and bool(me.in_box)
    leaving = not me.in_pit or (not in_box and me.pit_stopped > 0)
    jobs, rows = [], []

    def left(seconds, text):
        """`seconds` noted as a job's, and the tail that says so; none once done or on the way out."""
        if leaving or not seconds or seconds < 0.05:
            return ''
        jobs.append(seconds)
        return f'  {text} {seconds:.1f}s'

    if car.fuel_left is not None:
        full = car.fuel_used / car.refuel_rate if car.refuel_rate else None
        rows.append(
            Row(
                f'Fuel {car.fuel_left * 100:.1f}%',
                'medium',
                tail=left(full, 'full in'),
                tail_color='lift',
                level=(car.fuel_left, _level_color(car.fuel_left), 'fuel'),
            )
        )
        margin = fuel_margin(car, state.laps_to_go)
        if margin is not None:
            needed = -margin * car.fuel_per_lap
            enough = ''
            if 0 < needed <= car.fuel_used and car.refuel_rate and not leaving:
                enough = f'  enough in {needed / car.refuel_rate:.1f}s'
            color = 'ahead' if margin >= 0 else 'behind'
            finish = f'Finish {laps_number(margin, sign=True)} laps'
            rows.append(Row(finish, 'medium', color, tail=enough, tail_color='lift'))
    if car.tires_left is not None:
        if car.tire_change >= 1:
            tail, color = '  changed', 'ahead'
        else:
            ahead = car.tire_change_seconds if car.tire_wear > 0 else None
            tail, color = left(car.change_left or ahead, 'change'), 'lift'
        rows.append(
            Row(
                f'Tires {car.tires_left * 100:.0f}%',
                'medium',
                tail=tail,
                tail_color=color,
                level=(car.tires_left, _level_color(car.tires_left), 'tires'),
            )
        )
    if car.health is not None:
        repair = (1 - car.health) / car.repair_rate if car.repair_rate else None
        rows.append(
            Row(
                f'Health {math.ceil(round(car.health * 100, 6))}%',
                'medium',
                tail=left(repair, 'repaired in'),
                tail_color='lift',
                level=(car.health, _level_color(car.health), 'health'),
            )
        )
    if not rows:
        return []  # nothing a stop is for in this event
    if leaving:
        tail, color = f'  stopped {me.pit_stopped:.1f}s', 'text'
    elif jobs:
        tail, color = f'  {"ready in" if in_box else "needs"} {max(jobs):.1f}s', 'lift'
    else:
        tail, color = '  ready', 'ahead'
    rows.insert(
        0, Row(f'Pit stop {me.pit_seconds:.1f}s', 'title', tail=tail, tail_color=color, body=car.body)
    )
    if car.tires_left is not None and len(car.compounds) > 1 and not leaving:
        rows += compound_rows(car)
        if not (state.replay or state.spectating):
            rows.append(Row(PICK_TIRES, 'small'))
    return rows


def pit_lane_row(state):
    """Where the player is in the pit lane ('entry', 'box' or 'exit') and the seconds stood still there, for the Turbo
    style's Pit stop; with pit_stop_rows."""
    me = next(player for player in state.players if player.local)
    if me.in_pit and me.in_box:
        where = 'box'
    else:
        where = 'exit' if not me.in_pit or me.pit_stopped > 0 else 'entry'
    return [Row(where, 'small', right=f'{me.pit_stopped:.1f}')]


PICK_TIRES = 'Stopped: steer left or right to pick'


def compound_rows(car):
    """A row for each of the event's tire compounds (pit_stop_rows): its name, mark and a new set's laps."""
    rows, names = [], tuple(name for name, _limit in car.compounds)
    for index, (name, limit) in enumerate(car.compounds):
        mark = compound_mark(index, names)
        picked = index == car.compound
        rows.append(
            Row(
                name or f'Tires {index + 1}',
                'small',
                'accent' if picked else 'text',
                tail='  picked' if picked else '',
                tail_color='accent',
                middle=f'~{laps_number(limit / car.wear_per_lap)} laps' if car.wear_per_lap else '-',
                middle_color='accent' if picked else 'text',
                tyre=mark[0],
                tyre_color=mark[1],
            )
        )
    return rows


def car_sections(car, laps_to_go=None, speed_unit='kmh'):
    """{section: rows} for fuel, tires and speed; empty where the event has none.
    `laps_to_go` (LapState.laps_to_go) gives the fuel margin to the finish."""
    if car is None:
        return {}
    speed_color = 'lift' if car.lifting else 'text'
    value, unit = (car.kmh / KMH_PER_MPH, 'mph') if speed_unit == 'mph' else (car.kmh, 'km/h')
    # The number at the right of a three-digit slot and the unit after it: the line stays put as the
    # speed changes (asked for by the user on 2026-11-13).
    speed = Row(
        f'{value:.0f}', 'medium', speed_color, tail=f' {unit}', tail_color=speed_color, slot=SPEED_SLOT
    )
    sections = {'speed': [speed], 'pedals': (car.throttle, car.brake)}
    if car.steering is not None:
        sections['steering'] = car.steering  # the bar below the speed (hud.speed_section)
        sections['controller'] = car.controller  # which device TSU has active, for the app
    if car.gear is not None:
        # The gear above the speed (hud.speed_section), in the colour of the rev lights lit: yellow, red near the shift.
        gear_color = gear_colour(rev_share(car.revs))
        gear = shown_gear(car)
        sections['speed'] = [Row(gear, 'big', gear_color), *sections['speed']]
    if car.fuel_left is not None:
        color = {True: 'ahead', False: 'behind', None: 'text'}[car.saving]
        tail = _laps_text(car.fuel_laps) + _balance_text(car)
        sections['fuel'] = [Row(f'Fuel {car.fuel_left * 100:.1f}%', 'medium', tail=tail, tail_color=color)]
    if car.fuel_left is not None:
        margin = fuel_margin(car, laps_to_go)
        if margin is None:
            sections['fuelfinish'] = [Row('Finish -', 'medium')]
        else:
            sections['fuelfinish'] = [
                Row(
                    f'Finish {laps_number(margin, sign=True)} laps',
                    'medium',
                    'ahead' if margin >= 0 else 'behind',
                )
            ]
    levels = {}
    if car.fuel_left is not None:
        margin = fuel_margin(car, laps_to_go)
        levels['fuel'] = (
            car.fuel_left,
            'behind' if margin is not None and margin < 0 else _level_color(car.fuel_left),
        )
    if car.tires_left is not None:
        left = car.change_left
        if left is not None:  # a tire change under way: its seconds left in place of the laps
            sections['tires'] = [
                Row(
                    f'Tires {car.tires_left * 100:.0f}%',
                    'medium',
                    tail=f'  change {left:.1f}s',
                    tail_color='lift',
                )
            ]
        else:
            sections['tires'] = [
                Row(f'Tires {car.tires_left * 100:.0f}%{_laps_text(car.tire_laps)}', 'medium')
            ]
        levels['tires'] = (car.tires_left, _level_color(car.tires_left))
    if car.health is not None:
        effect = car.damage_effect
        color = {'slowed': 'behind', 'downforce': 'lift', None: 'text'}[effect]
        tail = {'slowed': '  slowed', 'downforce': '  less downforce', None: ''}[effect]
        # Rounded up as the game shows it (126 of 500 is 26 %): 0 % only when wrecked.
        shown = math.ceil(round(car.health * 100, 6))
        sections['health'] = [Row(f'Health {shown}%', 'medium', color, tail=tail, tail_color=color)]
        levels['health'] = (car.health, {'slowed': 'behind', 'downforce': 'lift', None: 'ahead'}[effect])
    if car.draft is not None:
        warn = car.draft_downforce_loss >= DRAFT_DOWNFORCE_WARN
        tail = f'  -{car.draft_downforce_loss * 100:.0f}% downforce' if warn else ''
        color = 'draft' if car.draft > 0 else 'text'
        sections['draft'] = [
            Row(f'Draft {car.draft * 100:.0f}%', 'medium', color, tail=tail, tail_color='lift')
        ]
        levels['draft'] = (car.draft, 'draft')
    if car.gear is not None and car.revs is not None:
        share = rev_share(car.revs)
        levels['speed'] = Sectors(rev_lights(share), share)  # below the speed; the share for the dial's ring
    status = car_status_rows(sections, levels)
    if status:
        sections['carstatus'] = status
    if levels:
        sections['levels'] = levels  # {section: (0 to 1, colour)} for the bars below the text
    return sections


DELTA_SLOT = '+00.00'  # the delta's widest number
DRAFT_DOWNFORCE_WARN = 0.05  # downforce lost to the slipstream from which the draft section warns
DRAFT_COUNTS = 0.05  # a draft at least this strong counts as time in a slipstream
DRAFT_CARD_SECONDS = 20  # the race clock up to which the draft section shows the event's settings
DRAFTED_FROM = 0.05  # a car behind drafting at least this strongly shows as drafting you
DRAFTED_FROM_COLOR = '#5ec8ff'  # a car drafting the local player weakly: the draft's cyan
DRAFTED_CLOSE_COLOR = '#ff3b3b'  # ... at full strength (right behind): red
DRAFT_ANGLE_SPARE = 5  # degrees beyond the event's angle still taken as behind (positions lag a little)
_level_color = level_color  # hud.level_color: the level bars' and the Standings' fuel bars' colour


def with_local_time(sections, snapshot, now_struct):
    """`sections` plus the local time once TSU is running (its menus included); while
    TurboHUD waits for the game the clock stays away too."""
    if snapshot.status == WAITING_FOR_GAME:
        return sections
    return {**sections, 'localtime': local_time_rows(now_struct)}


MAX_PLAYER_ROWS = 8  # more players: the leader and those around the local player
MAX_NAME_SHOWN = 18
# Who drafts the player, in the draft section's bigger text: this many letters, so that row fits
# the section's width (2026-11-15).
DRAFTER_NAME_SHOWN = 10
# The lap times' name field: this many letters, a longer name cut with '…' (asked for by the user on
# 2026-11-13, so the list keeps its width whoever joins; its sample in hud.RACE_SECTIONS is as long).
# 18 since 2026-11-15, as the player list's (was 20), so the standings are narrower.
LAP_NAME_SHOWN = MAX_NAME_SHOWN


def ranked(players, hotlapping=False, gates=()):
    """Players in race order: by how far they got (checkpoints passed, a finish
    counting as the next lap's start line), and as far by who got there first. So a
    lapped car that finishes right after the winner (once the winner is in, everyone
    finishes at their next crossing) stays behind the cars on the lead lap, finished or
    not, rather than coming second. Cars that passed the same lines at the same moment, as
    every car at a race's start, by who is nearer the next line (`gates`, the checkpoint
    lines, and each car's position): the grid's order, where TSU's own list order showed
    until the first checkpoint (reported by the user on 2026-11-16). In a hotlapping event
    (qualifying, LapState.hotlapping): by best lap, those without a lap after them in race
    order. In an arena event by TSU's own ranking of it (PlayerState.event_score), those not in it last."""
    if any(getattr(player, 'event_score', None) is not None for player in players):
        scores = [getattr(player, 'event_score', None) for player in players]
        places = {id(p): math.inf if score is None else score.place for p, score in zip(players, scores)}
        return sorted(players, key=lambda player: places[id(player)])
    lines = len(gates)

    def to_next_line(player):
        if not lines or player.position is None:
            return math.inf  # not known: after those that are, in TSU's order
        return _segment_distance(gates[len(player.passed) % lines], player.position)

    def key(player):
        finish = player.finish_time
        if finish is not None:
            # Up to the finish line only: the laps done, and the finish itself.
            reached = sum(len(lap) for lap in player.checkpoints[: player.laps_completed]) + 1
            return (-reached, finish, 0.0)
        passed = player.passed
        return (-len(passed), passed[-1] if passed else 0, to_next_line(player))

    order = sorted(players, key=key)
    if hotlapping:
        bests = {id(player): min(player_lap_times(player), default=None) for player in order}
        place = {id(player): index for index, player in enumerate(order)}
        order.sort(key=lambda p: (bests[id(p)] is None, bests[id(p)] or 0, place[id(p)]))
    return order


def live_gap(ahead, behind, clock, gates):
    """How far (0.1 ms) `behind` is behind `ahead` right now, live like the delta to
    the best lap: how far `behind` is from its last checkpoint to the next (by its
    position and the checkpoint lines `gates`) gives the moment `ahead` was at the same
    place, which is that long before `clock`. None without position or lines, or when
    `ahead` has not passed that place's next checkpoint yet."""
    if behind.position is None or not gates:
        return None
    lines = len(gates)
    first, second = ahead.passed, behind.passed
    k = len(second) - 1
    if k < 0 or len(first) < k + 1:
        return None
    if len(first) == k + 1:
        return _same_stretch_gap(ahead, behind, clock, gates)
    # As in LapState.stretch: a run of lines passed together starts the stretch, and a
    # line at the same spot as the one passed (same time for the car ahead) is skipped.
    start = k
    while start > 0 and second[start] == second[start - 1]:
        start -= 1
    following = k + 1
    while following < len(first) and first[following] == first[k]:
        following += 1
    if following >= len(first) or NO_CHECKPOINT in (first[start], first[following]):
        return None
    end = following
    while end + 1 < len(first) and first[end + 1] == first[following]:
        end += 1
    share = gate_share(
        [gates[i % lines] for i in range(start, k + 1)],
        [gates[i % lines] for i in range(following, end + 1)],
        behind.position,
    )
    there = first[start] + share * (first[following] - first[start])
    return max(round(clock - there), 0)


def _same_stretch_gap(ahead, behind, clock, gates):
    """live_gap while both cars are between the same two checkpoints (the one ahead
    has not reached the next yet): it went from that stretch's first line, at its time
    there, to where it is now; the moment it was where `behind` is now is that share of
    the way. None without its position or when it is not further on."""
    if ahead.position is None:
        return None
    lines = len(gates)
    k = len(behind.passed) - 1
    start = k
    while start > 0 and behind.passed[start] == behind.passed[start - 1]:
        start -= 1
    passed_at = ahead.passed[start]
    if passed_at == NO_CHECKPOINT or clock <= passed_at:
        return None
    back = [gates[i % lines] for i in range(start, k + 1)]
    next_line = [gates[(k + 1) % lines]]
    theirs = gate_share(back, next_line, ahead.position)
    mine = gate_share(back, next_line, behind.position)
    if theirs <= mine or theirs <= 0:
        return None
    there = passed_at + mine / theirs * (clock - passed_at)
    return max(round(clock - there), 0)


def gap(player, me, clock=None, gates=()):
    """`player` against `me`: ('time', 0.1 ms; negative: they are ahead), or ('laps',
    n) a lap or more apart (negative: ahead), or None before a comparison. Live (see
    live_gap) with the race `clock` and the checkpoint lines `gates` where the cars'
    positions are known; otherwise at the last checkpoint both passed."""
    theirs, mine = player.passed, me.passed
    lap_length = len(me.checkpoints[0]) if me.checkpoints and len(me.checkpoints) > 1 else 0
    difference = len(theirs) - len(mine)
    if lap_length and abs(difference) >= lap_length:
        laps = abs(difference) // lap_length
        return ('laps', -laps if difference > 0 else laps)
    common = min(len(theirs), len(mine)) - 1
    if common < 1:
        return None
    if clock is not None:
        they_lead = difference > 0 or difference == 0 and theirs[-1] < mine[-1]
        live = live_gap(player, me, clock, gates) if they_lead else live_gap(me, player, clock, gates)
        if live is not None:
            return ('time', -live if they_lead else live)
    return ('time', theirs[common] - mine[common])


def gap_text(found):
    if found is None:
        return ''
    kind, value = found
    if kind == 'laps':
        return f'{value:+d} L'
    return format_delta(value)


SWAP_HOLD = 0.3  # seconds a new order must last before the player list shows it


class Standings:
    """The player list's order, held steady: a new order shows only once it has lasted
    SWAP_HOLD. While two cars pass each other, or a checkpoint is written a moment late,
    the order can change back and forth within a few reads; then the list keeps the
    order it had and only takes the new one when it stays. A player joining or leaving
    changes the list at once. The gaps next to the names stay live all the time."""

    def __init__(self, hold=SWAP_HOLD):
        self.hold = hold
        self.shown = None  # names in the order shown
        self.pending = None  # a different order, and since when it has lasted
        self.since = 0.0

    def order(self, players, now, hotlapping=False, gates=()):
        """The players in the order to show at monotonic time `now` (by best lap in a
        hotlapping event; `gates`, the checkpoint lines, for cars level: ranked)."""
        current = ranked(players, hotlapping, gates)
        names = tuple(p.name for p in current)
        if self.shown is None or sorted(names) != sorted(self.shown) or len(set(names)) != len(names):
            self.shown, self.pending = names, None
            return current
        if names == self.shown:
            self.pending = None
            return current
        if names != self.pending:
            self.pending, self.since = names, now
        if now - self.since >= self.hold:
            self.shown, self.pending = names, None
            return current
        by_name = {p.name: p for p in current}
        return [by_name[name] for name in self.shown]


def shown_players(players, max_rows=MAX_PLAYER_ROWS, order=None):
    """(position, player) for the rows: everyone, or with more than `max_rows` the
    leader and the players around the local one. `order` is the race order to use
    (Standings.order), by default the current one."""
    order = list(enumerate(ranked(players) if order is None else order, start=1))
    if len(order) <= max_rows:
        return order
    me = next((i for i, (_pos, p) in enumerate(order) if p.local), 0)
    around = max_rows - 1
    first = min(max(me - around // 2, 1), len(order) - around)
    return [order[0]] + order[first : first + around]


PIT_TAIL = '  PIT'
PIT_TAIL_ROOM = '  PIT 00.0s'  # what the player list's sample leaves room for


def _pit_time(player):
    """The time from pit entry to pit exit, for the lists."""
    return f'PIT {player.pit_seconds:.1f}s'


def _pit_bracket(player):
    """The time it stood still, in brackets, or nothing yet."""
    return f'({player.pit_stopped:.2f}s)' if player.pit_stopped >= PIT_STOP_LEAST else ''


def _pit_tail(player):
    """PIT with its timers for the player list, also for a while after the pit exit."""
    if player.pit_seconds is None:
        return PIT_TAIL if player.in_pit else ''
    return f'  {_pit_time(player)} {_pit_bracket(player)}'.rstrip()


# Cars ahead of and behind the local one on the track, below the race's leader (asked for by the
# user on 2026-11-12: 4 and 3 before, then the leader on top and 3 each side).
RELATIVE_AHEAD, RELATIVE_BEHIND = 3, 3
ME_ROW = 1 + RELATIVE_AHEAD  # the local car's row in the player list: below the leader's and those ahead
LAPPING_COLOR = '#ff9a5c'  # in the player list: a car a lap or more ahead in the race (let it by)
LAPPED_COLOR = '#6fb3ff'  # and one a lap or more behind (one being lapped)
FIGURE_SPACE = ' '  # as wide as a digit: lines up the positions' numbers
RELATIVE_SHARE_MOST = 0.99  # a car placed by time alone is at most this far to the next checkpoint


def numbered(position, name, most):
    """'position. name', the number right-aligned for positions up to `most` (' 9.' under '10.')."""
    return f'{str(position).rjust(len(str(most)), FIGURE_SPACE)}. {name}'


def track_gap(player, me, clock=None, gates=(), reference=None):
    """`player` against `me` on the track, whatever laps they are on (asked for by the user on
    2026-11-12): ('time', 0.1 ms; negative: ahead of `me` on the track), or None before a
    comparison. See track_offset."""
    found = track_offset(player, me, clock, gates, reference)
    return found[1] if found is not None else None


_SPLITS = {}  # (name, first pass, laps completed, last lap's end, lap) -> lap_splits: once a lap
_SPLITS_MOST = 512


def lap_splits(player, lap):
    """The times (0.1 ms) from each checkpoint to the next on `player`'s best whole lap of `lap`
    checkpoints (the last one to the next lap's start), or None before a whole lap. Kept until
    the car completes another lap: the player list asks for every car's every frame."""
    laps = player.checkpoints
    first = laps[0][0] if laps and laps[0] else None
    done = player.laps_completed
    ended = laps[done][0] if len(laps) > done and laps[done] else None  # the last lap's end
    key = (player.name, first, player.laps_completed, ended, lap)
    if key not in _SPLITS:
        if len(_SPLITS) > _SPLITS_MOST:
            _SPLITS.clear()
        _SPLITS[key] = _best_splits(player, lap)
    return _SPLITS[key]


def _best_splits(player, lap):
    """lap_splits, worked out."""
    best = None
    for index in range(min(player.laps_completed, len(player.checkpoints) - 1)):
        times, after = player.checkpoints[index], player.checkpoints[index + 1]
        if len(times) != lap or not after:
            continue
        passes = [*times, after[0]]
        if NO_CHECKPOINT in passes or passes[-1] <= passes[0]:
            continue
        if best is None or passes[-1] - passes[0] < best[0]:
            best = (passes[-1] - passes[0], [b - a for a, b in itertools.pairwise(passes)])
    return best[1] if best else None


def track_progress(player, lap, clock=None, gates=(), splits=None):
    """How far `player` has come in checkpoints, with the share of the way to the next: by its
    position between the two lines where it is known, else by the time since it passed the
    last at the pace of `splits` (at most nearly there). None before the first."""
    passed = player.passed
    k = len(passed) - 1
    if k < 0:
        return None
    share = 0.0
    if player.position is not None and gates:
        share = gate_share(gates[k % len(gates)], gates[(k + 1) % len(gates)], player.position)
    elif splits and clock is not None and passed[-1] != NO_CHECKPOINT and splits[k % lap] > 0:
        share = (clock - passed[-1]) / splits[k % lap]
    return k + min(max(share, 0.0), RELATIVE_SHARE_MOST)


def lap_line(state, order, clock, retired=frozenset()):
    """The LapLineView for the race `state` with its players in race `order`: each car where it is on the lap
    (track_progress), or None where there is no lap. A car that has not started yet stands at the start; one that
    finished or is out (`retired`, names) leaves the line, but never the player's own."""
    if not state.on_a_track:
        return None
    lap = lap_length(order, state.gates)
    if lap < 2:
        return None
    come = {}
    for player in order:
        if player.local or not player.finished and player.name not in retired:
            progress = track_progress(player, lap, clock, state.gates, lap_splits(player, lap))
            come[player.name] = progress or 0.0
    mine = next((come[player.name] for player in order if player.local), None)
    cars = []
    for place, player in enumerate(order, 1):
        if player.name not in come:
            continue
        at = come[player.name]
        role = 'other'
        if player.local:
            role = 'me'
        elif place == 1:
            role = 'leader'
        elif mine is not None and not state.hotlapping and mine - at >= lap:
            role = 'lapped'
        cars.append(LineCar(round(lap_share(at, lap, state.gates), 4), place, role, player.in_pit))
    if not cars:
        return None
    on_top = {'lapped': 0, 'other': 1, 'leader': 2, 'me': 3}
    return LapLineView(tuple(sorted(cars, key=lambda car: (on_top[car.role], -car.place))))


def stretch_time(splits, lap, start, end):
    """The time (0.1 ms) from progress `start` to `end` (track_progress) at the pace of `splits`."""
    total, at = 0.0, start
    while at < end - 1e-9:
        step = min(math.floor(at) + 1, end)
        total += splits[math.floor(at) % lap] * (step - at)
        at = step
    return round(total)


def track_offset(player, me, clock=None, gates=(), reference=None):
    """(checkpoints `player` is ahead of `me` on the track, gap) or None (reported by the user on
    2026-11-12: comparing checkpoint times put a car that stopped, or one far slower, minutes
    away and out of order). Both are placed by track_progress, and the whole laps between them
    taken out, so a car is never more than half a lap ahead or behind: one about to be lapped is
    just ahead. The gap, ('time', 0.1 ms; negative: ahead), is how long the car behind takes from
    where it is to the other at its own best lap's pace (else `reference`, the race's best lap's
    splits): a stopped car keeps a sensible gap. On the first lap, before any lap length, as gap."""
    lap = len(me.checkpoints[0]) if me.checkpoints and len(me.checkpoints) > 1 else 0
    if not lap:
        found = gap(player, me, clock, gates)
        if found is None or found[0] != 'time':
            return None
        return -found[1], found
    theirs, mine = lap_splits(player, lap) or reference, lap_splits(me, lap) or reference
    here = track_progress(me, lap, clock, gates, mine)
    there = track_progress(player, lap, clock, gates, theirs)
    if here is None or there is None:
        return None
    ahead = there - here
    ahead -= math.floor(ahead / lap + 0.5) * lap  # within half a lap
    pace = mine if ahead > 0 else theirs
    if pace is None:
        return ahead, None
    seconds = stretch_time(pace, lap, *((here, here + ahead) if ahead > 0 else (there, there - ahead)))
    return ahead, ('time', -seconds if ahead > 0 else seconds)


def relative_players(
    players, me, order=None, clock=None, gates=(), most_ahead=RELATIVE_AHEAD, most_behind=RELATIVE_BEHIND
):
    """(ahead, behind) of `me` on the track: up to `most_ahead` cars in front, the furthest
    first, and up to `most_behind` behind, the nearest first, each as (player, gap), in the
    order they are on the track (track_offset). A car not placed yet (on the grid) counts by race
    `order`. Cars that finished are left out while `me` races."""
    order = list(ranked(players) if order is None else order)
    others = [p for p in order if p is not me and (me.finished or not p.finished)]
    lap = len(me.checkpoints[0]) if me.checkpoints and len(me.checkpoints) > 1 else 0
    fastest = None
    if lap:
        laps = [s for s in (lap_splits(p, lap) for p in order) if s]
        fastest = min(laps, key=sum, default=None)
    offsets = {id(p): track_offset(p, me, clock, gates, fastest) for p in others}
    placed = [p for p in others if offsets[id(p)] is not None]
    ahead = sorted((p for p in placed if offsets[id(p)][0] > 0), key=lambda p: offsets[id(p)][0])
    behind = sorted((p for p in placed if offsets[id(p)][0] <= 0), key=lambda p: -offsets[id(p)][0])
    mine = order.index(me) if me in order else 0
    unknown = [p for p in others if offsets[id(p)] is None]
    ahead += sorted((p for p in unknown if order.index(p) < mine), key=lambda p: -order.index(p))
    behind += sorted((p for p in unknown if order.index(p) > mine), key=order.index)

    def shown(p):
        found = offsets[id(p)]
        return found[1] if found is not None else None

    ahead = [(p, shown(p)) for p in ahead[:most_ahead]]
    behind = [(p, shown(p)) for p in behind[:most_behind]]
    return ahead[::-1], behind


def players_rows(
    players,
    order=None,
    clock=None,
    gates=(),
    watching=False,
    class_tags=(),
    clan_tags=True,
    compounds=None,
    wet=False,
    retired=frozenset(),
    short=False,
    codes=None,
    arrows=None,
    team_tags=False,
    fuel=False,
    wear=True,
):
    """The player list. Racing (asked for by the user on 2026-11-12): the race's leader on top (in a multi-class
    race the leader of the local car's class, class_leader: asked for by the user on 2026-12-09), with the race gap (empty where the leader is the local car or is shown below), then the
    cars around the local one on the track (relative_players), it always in the same row, each with its race
    position, flag, name (in LAPPING_COLOR or LAPPED_COLOR a lap or more apart in the race),
    PIT, its class and place in it in the class's colour (a multi-class race; else its clan
    tag, with `clan_tags`), its tire compound and the gap on the track. `watching`: a
    spectator has no car, so the list is the race order with the gaps to the leader. A car in
    `retired` (Retirements) has DNF in its gap's place. `short` (asked for by players on
    2026-11-15): only the leader, the car ahead, the local car and the car behind (4 rows). `codes` {name: code}:
    each driver by their three-letter code (core.codes; asked for by the user on 2026-12-10), as in the Standings.
    `arrows` {name: (UP or DOWN, began)}: the Standings' overtake arrows (core.arrows), on the same drivers here
    (asked for by the user on 2026-12-12). `fuel`: each car's fuel left as the Standings' bar beside its tire (asked
    for by the user on 2026-12-15). `wear`: the tires left on the compound rings."""
    order = list(ranked(players) if order is None else order)
    if watching or not any(p.local for p in players):
        most = NEARBY_SHORT_ROWS if short else MAX_PLAYER_ROWS
        tyres = {id(p): _tyre_column(p, compounds, wet, wear) for p in players}
        return _standings_rows(players, order, clock, gates, retired, most, codes, arrows, fuel, tyres)
    me = next(p for p in players if p.local)
    positions = {id(p): i for i, p in enumerate(order, start=1)}
    classes = car_classes(order, class_tags)
    colors, places = {}, {}
    if classes:
        places = by_class(order, classes)[1]
        colors = class_colors(set(classes.values()) - {OTHER_CLASS})
    teams = team_colors(order, classes) if team_tags else {}  # as in the Standings (lap_times_rows)
    near = 1 if short else RELATIVE_AHEAD
    ahead, behind = relative_players(players, me, order, clock, gates, near, 1 if short else RELATIVE_BEHIND)
    most = len(order)
    leader = class_leader(order, classes, me)
    listed = {id(p) for p, _found in (*ahead, *behind)} | {id(me)}
    top = []
    if leader is not None and id(leader) not in listed:
        top = [(leader, gap(leader, me, clock, gates))]  # the race gap: laps or time
    rows = [] if top else [Row('', 'small')]
    rows += [Row('', 'small')] * (near - len(ahead))  # the local car stays in its row
    for player, found in [*top, *ahead, (me, None), *behind]:
        tail = _pit_tail(player)
        name = _coded(player.name, codes) or _short_name(player.name, tail)
        race_gap = gap(player, me, clock, gates) if player is not me else None
        laps = race_gap[1] if race_gap is not None and race_gap[0] == 'laps' else 0
        group = classes.get(id(player))
        tag = _tag_column(player, group, colors, clan_tags, team=teams.get(id(player), ''))
        if group is not None and group != OTHER_CLASS and tag.get('tag'):
            tag['tag'] = f"{tag['tag']} P{places[id(player)]}"
        name_color = (
            'accent' if player.local else LAPPING_COLOR if laps < 0 else LAPPED_COLOR if laps > 0 else 'text'
        )
        gap_color = 'text' if found is None or found[1] == 0 else 'behind' if found[1] < 0 else 'ahead'
        rows.append(
            Row(
                numbered(positions[id(player)], name, most),
                'small',
                name_color,
                tail=tail,
                tail_color='lift',
                flag=row_flag(player.flag, player.finished),
                middle=out_text(retired, player.name) or gap_text(found),
                middle_color=SHORTCUT_COLOR if player.name in retired else gap_color,
                **tag,
                **_tyre_column(player, compounds, wet, wear),
                fuel_left=_fuel_column(player) if fuel else None,
                **_arrow(arrows, player.name),
            )
        )
    return rows


SESSION_ROWS = 4  # Session points: the leader, the driver above you, you and the driver below


def fastest_driver(players):
    """The name of the driver with the event's fastest lap so far (player_lap_times), or None before any lap."""
    best = None
    for player in players:
        times = player_lap_times(player)
        if times and (best is None or min(times) < best[0]):
            best = (min(times), player.name)
    return best[1] if best else None


def session_rows(session, players, order, codes=None, everyone=False):
    """The Session points section (backlog item 16): where the drivers stand in the session's points if the event
    ended now (core.session.live_standings), laid out as Nearby cars' short list: the leader, the driver just above
    you, you and the driver just below, each with their place, name, points (and, in green, what this event gives
    them) and the points between them and you. Spectating, with no car of your own, the first four. With `everyone`
    every driver (as many as the Standings show: MAX_LAP_TIME_ROWS). [] without a session of several events."""
    if not worth_showing(session):
        return []
    standings = live_standings(
        session, order if order is not None else ranked(players), fastest_driver(players)
    )
    if not standings:
        return []
    mine = next((index for index, standing in enumerate(standings) if standing.local), None)
    if everyone:
        shown = list(range(min(MAX_LAP_TIME_ROWS, len(standings))))
        if mine is not None and mine not in shown:
            shown[-1] = mine
    elif mine is None:
        shown = list(range(min(SESSION_ROWS, len(standings))))
    else:
        shown = sorted({0, max(mine - 1, 0), mine, min(mine + 1, len(standings) - 1)})
    most = len(standings)
    me = standings[mine] if mine is not None else None
    rows = []
    for index in shown:
        standing = standings[index]
        name = _coded(standing.name, codes) or _short_name(standing.name, '')
        gap = '' if me is None or standing is me else f'{standing.points - me.points:+d}'
        rows.append(
            Row(
                numbered(index + 1, name, most),
                'small',
                'accent' if standing.local else 'text',
                tail=f'  {standing.earned:+d}' if standing.earned else '',
                tail_color='behind' if standing.earned < 0 else 'ahead',
                flag=row_flag(standing.flag),
                middle=f'{standing.points} pts',
                right=gap,
            )
        )
    return rows


def class_leader(order, classes, me):
    """The car Nearby cars puts on top: the first in race `order` of `me`'s class in a multi-class race (`classes`,
    car_classes), else the race's leader; None without cars. A car whose class is not known (OTHER_CLASS) gets
    the race's leader."""
    mine = classes.get(id(me))
    if mine is not None and mine != OTHER_CLASS and mine not in TEAM_TAGS:  # a team's: the race's leader
        return next((p for p in order if classes.get(id(p)) == mine), None)
    return order[0] if order else None


def _short_name(name, tail):
    """The name cut to fit: the section is sized for a full name and the first timer, so the
    PIT bracket takes its room from the name."""
    most = MAX_NAME_SHOWN - max(len(tail) - len(PIT_TAIL_ROOM), 0)
    name = name or '?'
    return name[: most - 1] + '…' if len(name) > most else name


def _coded(name, codes):
    """A driver's three-letter code from `codes` {name: code} (core.codes), its name's first letters where not
    there; None without codes."""
    if codes is None:
        return None
    return codes.get(name) or (name or '?')[:3].upper()


def _arrow(arrows, name):
    """A row's overtake arrow fields (Row.arrow, arrow_since) for the driver `name` from `arrows`; {} for none."""
    found = (arrows or {}).get(name)
    return {'arrow': found[0], 'arrow_since': found[1]} if found else {}


def _standings_rows(
    players,
    order,
    clock,
    gates,
    retired=frozenset(),
    max_rows=MAX_PLAYER_ROWS,
    codes=None,
    arrows=None,
    fuel=False,
    tyres=None,
):
    """The player list in race order (the leader and those around the local player), with
    the gaps to the leader: for a spectator. `tyres`: {id(player): its tire column (_tyre_column)}."""
    me = order[0] if order else None
    rows = []
    most = len(order)
    for position, player in shown_players(players, max_rows, order):
        tail = _pit_tail(player)
        found = gap(player, me, clock, gates) if me is not None and player is not me else None
        rows.append(
            Row(
                numbered(position, _coded(player.name, codes) or _short_name(player.name, tail), most),
                'small',
                'accent' if player.local else 'text',
                tail=tail,
                tail_color='lift',
                flag=row_flag(player.flag, player.finished),
                right=out_text(retired, player.name) or gap_text(found),
                right_color=SHORTCUT_COLOR if player.name in retired else 'text',
                fuel_left=_fuel_column(player) if fuel else None,
                **(tyres or {}).get(id(player), {}),
                **_arrow(arrows, player.name),
            )
        )
    return rows


MAX_LAP_TIME_ROWS = 20  # drivers in the lap times list; more: the leader and those around me


def player_lap_times(player):
    """A player's finished laps, 0.1 ms each: from one pass of the start line (each
    lap's first checkpoint) to the next. Laps with a missed start line are left out."""
    starts = [lap[0] if lap else NO_CHECKPOINT for lap in player.checkpoints[: player.laps_completed + 1]]
    return [
        end - start
        for start, end in itertools.pairwise(starts)
        if NO_CHECKPOINT not in (start, end) and end > start
    ]


def player_current_lap(player, clock):
    """How long `player` has been on its current lap at race `clock`, or None (finished,
    before its first start line, or a missed one)."""
    if player.finished or not player.checkpoints or not player.checkpoints[-1]:
        return None
    start = player.checkpoints[-1][0]
    if start == NO_CHECKPOINT or start > clock:
        return None
    return clock - start


def seconds_to_line(player, clock):
    """Seconds until `player` next crosses the start and finish line at race `clock` (0.1 ms), or None (finished,
    or no lap to go by): from the checkpoint it passed last, as long as it took from that checkpoint to the line on
    its lap before; without one, its lap start and its last lap's time."""
    laps = player.checkpoints
    if player.finished or not laps or not laps[-1] or laps[-1][0] == NO_CHECKPOINT:
        return None
    current = laps[-1]
    last = max(index for index, passed in enumerate(current) if passed != NO_CHECKPOINT)
    if len(laps) >= 2 and last > 0:
        before = laps[-2]
        if last < len(before) and before[last] != NO_CHECKPOINT and current[0] > before[last]:
            return max(current[last] + (current[0] - before[last]) - clock, 0) / UNITS_PER_SECOND
    times = player_lap_times(player)
    if not times:
        return None
    return max(current[0] + times[-1] - clock, 0) / UNITS_PER_SECOND


def seconds_to_finish(state, player):
    """Seconds until `player` finishes the race (the auto director's finish, core.director), or None where not
    known: 0 once finished. Once a car has finished, every other finishes at its next crossing of the line (TSU's
    rule); before, the laps left by the lap limit, and by the time limit, where the lap in which time runs out is the
    last (as laps_to_go); the sooner. None in a race with neither."""
    if player.finished:
        return 0.0
    to_line = seconds_to_line(player, state.clock)
    if to_line is None:
        return None
    if any(other.finished for other in state.players):
        return to_line
    times = player_lap_times(player)
    lap = times[-1] / UNITS_PER_SECOND if times else None
    options = []
    if state.laps_to_finish:
        after = state.laps_to_finish - player.laps_completed - 1  # whole laps after the one it is on
        if after <= 0:
            options.append(to_line)
        elif lap:
            options.append(to_line + after * lap)
    if state.time_limit > 0:
        now, limit = state.clock / UNITS_PER_SECOND, state.time_limit / UNITS_PER_SECOND
        crossing = now + to_line
        if crossing >= limit:
            options.append(to_line)  # time runs out on this lap: its end is the finish
        elif lap:
            options.append(to_line + math.ceil((limit - crossing) / lap) * lap)
    return min(options) if options else None


# Shortcut penalties (asked for by the user on 2026-11-11): TSU slows a car that took a
# shortcut its track defines for some seconds; TurboHUD shows the player's own as an orange box
# counting down, and every driver's as CUT in the lap times.
SHORTCUT_COLOR = '#ff8c1a'  # the box (hud's Section.background) and CUT in the lap times
SHORTCUT_TEXT = '#111111'  # dark text on the orange


# JUMP START shows while TSU's false-start flag is on (the player holds the throttle on the red lights, or as they
# go out, and TSU holds the car), then this many seconds more (asked for by the user on 2026-11-11).
JUMP_START_SHOWN = 1.5


class ShortcutPenalties:
    """Follows when each car's shortcut slowdown began, to count down what is left, and
    which cars TSU gave a false-start penalty (asked for by the user on 2026-11-11)."""

    def __init__(self):
        self._since = {}  # name -> race clock (seconds) when its slowdown began
        self._jumped = {}  # name -> race clock (seconds) when its false-start flag was last seen

    def jump_starts(self, state):
        """The cars whose false-start penalty TSU has on, or had in the last JUMP_START_SHOWN s."""
        now = state.clock / UNITS_PER_SECOND
        for player in state.players:
            if player.jump_start:
                self._jumped[player.name] = now
        self._jumped = {n: t for n, t in self._jumped.items() if 0 <= now - t < JUMP_START_SHOWN}
        return frozenset(self._jumped)

    def left(self, state):
        """{name: seconds left, or None where not known} for the cars TSU slows now."""
        now = state.clock / UNITS_PER_SECOND
        slowed = {p.name for p in state.players if p.shortcut}
        self._since = {name: since for name, since in self._since.items() if name in slowed and since <= now}
        found = {}
        for name in slowed:
            since = self._since.setdefault(name, now)
            length = state.shortcut_seconds
            found[name] = max(length - (now - since), 0.0) if length > 0 else None
        return found


# What the lists show in a car's gap and Last lap columns, in SHORTCUT_COLOR (asked for by the user on
# 2026-11-13; DSQ and AFK on 2026-11-20).
DNF_TEXT = 'DNF'  # retired: TSU's Retired flag, after /retire in the chat
DSQ_TEXT = 'DSQ'  # disqualified: TSU's Disqualified flag
AFK_TEXT = 'AFK'  # idle for over a minute (YELLOW_IDLE_AFTER), not out of the race as TSU has it
# TS.DisabledFlags (found in the game's metadata on 2026-11-20): Permanent 1, Disqualified 2, Wrecked 4,
# Drowned 8, Finished 16, Retired 32. TSU's RaceLogic.RetirePlayer sets Retired for /retire.
DISABLED_DISQUALIFIED = 2
DISABLED_RETIRED = 32
# AFK: slower than this for YELLOW_IDLE_AFTER, and gone as soon as faster (asked for by the user on
# 2026-11-20); km/h as the Speed section shows it. The same both ways, so a car crawling just above it
# does not turn AFK and back every minute.
AFK_KMH = 10.0
AFK_SPEED = AFK_KMH / SPEED_TO_KMH  # game units a second along the car


def out_text(out, name):
    """What the lists show for a car out of the race or idle (Retirements' `out`), else ''.
    `out` may be a set of names (older callers, the preview): DNF for each."""
    if name not in out:
        return ''
    return out.get(name, DNF_TEXT) if isinstance(out, dict) else DNF_TEXT


class Retirements:
    """Which cars the lists mark, and how (asked for by the user on 2026-11-13; changed on
    2026-11-20): DSQ for a car TSU disqualified, DNF for one that retired (/retire in the chat),
    both TSU's own flags on the car (PlayerState.disabled), and AFK for one idle for over a minute:
    not finished, anywhere (the pits too), and slower than AFK_KMH (either way) for YELLOW_IDLE_AFTER
    seconds of race time; going faster than that ends it at once. Before, every idle car showed DNF,
    as TSU's flags were not known."""

    def __init__(self):
        self._slow_since = {}  # name -> race clock (seconds) since when it is that slow
        self._flags = {}  # name -> its disabled flags at the last read, to log a change

    def update(self, state):
        """{name: DSQ_TEXT, DNF_TEXT or AFK_TEXT} for the cars marked now."""
        now = state.clock / UNITS_PER_SECOND
        out, kept = {}, {}
        for player in state.players:
            self._log_flags(player)
            flags = player.disabled or 0
            if flags & DISABLED_DISQUALIFIED:
                out[player.name] = DSQ_TEXT
                continue
            if flags & DISABLED_RETIRED:
                out[player.name] = DNF_TEXT
                continue
            # In the pits too (asked for by the user on 2026-11-20: a driver may stop there and leave the
            # computer): a minute standing is longer than any service.
            if player.finished or len(player.passed) < 2:
                continue  # done, or still on the grid: not idle
            since = self._slow_since.get(player.name)
            speed = player.forward_speed
            if speed is not None:
                if abs(speed) > AFK_SPEED:
                    since = None
                elif since is None or since > now:  # or a new race's clock
                    since = now
            if since is not None:
                kept[player.name] = since
                if now - since >= YELLOW_IDLE_AFTER:
                    out[player.name] = AFK_TEXT
        self._slow_since = kept
        return out

    def _log_flags(self, player):
        """Log a car's disabled flags as they change: what TSU sets on /retire, a kick or a ban."""
        before = self._flags.get(player.name, 0)
        now = player.disabled or 0
        if now != before:
            log.info('player %s: disabled flags %d (were %d)', player.name, now, before)
            self._flags[player.name] = now


def shortcut_rows(state, left, jumped=frozenset()):
    """The player's own penalty: SHORTCUT and the seconds left, else JUMP START (a name in
    `jumped`), or [] without one. With the seconds known, a bar of the share of the penalty left, draining as
    it runs out (asked for by the user on 2026-12-08: Row.level, dark on the orange; the Cockpit's ring)."""
    me = next((p for p in state.players if p.local), None)
    if me is None:
        return []
    if me.name not in left:
        return [Row('JUMP START', 'title', SHORTCUT_TEXT, centred=True)] if me.name in jumped else []
    seconds = left[me.name]
    text = 'SHORTCUT' + (f'  {seconds:.1f} s' if seconds is not None else '')
    length = state.shortcut_seconds
    level = (
        (min(max(seconds / length, 0.0), 1.0), SHORTCUT_TEXT) if seconds is not None and length > 0 else ()
    )
    return [Row(text, 'title', SHORTCUT_TEXT, centred=True, level=level)]


MAX_TAG_SHOWN = 5  # characters of a clan tag in the lap times
# The lap times' tire column (asked for by the user on 2026-11-12, as in F1): each compound a
# letter in a ring of its colour, by its name (compound_mark), or softest first where not read. With one
# compound it is a darker yellow medium. TSU allows 3; 4 and 5 are as the user chose them.
SOFT, MEDIUM, HARD = '#e8352c', '#ffd12e', '#f2f2f2'
COMPOUND_MARKS = {
    1: (('M', '#d4a20f'),),
    2: (('S', SOFT), ('H', HARD)),
    3: (('S', SOFT), ('M', MEDIUM), ('H', HARD)),
    4: (('U', '#9b59d0'), ('S', SOFT), ('M', MEDIUM), ('H', HARD)),
    5: (('X', '#ff6fb5'), ('U', '#9b59d0'), ('S', SOFT), ('M', MEDIUM), ('H', HARD)),
}
# A wet race has one compound, and its track's name says so with one of these in round
# brackets, in any case (asked for by the user on 2026-11-12): every car's ring is then a blue W.
WET_MARK = ('W', '#2f8fff')
WET_MARKERS = ('WET', 'RW', 'QW', 'W')
_WET_MARKER = re.compile(r'\(\s*(?:' + '|'.join(WET_MARKERS) + r')\s*\)', re.IGNORECASE)


def is_wet(track):
    """Whether the track's name marks a wet race: (WET), (RW), (QW) or (W), in any case, such
    as 'Spa (WET)' or 'Monza (rw)'; not a bare 'Wet Hills'."""
    return bool(track) and _WET_MARKER.search(track) is not None


def compound_mark(index, count):
    """(letter, '#rrggbb') for compound `index` of an event with `count` compounds; None
    where the index is not known. `count` may be the compounds' names instead (the event's own,
    'Soft', 'Medium' or 'Hard'), which then tell: an event lists them in any order and may leave
    any out (recorded races had soft, hard, medium, and soft with medium, whose medium showed as
    H: 2026-12-16). Without names they are taken as softest first, and a count not known, or too
    small for the index, as the fewest that hold it."""
    if index is None or index < 0:
        return None
    if isinstance(count, tuple):
        if 1 < len(count) and index < len(count) and all(count):
            return next(m for m in COMPOUND_MARKS[3] if m[0] == count[index][0])
        count = len(count)
    count = max(count or 1, index + 1)
    marks = COMPOUND_MARKS.get(count)
    if marks is None:
        return None
    return marks[index]


OTHER_CLASS = 'Other'  # in a multi-class race, the drivers whose clan tag names no class
# The proximity radar's colours for the classes (asked for by the user on 2026-11-11): none the radar
# already uses (red beside, yellow closing in, grey, white for the player, cyan for the slipstream).
RADAR_CLASS_COLORS = ('#4c8dff', '#3ecf7a', '#b06cff', '#ff6fb5')
# The same in colour-blind friendly colours (asked for by the user on 2026-12-06): Okabe-Ito colours apart from
# each other and from the radar's warnings (orange, yellow) and own car (white). Their own, not hud.COLOUR_BLIND:
# the green is also the "ahead" green, which turns sky blue there.
RADAR_CLASS_BLIND = dict(zip(RADAR_CLASS_COLORS, ('#0072b2', '#009e73', '#cc79a7', '#56b4e9'), strict=True))


def radar_class_colour(colour, colour_blind):
    """A radar class colour (RADAR_CLASS_COLORS) as the radar draws it: in RADAR_CLASS_BLIND's with
    `colour_blind`; None stays None (a car of the local class)."""
    return RADAR_CLASS_BLIND.get(colour, colour) if colour_blind and colour else colour


def radar_class_colors(classes):
    """{class: colour} for the classes in `classes` (car_classes): given out by the class's
    name, so each keeps its colour all race; OTHER_CLASS has none; a team TSU's colour."""
    named = sorted(set(classes.values()) - {OTHER_CLASS} - set(TEAM_TAGS))
    colors = {name: RADAR_CLASS_COLORS[i % len(RADAR_CLASS_COLORS)] for i, name in enumerate(named)}
    return colors | class_colors(set(classes.values()) & set(TEAM_TAGS))  # teams in TSU's colours


def classes_by_speed(state, class_tags, class_order, now):
    """The race's classes from the top down as `class_order` (a core.classorder.ClassOrder) has them now; () in the class
    list's order. TSU's teams are no classes here."""
    if class_order is None or not state.players:
        return ()
    classes = car_classes(state.players, class_tags)
    if set(classes.values()) & set(TEAM_TAGS):
        return ()
    laps = [
        (classes[id(player)], player_lap_times(player))
        for player in state.players
        if classes.get(id(player), OTHER_CLASS) != OTHER_CLASS
    ]
    return class_order.update(laps, state.track, now)


def car_classes(players, class_tags):
    """{id(player): class} for a multi-class race (asked for by the user on 2026-11-11, as
    in WEC or IMSA): the class a driver's clan tag names (one of `class_tags`); for a
    driver without one, the class most drivers tagged with a class have in the same car
    (so a GT3 car is GT3 whoever drives it); OTHER_CLASS for the rest. {} unless at least
    two classes are in the race, and {} when every driver is in the same car: the tags then
    name no classes (reported by the user on 2026-11-13: drivers tagged LMP and GT4, all in
    one car, were split in two). In a team event (PlayerState.team) the teams instead, whatever
    the tags (the user, 2026-12-22: the Standings split by clan tags, not TSU's two teams)."""
    teams = {getattr(player, 'team', 0) for player in players} - {0}  # (a driver of a test may have none)
    if len(teams) >= 2:
        return {id(player): team_tag(player.team) or OTHER_CLASS for player in players}
    if not class_tags:
        return {}
    cars = {player.car for player in players}
    if len(cars) == 1 and '' not in cars:
        return {}
    tagged = {}
    for player in players:
        tag = class_tag(player.tag)
        if tag in class_tags:
            tagged[id(player)] = tag
    by_car = {}  # car -> {class: drivers tagged with it}, in race order
    for player in players:
        if id(player) in tagged and player.car:
            counts = by_car.setdefault(player.car, {})
            counts[tagged[id(player)]] = counts.get(tagged[id(player)], 0) + 1
    named = {}
    for player in players:
        if id(player) in tagged:
            named[id(player)] = tagged[id(player)]
        elif player.car in by_car:
            counts = by_car[player.car]
            named[id(player)] = max(counts, key=counts.get)  # a tie: the class seen first
        else:
            named[id(player)] = OTHER_CLASS
    if len(set(named.values()) - {OTHER_CLASS}) < 2:
        return {}
    return named


def by_class(order, classes, top_down=()):
    """`order` (race order) grouped by class, each in race order, and each player's place in
    its class. The classes come as `top_down` has them (core.classorder: by speed, once the race has shown it), else in
    the class list's order (CLASS_TAGS: Prototype before GT, GT3 before GT4), from the start whoever qualified where (asked
    for by the user on 2026-11-12); a class from the settings file's own list after those, OTHER_CLASS last."""
    found = {}
    for player in order:
        found.setdefault(classes[id(player)], []).append(player)
    rank = class_ranks(top_down)
    rank.update({tag: index for index, tag in enumerate(TEAM_TAGS)})  # teams by TSU's number: Blue, Red, ...
    seen = list(found)
    groups = {
        tag: found[tag]
        for tag in sorted(seen, key=lambda t: (t == OTHER_CLASS, rank.get(t, len(rank)), seen.index(t)))
    }
    grouped, places = [], {}
    for members in groups.values():
        for place, player in enumerate(members, start=1):
            grouped.append(player)
            places[id(player)] = place
    return grouped, places


def _codes(players, driver_codes):
    """{name: three-letter code} of the race's drivers (core.codes.DriverCodes), or None without the option."""
    return driver_codes.codes(p.name for p in players) if driver_codes is not None else None


def lap_times_rows(
    players,
    order=None,
    clock=0,
    class_tags=(),
    cuts=None,
    jumped=frozenset(),
    clan_tags=False,
    columns=LAP_COLUMNS,
    compounds=None,
    wet=False,
    retired=frozenset(),
    watching=False,
    arrows=None,
    now=0.0,
    codes=None,
    session=None,
    points_changes=None,
    team_tags=False,
    wear=True,
    leader_row=True,
    best_gap=False,
    top_down=(),
    grid_places=None,
    hotlap_sectors=None,
    hotlapping=False,
):
    """The lap times list: a heading, then each driver in race order with flag and name,
    their best lap and their last lap (asked for by the user on 2026-11-12; before, the running one) at
    race `clock`. The race's fastest lap is purple, as in F1. Up to MAX_LAP_TIME_ROWS drivers.

    In a multi-class race (car_classes, from the clan tags in `class_tags`) the drivers
    come by class, each class below a line labelled with its name, numbered and with its
    fastest lap purple within the class, and each driver's overall place (P5) in a column
    after the name. `cuts` (ShortcutPenalties.left): CUT and the seconds
    left in orange, in the lap's place, for a driver TSU slows for a shortcut. With `clan_tags`,
    outside a multi-class race, each driver's clan tag in a column after the name (asked for
    by the user on 2026-11-11), cut to MAX_TAG_SHOWN.

    In a multi-class race each class has its colour (class_colors, asked for by the user on
    2026-11-12): its line, and the tag column, which then shows each driver's class: their
    own clan tag, or paler the class their car gives them (car_classes). A driver of no class
    keeps their clan tag there, with `clan_tags`, in the text's colour.

    `columns`: those of LAP_COLUMNS shown (asked for by the user on 2026-11-12): the flag, the
    lap number, the tire compound (compound_mark, of an event with `compounds`), the best lap
    and the last lap (or CUT, PIT); without the best lap, the last lap takes its place.
    `watching` (a replay, or spectating) with the Best column off: the driver holding the fastest
    lap (of their class) has their name in its purple, so who has it still shows (asked for by
    the user on 2026-11-20).

    `arrows` (a core.arrows.PositionArrows): a driver whose place changed has an arrow in their
    number's place for a while (Row.arrow), from monotonic time `now`. `wear`: the tires left on the compound
    rings. `top_down`: the classes' order (by_class). `grid_places` (a core.gridplaces.GridPlaces): where each driver
    started, for the +/- column; `hotlap_sectors` (a core.hotlapsectors.HotlapSectors) for the Sectors column. `hotlapping`: the gaps are
    from each driver's best lap to the fastest (of the class), as places go by that, not by who is ahead on the track. `best_gap` (an option): the Best column says so too, but for the fastest
    lap itself; not while hotlapping with the Gap column on, which says it already."""
    order = list(ranked(players) if order is None else order)
    order_overall = list(order)  # the places points are given by, whatever the classes
    classes = car_classes(order, class_tags)
    places = None
    colors = {}
    # In a multi-class race the number is the place in the class; the overall place goes in a
    # column of its own (asked for by the user on 2026-11-13).
    overall = {id(player): index for index, player in enumerate(order, start=1)} if classes else {}
    if classes:
        order, places = by_class(order, classes, top_down)
        colors = class_colors(set(classes.values()) - {OTHER_CLASS})
    teams = (
        team_colors(order, classes) if team_tags else {}
    )  # one class: drivers sharing a tag, in their colour
    shown = shown_players(players, MAX_LAP_TIME_ROWS, order)
    max_place = max((places or {}).values(), default=len(order)) if places else len(order)
    marks, came = {}, {}  # came: name -> the index of their row with points (points_changes)
    if arrows is not None:
        numbers = places or {id(player): index for index, player in enumerate(order, start=1)}
        marks = arrows.update({player.name: numbers[id(player)] for player in order if player.name}, now)
    bests = {id(player): min(player_lap_times(player), default=None) for player in order}
    fastest = {}
    for player in order:
        group = classes.get(id(player))
        best = bests[id(player)]
        if best is not None and (group not in fastest or best < fastest[group]):
            fastest[group] = best
    show_class, show_overall = 'class' in columns, 'overall' in columns
    # The Points column (asked for by the user on 2026-12-12): in a session of several events, each driver's points
    # for this event and their session total, from the moment they cross the line (core.session.finish_points).
    scored = finish_points(session, order_overall, fastest_driver(players)) if 'points' in columns else {}
    show_points = 'points' in columns and worth_showing(session)
    # And where that would leave them in the session (the user, 2026-12-31), live in every kind of event.
    stands = (
        session_places(session, order_overall, fastest_driver(players)) if SESSION_PLACE in columns else {}
    )
    # In a team battle (capture the flag) each driver's points there (asked for by the user on 2026-12-22); in a session
    # the session's, live, which have them in it (the user, 2026-12-23).
    battle = (
        'points' in columns
        and not show_points
        and any(getattr(player, 'battle_points', None) is not None for player in order)
    )
    show_points = show_points or battle
    # In capture the flag (the user, 2026-12-23): the flag a driver carries in their country's place.
    carried = carried_flags(players)
    sectors = hotlap_sectors.colours if hotlap_sectors is not None and 'sectors' in columns else {}
    started = grid_places.places(class_tags) if grid_places is not None and 'moved' in columns else {}
    rows = [
        Row(
            'Driver',
            'small',
            'accent',
            moved=MOVED_HEADING if started else '',
            sectors='Sectors' if sectors else (),
            middle='Best',
            middle_color='accent',
            right='Last',
            right_color='accent',
            overall='Ovr' if overall and show_overall else '',
            lead='Gap',
            points='Pts' if show_points else '',
            standing=STANDING_HEADING if stands else '',
        )
    ]
    # The gap to the car ahead (asked for by the user on 2026-12-20; to the leader before): in the class in a
    # multi-class race, as the places are, also where the list leaves that car out; at the last checkpoint both
    # passed, so it holds still between them.
    leaders, ahead, last = {}, {}, {}
    for player in order:
        group = classes.get(id(player))
        leaders.setdefault(group, player)
        ahead[id(player)] = last.get(group)
        if player.name not in retired:
            last[group] = player
    best_gap = best_gap and not (hotlapping and 'gap' in columns)
    mine = next((player for player in order if player.local), None)
    if mine is not None and leader_row:  # an option (the user, 2026-12-21)
        # The player's own gap to the leader, over the first place. Also while leading ('-'), so that the list stays
        # where it is as the lead changes.
        group = classes.get(id(mine))
        if hotlapping:
            mine_text = _gap_to_fastest(bests[id(mine)], fastest.get(group)) or '-'
        else:
            mine_text = _gap_to(mine, leaders[group], retired) or '-'
        rows.append(_leader_row(mine_text, columns))
    last_class = None
    said = {}  # the index of a driver's row -> (them, a CUT, JUMP or DNF in a column's place): _event_columns
    for position, player in shown:
        name = player.name or '?'
        name = _coded(player.name, codes) or name  # its three-letter code, F1's way (core.codes)
        if len(name) > LAP_NAME_SHOWN:
            name = name[: LAP_NAME_SHOWN - 1] + '…'
        group = classes.get(id(player))
        if places is not None:
            position = places[id(player)]
        rule = _class_name(group) if group is not None and group != last_class else ''
        last_class = group
        best = bests[id(player)]
        laps_done = player_lap_times(player)
        timed = player.pit_seconds is not None and not player.finished
        plain_pit = player.in_pit and not player.finished and not timed
        bracket = _pit_bracket(player) if timed else ''
        # The last lap, not the running one (asked for by the user on 2026-11-12).
        time_now = format_time(laps_done[-1]) if laps_done else '-'
        cut_text = ''
        if cuts and player.name in cuts:
            left = cuts[player.name]
            cut_text = f'CUT {left:.1f}s' if left is not None else 'CUT'
        elif player.name in jumped:
            cut_text = 'JUMP'  # TSU's false-start penalty (see ShortcutPenalties.jump_starts)
        elif player.name in retired:
            cut_text = out_text(
                retired, player.name
            )  # DNF, DSQ or AFK (Retirements), in the Last lap's place
        holds_fastest = best is not None and best == fastest.get(group)
        pit = _pit_columns(player, columns, timed, plain_pit, bracket) if not cut_text else None
        name_color = 'accent' if player.local else 'text'
        if watching and holds_fastest and 'best' not in columns:  # in the pits too: still theirs
            name_color = SESSION_BEST_COLOR
        rows.append(
            Row(
                numbered(position, name, max_place),
                'small',
                name_color,
                before=f'L{player_lap_number(player)}',
                flag=carried_mark(carried[player.name])
                if player.name in carried
                else row_flag(player.flag, player.finished),
                middle=(best_gap and _gap_to_fastest(best, fastest.get(group))) or format_time(best),
                middle_color=SESSION_BEST_COLOR if holds_fastest else 'text',
                right=cut_text or time_now,
                right_color=SHORTCUT_COLOR if cut_text else _last_lap_colour(laps_done, fastest.get(group)),
                rule=rule,
                rule_color=colors.get(group, '') if rule else '',
                overall=f'P{overall[id(player)]}' if overall and show_overall else '',
                lead=_gap_to_fastest(best, fastest.get(group))
                if hotlapping
                else _gap_to(player, ahead[id(player)], retired),
                lead_color='accent' if player.local else 'text',  # never the name's purple
                own=player.local,
                driver=player.name or '',
                moved=moved_text(started.get(player.name), position) if player.name not in retired else '',
                sectors=sectors.get(player.name, ()),
                standing=standing_text(*stands[id(player)]) if id(player) in stands else '',
                class_color=colors.get(group, '') if group is not None else teams.get(id(player), ''),
                arrow=marks[player.name][0] if player.name in marks else '',
                arrow_since=marks[player.name][1] if player.name in marks else 0.0,
                **_tag_column(player, group, colors, clan_tags, show_class, teams.get(id(player), '')),
                **_tyre_column(player, compounds, wet, wear),
                fuel_left=_fuel_column(player),
                points=_battle_points(player) if battle else _points_column(scored.get(id(player))),
            )
        )
        said[len(rows) - 1] = (player, cut_text)
        if rows[-1].points and points_changes is not None:
            came[player.name] = len(rows) - 1
        if pit:
            rows[-1] = dataclasses.replace(rows[-1], **pit)
    if points_changes is not None:  # when each driver's points came, for their transition
        since = points_changes.update({name: rows[index].points for name, index in came.items()}, now)
        for name, began in since.items():
            rows[came[name]] = dataclasses.replace(rows[came[name]], points_since=began)
    return _event_columns([_only_columns(row, columns) for row in rows], said, columns)


def event_counts(player):
    """What `player` did in an arena event (core.eventcolumns.EventCounts); None in any other or where not read."""
    return getattr(getattr(player, 'event_score', None), 'counts', None)


def _event_columns(rows, said, columns):
    """The Standings' `rows` with the arena event's own columns (core.eventcolumns), where `columns` have them: goals and
    assists, wrecks ... in the lap columns' place, only the first in the narrow view (EVENT_FIRST). `said`: the index of a
    driver's row -> (the driver, the penalty or DNF shown in the last column's place)."""
    if not has_event_columns(columns):
        return rows
    both = EVENT in columns
    counted = {index: event_counts(player) for index, (player, _text) in said.items()}
    kind = next((counts.kind for counts in counted.values() if counts is not None), None)
    names = headings(kind)
    if names is None:
        return rows
    health = both and any(counts is not None and counts.health is not None for counts in counted.values())
    made = []
    for index, row in enumerate(rows):
        fields = {'lead': '', 'right': ''}
        if index in counted:
            counts = counted[index] or EventCounts(kind)
            (one, one_colour), (two, two_colour) = cells(counts)
            text = said[index][1]
            if both:
                fields = {'lead': health_text(counts) if health else '', 'lead_color': 'text'}
                fields.update(right=text or two, right_color=SHORTCUT_COLOR if text else two_colour)
            elif text:
                one, one_colour = text, SHORTCUT_COLOR
            fields.update(middle=one, middle_color=one_colour)
            if counts.out and not row.own:
                fields['color'] = OUT_COLOUR
        elif index == 0:  # the heading
            fields = {'lead': HEALTH if health else '', 'right': names[1] if both else ''}
            fields.update(middle=names[0], middle_color='accent', right_color='accent')
        made.append(dataclasses.replace(row, **fields))
    return made


def _pit_columns(player, columns, timed, plain_pit, bracket):
    """The Standings' columns a pit stop fills, as Row fields; None when not in the pits.

    With the Gap shown (asked for by the user on 2026-12-04), as F1's timing screens do: the Gap
    says PIT, then the time from pit entry to exit (PIT 23.4); the Last lap the time standing in the
    box in brackets; the Best lap stays the best lap. Without the Gap: the Best lap the pit-lane
    time and the Last lap the brackets, as before; with only one of them, both in that one, compact
    (23.4 (4.2)), so a driver showing only the names and one lap still sees the whole stop."""
    if not (timed or plain_pit):  # neither once finished
        return None
    if 'gap' in columns:
        lead = f'PIT {player.pit_seconds:.1f}' if timed else 'PIT'
        fields = {'lead': lead, 'lead_color': 'lift'}
        if bracket:
            fields.update(right=bracket, right_color='lift')
        return fields
    if ('best' in columns) != ('current' in columns):  # one lap column: both times there
        if timed and player.pit_stopped >= PIT_STOP_LEAST:
            text = f'{player.pit_seconds:.1f} ({player.pit_stopped:.1f})'
        else:
            text = _pit_time(player) if timed else 'PIT'
        return {'middle': text, 'middle_color': 'lift', 'right': text, 'right_color': 'lift'}
    fields = {'middle': _pit_time(player), 'middle_color': 'lift'} if timed else {}
    if plain_pit:
        fields.update(right='PIT', right_color='lift')
    elif bracket:
        fields.update(right=bracket, right_color='lift')
    return fields


def _last_lap_colour(laps, fastest):
    """The Standings' Last lap colour for a driver whose timed laps are `laps`, as on F1's timing
    screens (asked for by the user on 2026-12-04): purple while it is the fastest lap of the race (or
    class: `fastest`), green when it is the driver's own best, else yellow (the accent, as the Current
    lap was); 'text' before the first lap. It holds until the driver's next lap, and a purple lap
    turns green as soon as someone else goes faster, as the sectors do."""
    if not laps:
        return 'text'
    last, earlier = laps[-1], laps[:-1]
    if earlier and last >= min(earlier):
        return 'accent'
    return SESSION_BEST_COLOR if fastest is not None and last <= fastest else PERSONAL_BEST_COLOR


TYRE_LEFT_STEPS = 40  # how finely the tires left are drawn round the ring: a row changes only every 2.5 %


def _tyre_column(player, compounds, wet=False, wear=True):
    """The tire column's letter and colour for `player` (compound_mark; WET_MARK on a wet
    track), and with `wear` (the section's Tire wear option) how much of its tires it has left, for the
    ring (Row.tyre_left); nothing if unknown."""
    mark = WET_MARK if wet else compound_mark(player.compound, compounds)
    if not mark:
        return {}
    left = getattr(player, 'tires_left', None) if wear else None
    left = None if left is None else round(left * TYRE_LEFT_STEPS) / TYRE_LEFT_STEPS
    return {'tyre': mark[0], 'tyre_color': mark[1], 'tyre_left': left}


def _points_column(scored):
    """The Standings' Points column for a driver who has finished, or is in an arena event: their session total and, in
    brackets, this event's points ('63 (+25)'); '' before they finish or outside a session."""
    if scored is None:
        return ''
    gain, total = scored
    return f'{total} ({gain:+d})'


def _battle_points(player):
    """The Standings' Points column in a team battle: the driver's points there ('' where not read)."""
    points = getattr(player, 'battle_points', None)
    return '' if points is None else str(points)


def _fuel_column(player):
    """How much fuel `player` has left for the Standings' Fuel column and Nearby cars' (Row.fuel_left), in the tire rings'
    steps; None without fuel in the event or not read."""
    left = getattr(player, 'fuel_left', None)
    return None if left is None else round(left * TYRE_LEFT_STEPS) / TYRE_LEFT_STEPS


def _only_columns(row, columns):
    """`row` of the lap times without the columns not in `columns` (LAP_COLUMNS)."""
    changes = {}
    if 'flag' not in columns:
        changes['flag'] = ''
    if 'lap' not in columns:
        changes['before'] = ''
    if 'tyre' not in columns:
        changes['tyre'] = ''
    if 'moved' not in columns and row.moved:
        changes['moved'] = ''
    if 'sectors' not in columns and row.sectors:
        changes['sectors'] = ()
    if 'fuel' not in columns and row.fuel_left is not None:
        changes['fuel_left'] = None
    if 'points' not in columns and row.points:
        changes['points'] = ''
    if 'gap' not in columns:
        changes['lead'] = ''
    best, current = 'best' in columns, 'current' in columns
    if not best and current:  # the current lap in the best lap's place
        changes.update(middle=row.right, middle_color=row.right_color, right='')
    elif not best:
        changes.update(middle='', right='')
    elif not current:
        changes['right'] = ''
    return dataclasses.replace(row, **changes) if changes else row


def standings_section(
    section, columns=LAP_COLUMNS, clan_tags=True, classes=True, used=None, codes=False, leader=True
):
    """The standings section (hud.RACE_SECTIONS' laptimes) made for the columns the player
    shows, so its box is only as wide as those need (asked for by the user on 2026-11-15:
    unticking a column left its room). Without classes no overall place; without classes and
    clan tags no tag column. `used`: the optional columns (StandingsRoom.OPTIONAL) the event in
    view has; the others get no room either (None: room for all). `codes`: the drivers named by their
    three-letter codes, room for the widest (CODE_ROOM), not for a whole name."""
    drop = {}
    # `used` knows the event: a team event's teams group the list with the Classes option off too.
    if 'overall' not in columns or (not classes if used is None else 'overall' not in used):
        drop['overall'] = ''
    if not clan_tags and not (classes and 'class' in columns) if used is None else 'tag' not in used:
        drop['tag'] = ''
    if used is not None and 'fuel' not in used:
        drop['fuel_left'] = None
    # The Points column only where the event in view is a session of several events (StandingsRoom): its room is
    # added then, never in a layout made without one.
    with_points = 'points' in columns and used is not None and 'points' in used
    # And the +/- column's only where the places on the grid are known (off at first, so in no layout made without it).
    if 'moved' in columns and used is not None and 'moved' in used:
        drop['moved'] = MOVED_SAMPLE
    if (
        SESSION_PLACE in columns and used is not None and 'standing' in used
    ):  # and the Session column's in a session
        drop['standing'] = STANDING_SAMPLE
    if 'sectors' in columns and used is not None and 'sectors' in used:  # and the Sectors' while hotlapping
        drop['sectors'] = 'Sectors'
    samples = tuple(
        tuple(
            _with_points(
                dataclasses.replace(_only_columns(_sample_fastest(row, columns), columns), **drop),
                with_points,
            )
            for row in sample
        )
        for sample in section.samples
    )
    if has_event_columns(columns):  # room for those of any arena event, so the box is as wide in each
        health = used is not None and 'health' in used
        samples = tuple(
            tuple(
                _with_event(row, columns, EVENT_ROOM[at] if at < len(EVENT_ROOM) else ROOM_BELOW, health)
                for at, row in enumerate(sample)
            )
            for sample in samples
        )
    if codes:
        samples = tuple(tuple(with_code_room(row) for row in sample) for sample in samples)
    if 'gap' not in columns and ('best' in columns) != ('current' in columns):
        # One lap column and no Gap: a pit stop's two times there (_pit_columns), its room kept.
        samples = tuple(_with_compact_pit(sample) for sample in samples)
    if (
        leader
    ):  # room for the player's own gap to the leader, over the first place (the Leader row, an option)
        samples = tuple((*sample[:1], _leader_row('+00.000', columns), *sample[1:]) for sample in samples)
    return dataclasses.replace(section, samples=samples)


STANDING_SAMPLE = (
    'P20 +10'  # the Session column's: the room of two figures for each number (hud.standing_width)
)
MOVED_SAMPLE = '+10'  # the +/- column's: every number has the room of two figures (hud.moved_width)
POINTS_SAMPLE = (
    '999 (+50)'  # the Points column's widest: a total of three figures, a table's most seen for a win
)


def _with_points(row, shown):
    """A Standings sample row with room for the Points column where it is `shown`: 'Pts' on the head row (its text
    'Driver'), the widest points on a driver's."""
    if not shown:
        return row
    return dataclasses.replace(row, points='Pts' if row.text == 'Driver' else POINTS_SAMPLE)


def _with_event(row, columns, room, health):
    """A Standings sample row with room for an arena event's `columns`, as wide as the texts `room`; `health`: also a deathmatch's."""
    at = 0 if row.text == 'Driver' else 1
    fields = {'middle': room[0], 'middle_color': 'text' if at else 'accent'}
    if EVENT in columns:
        fields.update(right=room[1], lead=HEALTH_ROOM[at] if health else '')
    return dataclasses.replace(row, **fields)


COMPACT_PIT_SAMPLE = '00.0 (0.0)'  # the widest of a pit stop's two times in one column


def _with_compact_pit(sample):
    """A sample whose third row (its second driver) has the compact pit times in its lap column."""
    if len(sample) < 3:
        return sample
    row = sample[2]
    pit = dataclasses.replace(row, middle=COMPACT_PIT_SAMPLE, middle_color='text')
    return (*sample[:2], pit, *sample[3:])


def _sample_fastest(row, columns):
    """A sample row of the fastest lap's holder with its name purple where the Best column is off,
    as while watching (lap_times_rows), so move mode shows that look too."""
    if 'best' not in columns and row.middle_color == SESSION_BEST_COLOR:
        return dataclasses.replace(row, color=SESSION_BEST_COLOR)
    return row


def _class_name(group):
    """A class's label in the lap times: its code as the registry writes it ('GrT')."""
    return group if group == OTHER_CLASS else shown_code(group)


def _leader_row(text, columns):
    """The Standings' row with the player's own gap to the leader, `text`: in the Gap column, and without that column
    right after its name, whatever the columns shown (asked for by the user on 2026-12-20)."""
    if 'gap' in columns:
        return Row(LEADER_LABEL, 'small', 'accent', lead=text, lead_color='accent')
    return Row(LEADER_LABEL, 'small', 'accent', tail=f'  {text}', tail_color='accent', across=True)


def _gap_to(player, other, retired=frozenset()):
    """`player`'s gap to `other`, a car ahead, for the standings: '+12.345' or '+1 L'; nothing without one
    (None, or the player itself), for a car out of the race, or before both passed a checkpoint."""
    if other is None or player is other or player.name in retired:
        return ''
    return gap_text(gap(player, other))


def _gap_to_fastest(best, fastest):
    """How far a driver's `best` lap is from the `fastest` (0.1 ms), for the standings (asked for by the user on
    2026-12-31): '+0.123'; nothing for the fastest themselves or without a lap."""
    return '' if best is None or fastest is None or best <= fastest else format_delta(best - fastest)


TEAM_COLOURS = tuple(
    category.color for category in CATEGORIES
)  # the class colours: no classes in such a race


def team_colors(players, classes=None):
    """{id(player): '#rrggbb'} for the drivers who share a clan tag with another (asked for by the user on 2026-12-12:
    team colours in a race of one class). TSU's tag is letters and digits (the brackets are its own), compared in any
    case. A tag keeps its colour from race to race (from the tag itself; the next free one where two teams would
    share it); a driver whose tag nobody else has, none. {} in a multi-class race (`classes`): the classes' colours."""
    if classes:
        return {}
    teams = {}
    for player in players:
        tag = (player.tag or '').strip().casefold()
        if tag:
            teams.setdefault(tag, []).append(player)
    colors, taken = {}, set()
    for tag in sorted(tag for tag, members in teams.items() if len(members) > 1):
        start = zlib.crc32(tag.encode()) % len(TEAM_COLOURS)
        free = [TEAM_COLOURS[(start + step) % len(TEAM_COLOURS)] for step in range(len(TEAM_COLOURS))]
        color = next((color for color in free if color not in taken), TEAM_COLOURS[start])
        taken.add(color)
        colors.update({id(player): color for player in teams[tag]})
    return colors


FLAG_OF_SOMEONE = '#FFFFFF'  # a carried flag whose team is not known (more than two teams)


def carried_flags(players):
    """{name: '#rrggbb'} of each driver carrying a flag in a team battle (PlayerState.carrying_flag), in the colour of
    the flag: with two teams the other team's (TSU's colour), else white. For the small flag over their name above the car
    (asked for by the user on 2026-12-22)."""
    teams = {player.team for player in players} - {0}
    found = {}
    for player in players:
        if player.carrying_flag:
            other = teams - {player.team} if len(teams) == 2 and player.team in teams else set()
            found[player.name] = (
                class_colors({team_tag(other.pop())}).popitem()[1] if other else FLAG_OF_SOMEONE
            )
    return found


def name_labels(players, order=None, class_tags=(), team_tags=True):
    """{name: (place, colour or '')} for the names above the cars (core.carnames), as the Standings have them: the place
    (in the class in a multi-class race), and the class's colour, else the clan's with `team_tags`. `order`: the names
    in the order the Standings show; None: the race's."""
    ranks = {name: rank for rank, name in enumerate(order or ())}
    if len(ranks) == len(players) and all(player.name in ranks for player in players):
        ordered = sorted(players, key=lambda player: ranks[player.name])
    else:
        ordered = list(ranked(players))
    classes = car_classes(ordered, class_tags)
    if classes:
        ordered, places = by_class(ordered, classes)
        by_name = class_colors(set(classes.values()) - {OTHER_CLASS})
        colors = {key: by_name.get(group, '') for key, group in classes.items()}
    else:
        places = {id(player): place for place, player in enumerate(ordered, start=1)}
        colors = team_colors(ordered) if team_tags else {}
    return {player.name: (places[id(player)], colors.get(id(player), '')) for player in ordered}


def _tag_column(player, group, colors, clan_tags, show_class=True, team=''):
    """The tag column's text and colour for `player` of class `group` (None outside a
    multi-class race): see lap_times_rows. Without `show_class` (its column turned off, asked
    for by the user on 2026-11-15) no class there; the class lines still divide the list. `team`: the colour of its
    team (team_colors) outside a multi-class race, for its tag."""
    own = (player.tag or '').strip()
    if group is None or group == OTHER_CLASS:
        if not clan_tags:
            return {'tag': ''}
        return {'tag': own[:MAX_TAG_SHOWN], 'tag_color': team} if team else {'tag': own[:MAX_TAG_SHOWN]}
    if (
        group in TEAM_TAGS
    ):  # a team event: the bar and the team's block say the team; the clan tag in its colour
        return {'tag': own[:MAX_TAG_SHOWN], 'tag_color': colors[group]} if clan_tags and own else {'tag': ''}
    if not show_class:
        return {'tag': ''}
    if class_tag(own) == group:
        return {'tag': own[:MAX_TAG_SHOWN], 'tag_color': colors[group]}
    return {'tag': shown_code(group), 'tag_color': paler(colors[group])}


def player_lap_number(player):
    """The lap `player` is on, counted from 1; once finished, the laps it drove."""
    return player.laps_completed if player.finished else player.laps_completed + 1


BLUE_FULL = 0.5  # seconds: this close or closer, the flag is fully visible
BLUE_FAINT = 0.2  # the flag's opacity at BLUE_FROM: faint, but visible


def blue_flag(players, now, within=BLUE_FROM):
    """Seconds until the nearest car about to lap the local player reaches them (lapping_car), or None."""
    return lapping_car(players, now, within)[0]


def blue_flag_rows(lapper, order):
    """The blue flag's two rows: the place and the name of the car coming (a player's wish, 2026-12-15)."""
    place = next((index for index, player in enumerate(order, 1) if player.name == lapper.name), None)
    return [
        Row(f'P{place}' if place is not None else '', 'title', BANNER_TEXT, centred=True),
        Row(shown_name(lapper.name), 'small', BANNER_TEXT, centred=True),
    ]


def lapping_car(players, now, within=BLUE_FROM):
    """(seconds, player): the nearest car that is about to lap the local player and how long until it
    reaches them on the track, or (None, None) when no such car is `within` that many seconds. `now`
    is the race clock.

    A car is about to lap the local player when it is ahead in the race but behind on
    the track: it has passed more checkpoints, and the difference, taken round a lap, is
    more than half a lap (so it is nearer behind than ahead). Exactly whole laps ahead,
    it stands at the local player's last checkpoint: behind if it got there after the
    local player, else already past (driving just ahead), which is no flag. Any
    car counts, not only the leader. The gap is how much later it passed the checkpoint
    it last passed than the local player did; once the local player has passed the next
    one and it has not, the gap is at least the time since then, so the flag fades as it
    falls back. When it passes, it is a little ahead on the track and the flag goes."""
    me = next((p for p in players if p.local), None)
    if me is None or me.finished or me.in_pit:
        return None, None
    lap_length = next((len(p.checkpoints[0]) for p in players if len(p.checkpoints) > 1), 0)
    if lap_length < 2:
        return None, None  # no lap completed by anyone yet: nobody can lap anybody
    mine = me.passed
    nearest = lapper = None
    for player in players:
        if player.local or player.finished or player.in_pit:
            continue
        theirs = player.passed
        ahead = len(theirs) - len(mine)
        rest = ahead % lap_length
        if ahead <= 0 or not (rest > lap_length // 2 or rest == 0):
            continue
        same = len(theirs) - 1 - -(-ahead // lap_length) * lap_length  # my index for their last checkpoint
        if same < 0 or NO_CHECKPOINT in (theirs[-1], mine[same]):
            continue
        units = theirs[-1] - mine[same]
        if units < 0:
            # It got to that checkpoint before the local player: it is already past,
            # driving just ahead (a whole lap ahead in count, but in front on the track).
            continue
        if same + 1 < len(mine) and mine[same + 1] != NO_CHECKPOINT:
            units = max(units, now - mine[same + 1])
        seconds = units / UNITS_PER_SECOND
        if seconds <= within and (nearest is None or seconds < nearest):
            nearest, lapper = seconds, player
    return nearest, lapper


def blue_flag_opacity(seconds, within=BLUE_FROM):
    """How visible the blue flag is (0 to 1) for a car `seconds` behind, from `within`: BLUE_FAINT at
    BLUE_FROM, rising evenly to 1 at BLUE_FULL; None (no flag) without a car."""
    if seconds is None or seconds > within:
        return None
    share = min(max((within - seconds) / max(within - BLUE_FULL, 1e-6), 0.0), 1.0)
    return BLUE_FAINT + (1 - BLUE_FAINT) * share


# Yellow flags (asked for by the user on 2026-11-11, as in F1, DTM or GT racing), from what a
# recording showed TSU keeps of every car, online too: the surface under each wheel, the speed
# along the car, and how often it was put back on the track. TSU has no flags of its own.
YELLOW_OFF_GRIP = 0.9  # where the surfaces' layers are not known: all four wheels on less grip are off
YELLOW_OFF_FOR = 0.5  # seconds off the track before it counts
YELLOW_SLOW = 8.0  # game units a second along the car (about 29 km/h; racing: 20 to 60): slow
YELLOW_SLOW_FOR = 1.0
YELLOW_STOPPED = 1.0  # this slow either way (on the track or off it): stopped
YELLOW_STOPPED_FOR = 2.0
YELLOW_BACKWARDS = -1.0  # this fast backwards: spun, or facing the wrong way
YELLOW_BACKWARDS_FOR = 0.3
YELLOW_WRECKED_FOR = 0.0  # a car that lost all its hit points (damage on) counts at once
YELLOW_WRONG_WAY = 0.5  # moving this share of its speed or more against the race (60 degrees off or more) ...
YELLOW_WRONG_WAY_FOR = 1.5  # ... faster than YELLOW_SLOW, this many seconds: driving the wrong way
YELLOW_RESPAWN_FOR = 3.0  # seconds a car put back on the track counts as an incident
YELLOW_CLEAR_AFTER = 3.0  # seconds the flag stays once the car is back on the track and up to speed
# A car slower than YELLOW_SLOW this many seconds is idle: its driver left the race or walked
# away, and it gets no flag. Seen by the user on 2026-11-12: a car left on the track kept the
# yellow flag out for the rest of the race. It counts again once faster than YELLOW_SLOW.
YELLOW_IDLE_AFTER = 60.0
# A car further from where it was than it can drive (game units: YELLOW_JUMP_LEAST, or YELLOW_JUMP_SPEED a
# second of race time) jumped: put back on the track, or a replay jumped. The way the race goes is then
# looked up for it on the whole track, not near the point it was at before: near that point, a part of
# the track running close by the other way could be taken (reported by the user on 2026-11-13: drivers
# shown as driving the wrong way after a recording was started again).
YELLOW_JUMP_LEAST = 30.0
YELLOW_JUMP_SPEED = 150.0  # about 540 km/h: faster than any car drives
# Hazard ahead (asked for by the user on 2026-11-11, instead of an automatic full course yellow,
# which a car left by a player who quit or lost the connection would set off for everyone): only
# this player's HUD warns, while a stopped car on the tarmac, or one going the wrong way, is a few
# seconds ahead on the road. A car parked on the grass is no hazard.
HAZARD_KINDS = {'stopped': 'CAR STOPPED AHEAD', 'wrong way': 'WRONG WAY AHEAD'}
HAZARD_SECONDS = 5.0  # this far ahead at the player's speed ...
HAZARD_LEAST_SPEED = (
    15.0  # ... taken as at least this fast (game units a second), so a slow car still sees it
)
HAZARD_SHOWN_FOR = 2.0  # seconds a warning stays at least, so it never blinks
YELLOW_ROWS = 3  # incidents listed at most
YELLOW_COLOR = '#ffd400'  # the flag: the section's background (hud's Section.background) and the map's ring
YELLOW_TEXT = '#111111'  # its text, dark on the yellow (asked for by the user on 2026-11-11)
# What happened, most serious first: the one shown when several hold.
YELLOW_KINDS = ('wrecked', 'stopped', 'wrong way', 'spun', 'respawned', 'off track', 'slow')


@dataclass(frozen=True)
class Incident:
    """A car the yellow flag is out for: `kind` one of YELLOW_KINDS, in `sector` (0 for the
    first; None where the track's sectors are not known). The flag is always a plain yellow,
    a stopped car too (asked for by the user on 2026-11-11: no double yellow)."""

    name: str
    kind: str
    sector: int | None


def car_sector(player, starts, passed=None):
    """The sector (index into `starts`, see sector_starts) the car is in, or None.
    `passed`: the checkpoint it is past where that is known otherwise (where it is on the
    road, TrackMap.gate_at), else the last one it crossed in its lap."""
    if not starts:
        return None
    if passed is None:
        if not player.checkpoints:
            return None
        passed = len(player.checkpoints[-1]) - 1  # the last checkpoint passed in its lap
    sector = 0
    for index, start in enumerate(starts):
        if start <= passed:
            sector = index
    return sector


class YellowFlags:
    """Follows every car through the race (the local one too, asked for by the user on
    2026-11-11: the driver who caused a flag sees it) to give its incidents: wrecked (all hit
    points lost, asked for by the user on 2026-11-11), stopped, driving the wrong way (against
    the race, asked for by the user on 2026-11-11; only once the track map knows the track, see
    update), spun (going backwards along the car), put back on the track, all four wheels on
    the grass (trackmap.off_the_track), or slow, each once it has held a moment; an incident ends YELLOW_CLEAR_AFTER seconds after the car is
    back on the track and up to speed. Not for a car in the pits, one that finished, before it has passed
    its first checkpoint (the grid), or an idle one (slower than YELLOW_SLOW for YELLOW_IDLE_AFTER, until
    it is faster again). Times go by the race clock."""

    HOLD: typing.ClassVar[dict] = {
        'wrecked': YELLOW_WRECKED_FOR,
        'stopped': YELLOW_STOPPED_FOR,
        'wrong way': YELLOW_WRONG_WAY_FOR,
        'spun': YELLOW_BACKWARDS_FOR,
        'off track': YELLOW_OFF_FOR,
        'slow': YELLOW_SLOW_FOR,
    }

    def __init__(self):
        self._cars = {}  # name -> {'since': {condition: since}, 'kind', 'until', 'spawns', 'respawn_until'}
        self._hazard = None  # ((heading, Incident), race time it was last seen): see hazard
        self._clock = None  # the race clock (seconds) at the last update

    def reset(self):
        """Forget every car: while turned off, nothing was followed."""
        self._cars = {}
        self._hazard = None

    def hazard(self, state, incidents, road_ahead):
        """The hazard ahead of the local player: (heading, Incident) or None. `road_ahead(a,
        b)` is how far b is ahead of a on the road (core.trackmap.TrackMap.road_ahead), None
        while not known. A warning stays HAZARD_SHOWN_FOR seconds at least."""
        now = state.clock / UNITS_PER_SECOND
        me = next((p for p in state.players if p.local), None)
        found = None
        if me is not None and me.position is not None and not me.in_pit and road_ahead is not None:
            speed = max(me.forward_speed or 0.0, HAZARD_LEAST_SPEED)
            by_name = {p.name: p for p in state.players}
            best = None
            for incident in incidents:
                car = by_name.get(incident.name)
                if incident.kind not in HAZARD_KINDS or car is None or car.position is None:
                    continue
                if car.local:
                    continue  # the player's own car is no hazard ahead of them
                if incident.kind == 'stopped' and not on_tarmac(car):
                    continue  # parked on the grass: in no one's way
                distance = road_ahead(me.position, car.position)
                if distance is None or distance > speed * HAZARD_SECONDS:
                    continue
                if best is None or distance < best[0]:
                    best = (distance, incident)
            if best is not None:
                found = (HAZARD_KINDS[best[1].kind], best[1])
        kept = self._hazard
        if found is not None:
            self._hazard = (found, now)
            return found
        if kept is not None and 0 <= now - kept[1] < HAZARD_SHOWN_FOR:
            return kept[0]
        self._hazard = None
        return None

    def update(self, state, heading=None, gate_at=None):
        """The incidents now, most serious first (a tuple of Incident). `heading(position,
        hint)` gives the way the race goes there and a hint for the car's next look (as
        core.trackmap.TrackMap.heading), or None where it is not known; without it no car
        is driving the wrong way. `gate_at(point, gates)` (TrackMap.gate_at): the checkpoint
        a point of the learnt road is past, so an incident's sector is where the car is, not
        where it last crossed a line (reported by the user on 2026-11-11: a car driving
        backwards kept the sector it turned round in)."""
        now = state.clock / UNITS_PER_SECOND
        if self._clock is not None and now < self._clock - 1.0:
            # The clock went back: a replay started again or rewound, or a new race. What was kept
            # of the cars (where on the track each was, its incidents) belongs to another moment.
            self._cars.clear()
        elapsed = now - self._clock if self._clock is not None and now >= self._clock else None
        self._clock = now
        starts = sector_starts(len(state.gates), state.sector_lines) if state.gates else ()
        found, seen = [], set()
        for player in state.players:  # the local car too: its driver sees the flag it caused (the user)
            seen.add(player.name)
            car = self._cars.setdefault(
                player.name, {'since': {}, 'kind': None, 'until': None, 'spawns': None}
            )
            look = None
            if _jumped(car.get('at'), player.position, elapsed):
                car.pop('hint', None)  # looked up on the whole track again
                car['since'].pop('wrong way', None)
            car['at'] = player.position or car.get('at')
            if heading is not None and player.position is not None:
                look = heading(player.position, car.get('hint'))
                if look is not None:
                    car['hint'] = look[1]
            kind = self._kind(car, player, now, look)
            if kind is not None:
                car['kind'], car['until'] = kind, now + YELLOW_CLEAR_AFTER
            elif car['until'] is not None and (
                now >= car['until'] or now < car['until'] - YELLOW_CLEAR_AFTER * 4
            ):
                car['kind'] = car['until'] = None  # back up to speed (or the clock went back: a new race)
            if car['kind'] is not None:
                passed = gate_at(look[1], state.gates) if look is not None and gate_at is not None else None
                found.append(Incident(player.name, car['kind'], car_sector(player, starts, passed)))
        for name in set(self._cars) - seen:
            del self._cars[name]  # left the race
        return tuple(sorted(found, key=lambda incident: YELLOW_KINDS.index(incident.kind)))

    def _kind(self, car, player, now, look=None):
        """The most serious incident that holds for the car now, or None."""
        spawns = player.spawns
        if spawns is not None and car['spawns'] is not None and spawns > car['spawns']:
            car['respawn_until'] = now + YELLOW_RESPAWN_FOR
        car['spawns'] = spawns
        if player.in_pit or player.finished or len(player.passed) < 2:
            car['since'].clear()
            car['slow_since'] = None  # a long stop in the pits or the countdown is not idle
            return None
        speed, grips = player.forward_speed, player.wheel_grips
        if self._idle(car, player.name, speed, now):
            car['since'].clear()
            car['respawn_until'] = None
            return None
        holds = {
            'wrecked': player.wrecked,
            'stopped': speed is not None and abs(speed) < YELLOW_STOPPED,
            'wrong way': self._wrong_way(player, look),
            'spun': speed is not None and speed < YELLOW_BACKWARDS,
            'off track': off_the_track(grips, player.wheel_layers),
            'slow': speed is not None and speed < YELLOW_SLOW,
        }
        since = car['since']
        for condition, holding in holds.items():
            if not holding:
                since.pop(condition, None)
            elif condition not in since or since[condition] > now:
                since[condition] = now
        if car.get('respawn_until') is not None and now < car['respawn_until']:
            respawned = True
        else:
            respawned, car['respawn_until'] = False, None
        for kind in YELLOW_KINDS:
            if kind == 'respawned':
                if respawned:
                    return kind
            elif kind in since and now - since[kind] >= self.HOLD[kind]:
                return kind
        return None

    @staticmethod
    def _idle(car, name, speed, now):
        """Whether the car has been slower than YELLOW_SLOW (either way) for YELLOW_IDLE_AFTER
        seconds. Only going faster than that starts the count again: a car rolled a few
        metres, or nudged by another, stays idle. A speed not read changes nothing."""
        if speed is not None:
            if abs(speed) >= YELLOW_SLOW:
                car['slow_since'] = None
            elif car.get('slow_since') is None or car['slow_since'] > now:  # or a new race's clock
                car['slow_since'] = now
        since = car.get('slow_since')
        idle = since is not None and now - since >= YELLOW_IDLE_AFTER
        if idle != car.get('idle', False):
            car['idle'] = idle
            log.info('yellow flags: %s %s', name, 'idle, no flag' if idle else 'racing again')
        return idle

    @staticmethod
    def _wrong_way(player, look):
        """Whether the car moves against the race: faster than YELLOW_SLOW, at least
        YELLOW_WRONG_WAY of its speed against the way the race goes where it is (`look`,
        from TrackMap.heading). Its velocity, not where it points: a car facing back but
        sliding on is not."""
        if look is None or player.velocity is None:
            return False
        vx, vz = player.velocity
        moving = math.hypot(vx, vz)
        if moving < YELLOW_SLOW:
            return False
        dx, dz = look[0]
        return vx * dx + vz * dz < -YELLOW_WRONG_WAY * moving


def _jumped(before, now, elapsed):
    """Whether a car went from `before` to `now` ((x, z) each, or None) faster than any car
    drives in `elapsed` seconds of race time (None: not known, any distance over the least)."""
    if before is None or now is None:
        return False
    reach = max(YELLOW_JUMP_LEAST, YELLOW_JUMP_SPEED * (elapsed or 0.0))
    return math.dist(before, now) > reach


def yellow_sector_spans(incidents, state):
    """The sectors with an incident, each as (its first checkpoint, the next sector's first
    checkpoint), for the track map's yellow road (core.trackmap.TrackMap.yellow_stretches)."""
    if not incidents or not state.gates:
        return frozenset()
    starts = sector_starts(len(state.gates), state.sector_lines)
    spans = set()
    for incident in incidents:
        if incident.sector is not None and 0 <= incident.sector < len(starts):
            following = starts[(incident.sector + 1) % len(starts)]
            spans.add((starts[incident.sector], following))
    return frozenset(spans)


def on_tarmac(player):
    """Whether a car stands on the road: a wheel on a surface of the track (by its layer,
    trackmap.OFF_TRACK_LAYERS; where not known, grip as good as tarmac's: YELLOW_OFF_GRIP);
    not known counts as on it."""
    grips, layers = player.wheel_grips, player.wheel_layers
    if grips is None:
        return True
    if layers is not None:
        return any(grip > 0.0 and layer not in OFF_TRACK_LAYERS for grip, layer in zip(grips, layers))
    return any(grip >= YELLOW_OFF_GRIP for grip in grips)


def yellow_rows(incidents, state, hazard=None):
    """The yellow flag section: incidents in the local player's sector and the next one,
    as marshals show them. [] without any. `hazard` (YellowFlags.hazard): its heading
    instead of YELLOW, and its car first."""
    me = next((p for p in state.players if p.local), None)
    if me is None:
        return []
    starts = sector_starts(len(state.gates), state.sector_lines) if state.gates else ()
    mine = car_sector(me, starts)
    if mine is None:
        near = list(incidents)  # sectors not known: every incident
    else:
        ahead = {mine, (mine + 1) % len(starts)}
        near = [incident for incident in incidents if incident.sector in ahead]
    near.sort(key=lambda incident: (incident.sector != mine, YELLOW_KINDS.index(incident.kind)))
    if hazard is not None:
        near = [hazard[1], *(incident for incident in near if incident.name != hazard[1].name)]
    if not near:
        return []
    first = near[0]
    if hazard is not None:
        title = hazard[0]
    else:
        title = 'YELLOW' + (f'  -  Sector {first.sector + 1}' if first.sector is not None else '')
    rows = [Row(title, 'title', YELLOW_TEXT, centred=True)]  # the heading in the middle (the user)
    for incident in near[:YELLOW_ROWS]:
        sector = f'S{incident.sector + 1}  ' if incident.sector is not None else ''
        rows.append(Row(f'{sector}{incident.name[:MAX_NAME_SHOWN]}  {incident.kind}', 'small', YELLOW_TEXT))
    return rows


# Proximity radar. Positions and speeds are in the game's own unit, so the time gap
# (distance / speed) needs no scale. The car's size was measured in an online race with
# 13 AI cars (Tatuus FA01, 630 reads): cars in line got no closer than about 4.0 centre
# to centre, cars side by side about 1.3 to 1.4. Other car models may differ a little.
CAR_LENGTH = 4.0
CAR_WIDTH = 1.4
RADAR_FROM = 0.5  # seconds behind or ahead: the radar appears, faint
RADAR_FULL = 0.1  # seconds behind or alongside: fully visible
RADAR_FAINT = 0.2  # its opacity at RADAR_FROM
# Cars are drawn at their real size (1.4 times until 2026-11-16: two cars still half a metre apart
# looked as if they touched, reported by the user); zoomed in when cars are close (radar_zoom) to
# be seen as well.
RADAR_CAR_SCALE = 1.0
RADAR_CAR_LEAST = 0.03  # and at least this wide, as a share of the radar (zoomed out only)
RADAR_SIDE = 8.0  # sideways reach: a car farther to the side (another part of the track) does not count
RADAR_VIEW = 20.0  # the radar shows at least this far behind; more at speed (radar_view)
# ... but never more than this (6 car lengths), so cars stay large enough to see (players found
# them too small, zoomed out for a long warning time; the user, 2026-11-11). A car that counts beyond it
# shows as an arrow at the radar's edge.
RADAR_VIEW_MAX = 24.0
# Zoomed in on the cars that count (asked for by the user on 2026-11-16, with the real car size): as
# far as the farthest of them needs, with this much room round them, but never closer than RADAR_ZOOM_LEAST.
RADAR_ZOOM_ROOM = 1.5
# Game units behind and ahead: 3.5 car lengths (2.5 until the user asked for a bit more room, 2026-11-21).
RADAR_ZOOM_LEAST = 14.0
# The zoom fits the nearest car that counts (radar_zoom), a share of the way a read: in gently (about 1.5 s),
# out quickly (about 0.15 s), never a snap. Fitting the farthest made it pump in and out in the opening laps,
# and snap out again and again with cars spread around; the user asked for it to stay on the car closest as
# long as it is there, the cars further behind arrows at the edge (2026-11-20).
RADAR_ZOOM_EASE = 0.08  # in
RADAR_ZOOM_OUT_EASE = 0.5  # out
# Contact on the radar (asked for by the user on 2026-12-21: players saw no contact where there was): two cars whose
# outlines (CAR_LENGTH by CAR_WIDTH) are no further apart than this touch, and show it for at least CONTACT_HOLD seconds,
# so that a bump between two of the HUD's pictures is seen. Exact only from where TSU draws the cars (`poses`).
CONTACT_GAP = 0.1
CONTACT_HOLD = 0.4
RADAR_MIN_SPEED = 3.0  # slower (standing on the grid): no radar, the direction is unknown
HEADING_SPAN = 0.3  # seconds of movement a car's direction and speed are taken from (no game values)
MAX_CARRY = 0.25  # seconds a car's position is carried on along its velocity since its last update
RADAR_HOLD = 0.4  # seconds the radar stays (fading) after the last car that counted
RADAR_EASE = 0.35  # share of the way to a lower opacity it goes per read
HEADING_KEEP = 1.0  # seconds of positions kept per car


@dataclass(frozen=True)
class Blip:
    """Another car on the radar: `ahead` and `side` (right positive) from the middle
    of the local car, in game units along its direction; `angle` its direction against
    the local car's, in radians; `seconds` the time gap if it counts (behind, beside or ahead)."""

    ahead: float
    side: float
    angle: float
    seconds: float | None
    in_cone: bool | None = None  # a car ahead's slipstream: whether the local car is in it; None: not drawn
    class_color: str | None = (
        None  # a car of another class than the local one: its class's colour (radar_class_colors)
    )
    touching: bool = (
        False  # its outline meets the local car's (radar_gap), or did in the last CONTACT_HOLD seconds
    )
    name: str | None = None  # the driver's
    flag: str = ''  # the colour of the flag they carry in capture the flag (carried_flags)


# The compass (asked for by the user on 2026-11-20): which way the car points. TSU has no north of its
# own; headings are first taken from up on the track map, which never turns the track
# (trackmap.map_transform: x to the right, z up): 0° up the map (+z), 90° to its right (+x), 180° down,
# 270° to its left. North is then where the track's sun says (sun_north), else up on the map.
COMPASS_POINTS = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')


@dataclass(frozen=True)
class CompassView:
    """What the compass shows: the car's heading in whole degrees clockwise from north, 0 to 359."""

    heading: int
    sun: bool = False  # north from the track's sun (sun_north), not up on the map

    @property
    def text(self):
        """The readout, such as '047° NE': the degrees, then the nearest of the eight points."""
        return f'{self.heading:03d}° {COMPASS_POINTS[round(self.heading / 45) % 8]}'


def heading_degrees(direction):
    """Degrees clockwise from north (up on the track map, +z) of a ground direction (x, z),
    0 to under 360; None for no direction."""
    if direction is None:
        return None
    x, z = direction
    if not (math.isfinite(x) and math.isfinite(z)) or (x == 0 and z == 0):
        return None
    return math.degrees(math.atan2(x, z)) % 360


def sun_north(sun_direction):
    """North in degrees clockwise from up on the map, from the track's sunDirection: TSU's sun sets
    there, so it is west and north is 90° on from it (found on 4 tracks on 2026-11-20); None for none."""
    if sun_direction is None or not math.isfinite(sun_direction):
        return None
    return (sun_direction + 90) % 360


def compass_view(players, north=None):
    """The compass for the local car ("you", or the driver a replay follows): the way its nose
    points, else the way it moves; None where neither is known (spectating: no car of one's own).
    `north`: where north is, in degrees from up on the map (sun_north); None: up on the map.
    Whole degrees, so a car going straight does not redraw it at every read."""
    me = next((p for p in players if p.local), None)
    if me is None:
        return None
    heading = heading_degrees(me.forward) if me.forward is not None else heading_degrees(me.velocity)
    if heading is None:
        return None
    return CompassView(round(heading - (north or 0.0)) % 360, sun=north is not None)


@dataclass(frozen=True)
class RadarView:
    opacity: float  # 0 to 1 for the whole radar
    blips: tuple  # Blip
    view: float = RADAR_VIEW  # how far behind the local car the radar reaches
    cone: tuple | None = None  # (reach, angle in degrees) of the slipstream behind cars ahead
    within: float = RADAR_FROM  # seconds: a car this close counts


# The Cockpit radar's bands: only a car beside you, or about to be (the user, 2026-12-11: a band came and went as cars
# stood at an angle). Replayed on that race's recording, a band for any car within the radar's half second gave 62
# bands, 24 of them under a second: mostly the car 3 to 5 lengths ahead in a corner, 4 to 7 units to the side of
# where you point, and cars right behind just over the old 0.84 line. A band now starts for a car within BAND_REACH
# ahead or behind and at least BAND_SIDE to the side, keeps going while it is within the looser BAND_KEEP_*, and
# stays BAND_HOLD seconds after (RadarBands): 6 bands on that race, each a car alongside.
BAND_REACH = 1.5 * CAR_LENGTH  # centre to centre: overlapping, or half a length from it
BAND_SIDE = CAR_WIDTH  # a car's width to the side: not one in line behind or ahead
BAND_KEEP_REACH = 2 * CAR_LENGTH
BAND_KEEP_SIDE = CAR_WIDTH * 0.6
BAND_HOLD = 0.4


def _nearest_aside(view, right, reach, apart):
    """The nearest car on one side (`right`) that counts on the radar, within `reach` ahead or behind and more than
    `apart` (but no more than RADAR_SIDE) to that side; None."""
    found = None
    for blip in view.blips:
        if (
            blip.seconds is None
            or blip.seconds > view.within
            or (blip.side > 0) != right
            or abs(blip.ahead) >= reach
            or not apart <= abs(blip.side) <= RADAR_SIDE
        ):
            continue
        if found is None or abs(blip.ahead) < abs(found.ahead):
            found = blip
    return found


def radar_side_blips(view):
    """The car on each side of the local one a Cockpit radar band starts for (asked for by the user on 2026-12-09,
    from their ideas; at most one a side): the nearest beside it or about to be (BAND_REACH, BAND_SIDE)."""
    found = (_nearest_aside(view, right, BAND_REACH, BAND_SIDE) for right in (False, True))
    return [blip for blip in found if blip is not None]


class RadarBands:
    """The Cockpit radar's bands from one radar view to the next: a band starts as radar_side_blips says, keeps
    following its car while that is within the looser BAND_KEEP_REACH and BAND_KEEP_SIDE, and stays where it was for
    BAND_HOLD seconds once it is not, so a car on the edge does not make it blink."""

    def __init__(self):
        self.kept = {}  # right (bool) -> (Blip, time it was last found)

    def update(self, view, now):
        """[Blip] the bands are drawn for, left first; [] without a radar view."""
        if view is None:
            self.kept.clear()
            return []
        shown = []
        for right in (False, True):
            found = _nearest_aside(view, right, BAND_REACH, BAND_SIDE)
            if found is None and right in self.kept:
                found = _nearest_aside(view, right, BAND_KEEP_REACH, BAND_KEEP_SIDE)
            if found is not None:
                self.kept[right] = (found, now)
            elif right in self.kept and now - self.kept[right][1] > BAND_HOLD:
                del self.kept[right]
            if right in self.kept:
                shown.append(self.kept[right][0])
        return shown


def radar_reach(speed, within=RADAR_FROM):
    """How far behind (and ahead) a car can count at `speed`: `within` seconds away, with
    room to spare."""
    return max(RADAR_VIEW, speed * within + 2 * CAR_LENGTH)


def radar_view(speed, within=RADAR_FROM):
    """How far behind (and ahead) the radar shows at `speed`: as far as a car counts
    (radar_reach), but at most RADAR_VIEW_MAX; a car beyond is an arrow at the edge."""
    return min(radar_reach(speed, within), RADAR_VIEW_MAX)


def radar_zoom(blips, view):
    """How far behind and ahead the radar shows: in on the nearest car that counts (a time gap)
    within `view` (radar_view), so the room to it is seen; `view` with none. Cars further away go
    past the edge, an arrow there where they are behind (asked for by the user on 2026-11-20: fitting
    them all, it zoomed in and out as they came and went). The radar is square, so the side counts as
    much as ahead."""
    near = [b for b in blips if b.seconds is not None and abs(b.ahead) <= view]
    if not near:
        return view
    need = min(max(abs(b.ahead) + CAR_LENGTH / 2, abs(b.side) + CAR_WIDTH / 2) for b in near)
    return min(view, max(RADAR_ZOOM_LEAST, need * RADAR_ZOOM_ROOM))


def radar_edge_blips(view):
    """The cars beyond the radar's reach shown as an arrow at its edge: only those behind
    (asked for by the user on 2026-11-13: the arrows to cars ahead go, those to cars behind,
    coming up, stay). A car ahead beyond the reach is not shown at all."""
    return tuple(blip for blip in view.blips if blip.ahead < -view.view)


# A car past the radar's edge is an arrow there (asked for bigger and clearer by the user on
# 2026-11-12: before, 1.2 car widths each side, at least 7 px, fading by 0.6).
RADAR_ARROW = 2.0  # this many times a car's width each side of its tip, and as long
RADAR_ARROW_LEAST = 12.0  # ... and at least this many pixels
RADAR_ARROW_MOST = 0.25  # ... and at most this share of the radar's width or height
RADAR_ARROW_FADE = 0.25  # its opacity falls by this much from beside the edge to the warning time
RADAR_ARROW_INSET = 3.0  # pixels between its tip and the radar's edge


def radar_arrow(x, up, box, car_width, seconds, within):
    """((tip, left corner, right corner), opacity) of the arrow for a car past the top (`up`,
    ahead) or bottom edge of a radar `box` (left, top, right, bottom), at `x` across, kept
    inside the box. Fainter the further off the car is: `seconds` away (None: unknown, as far
    as the warning time) against the warning time `within`."""
    left, top, right, bottom = box
    size = max(car_width * RADAR_ARROW, RADAR_ARROW_LEAST)
    size = min(size, (right - left) * RADAR_ARROW_MOST, (bottom - top) * RADAR_ARROW_MOST)
    x = min(max(x, left + size), right - size)
    tip = top + RADAR_ARROW_INSET if up else bottom - RADAR_ARROW_INSET
    base = tip + size if up else tip - size
    off = (seconds if seconds is not None else within) / max(within, 0.01)
    opacity = 1.0 - RADAR_ARROW_FADE * min(max(off, 0.0), 1.0)
    return ((x, tip), (x - size, base), (x + size, base)), opacity


def radar_car_size(per_unit, box):
    """(width, length) of a car on a radar `box` wide with `per_unit` pixels to the game's
    unit: larger than life, to see it at a glance, and never so small that a radar zoomed
    out for a long warning time loses it."""
    width = max(CAR_WIDTH * per_unit * RADAR_CAR_SCALE, box * RADAR_CAR_LEAST)
    return width, width * CAR_LENGTH / CAR_WIDTH


def _heading(history, now):
    """(direction unit vector, speed) from a car's recent (time, (x, z)), or None."""
    if len(history) < 2:
        return None
    last_time, last = history[-1]
    first = next(((t, p) for t, p in history if last_time - t <= HEADING_SPAN), history[-2])
    if first[0] >= last_time:
        first = history[-2]
    dt = last_time - first[0]
    dx, dz = last[0] - first[1][0], last[1] - first[1][1]
    length = math.hypot(dx, dz)
    if dt <= 0 or length <= 0:
        return None
    return (dx / length, dz / length), length / dt


def radar_opacity(seconds, within=RADAR_FROM):
    """How visible the radar is for the nearest counting car `seconds` away: None (not
    shown) past `within`, RADAR_FAINT there, rising evenly to 1 at RADAR_FULL."""
    if seconds is None or seconds > within:
        return None
    share = min(max((within - seconds) / max(within - RADAR_FULL, 1e-6), 0.0), 1.0)
    return RADAR_FAINT + (1 - RADAR_FAINT) * share


def in_slipstream(ahead, side, angle, draft):
    """Whether the local car (at the radar's middle) is in the slipstream of a car
    `ahead` and `side` from it, heading `angle` against it: within the event's reach
    behind that car's tail and its angle off that car's line."""
    back = (-math.sin(angle), -math.cos(angle))  # behind that car, in the local car's frame
    tail = (side + back[0] * CAR_LENGTH / 2, ahead + back[1] * CAR_LENGTH / 2)
    to_me = (-tail[0], -tail[1])
    distance = math.hypot(*to_me)
    if distance == 0:
        return True
    if distance > draft.reach:
        return False
    off_line = math.degrees(
        math.acos(max(-1.0, min(1.0, (to_me[0] * back[0] + to_me[1] * back[1]) / distance)))
    )
    return off_line <= draft.angle


def drafted_by(players, draft):
    """(name, strength 0 to 1) of the strongest car behind the local player that is
    in its slipstream (within the event's reach and angle behind it) and drafting, or
    None. Only cars with read positions count."""
    me = next((p for p in players if p.local), None)
    if draft is None or draft.reach is None or me is None or me.position is None or me.estimated:
        return None
    heading = me.forward or me.velocity
    if heading is None or not any(heading):
        return None
    length = math.hypot(*heading)
    fx, fz = heading[0] / length, heading[1] / length
    found = None
    for player in players:
        if player.local or player.position is None or player.estimated or player.draft_drag is None:
            continue
        strength = min(max((1 - player.draft_drag) / draft.speed_effect, 0.0), 1.0)
        if strength < DRAFTED_FROM:
            continue
        dx, dz = player.position[0] - me.position[0], player.position[1] - me.position[1]
        behind = -(dx * fx + dz * fz) - CAR_LENGTH / 2  # from my tail
        side = dx * fz - dz * fx
        if behind <= 0 or behind > draft.reach + CAR_LENGTH:
            continue
        if math.degrees(math.atan2(abs(side), behind)) > draft.angle + DRAFT_ANGLE_SPARE:
            continue
        if found is None or strength > found[1]:
            found = (player.name, strength)
    return found


def draft_rows(state):
    """The draft section's two rows below the meter, always both, so neither the text nor the
    bar below it moves as they come and go (an empty row keeps its place): who drafts the local
    player, as big as the meter (asked for by the user on 2026-11-15: players missed it in
    small text); then, small, the event's drafting at the start, later the last lap's time in
    a slipstream."""
    draft, car = state.draft, state.car
    info = Row('', 'small')
    if state.clock < DRAFT_CARD_SECONDS * UNITS_PER_SECOND:
        # The event's limits (asked for by the user on 2026-11-15, clearer than "Max ... reach 30 20°";
        # the guides explain each): a slipstream at its strongest, how far behind a car it reaches
        # (game units, TSU's metres) and how far off that car's line (degrees).
        text = f'Up to -{draft.speed_effect * 100:.0f}% drag, -{draft.downforce * 100:.0f}% downforce'
        if draft.reach is not None and draft.angle is not None:
            text += f', {draft.reach:g} m, {draft.angle:g}°'
        info = Row(text, 'small')
    elif car is not None and car.draft_last_lap is not None:
        info = Row(f'Last lap {car.draft_last_lap * 100:.0f}% in a slipstream', 'small')
    giving = Row('', 'medium')
    who = drafted_by(state.players, draft)
    if who is not None:
        name, strength = who
        if len(name) > DRAFTER_NAME_SHOWN:
            name = name[: DRAFTER_NAME_SHOWN - 1] + '…'
        # From the draft's cyan to red, the stronger its slipstream from the local car
        # (the closer it is behind).
        color = blend(DRAFTED_FROM_COLOR, DRAFTED_CLOSE_COLOR, strength)
        giving = Row(f'{name} drafts you {strength * 100:.0f}%', 'medium', color)
    return [giving, info]


def radar_gap(ahead, side, angle):
    """How far apart the outlines of the local car (at the middle, pointing ahead) and another car `ahead` and `side`
    of it, heading `angle` against it, are: the widest gap between them along any of their four sides' directions
    (separating axes), at most their real distance; 0 or less where they overlap."""
    half_width, half_length = CAR_WIDTH / 2, CAR_LENGTH / 2
    forward, right = (math.sin(angle), math.cos(angle)), (math.cos(angle), -math.sin(angle))
    gap = -math.inf
    for axis in ((1.0, 0.0), (0.0, 1.0), right, forward):
        mine = half_width * abs(axis[0]) + half_length * abs(axis[1])
        theirs = half_width * abs(axis[0] * right[0] + axis[1] * right[1]) + half_length * abs(
            axis[0] * forward[0] + axis[1] * forward[1]
        )
        gap = max(gap, abs(axis[0] * side + axis[1] * ahead) - mine - theirs)
    return gap


def radar_blips(me, speed, others, draft=None, within=RADAR_FROM):
    """Blips for `others` [(position, direction or None[, class colour or None[, name]])] around the local car at `me`
    ((x, z), direction) at `speed`. A car counts when it is no more than RADAR_SIDE to
    the side, behind, beside or ahead: beside (overlapping in length) is 0 s, behind or
    ahead is the gap between the two cars' ends over the local speed. With the event's
    `draft` (DraftSettings with reach and angle), cars ahead get their slipstream drawn,
    and whether the local car is in it."""
    (mx, mz), (fx, fz) = me
    cone = draft is not None and draft.reach is not None and draft.angle is not None
    blips = []
    for other in others:
        (x, z), direction = other[0], other[1]
        class_color = other[2] if len(other) > 2 else None
        name = other[3] if len(other) > 3 else None
        dx, dz = x - mx, z - mz
        ahead = dx * fx + dz * fz
        side = dx * fz - dz * fx  # right of the direction of travel (x right, z forward)
        view = radar_view(speed, within)
        if abs(ahead) > radar_reach(speed, within) * 1.5 or abs(side) > view:
            continue
        angle = 0.0
        if direction is not None:
            angle = math.atan2(direction[0] * fz - direction[1] * fx, direction[0] * fx + direction[1] * fz)
        seconds = None
        if abs(side) <= RADAR_SIDE:
            gap = abs(ahead) - CAR_LENGTH  # nose to tail; under 0: overlapping
            seconds = max(gap, 0.0) / speed
        in_cone = in_slipstream(ahead, side, angle, draft) if cone and ahead > CAR_LENGTH / 2 else None
        touching = direction is not None and radar_gap(ahead, side, angle) <= CONTACT_GAP
        blips.append(Blip(ahead, side, angle, seconds, in_cone, class_color, touching, name))
    return tuple(blips)


class Radar:
    """Follows every car to give the proximity radar (a RadarView) for the latest read,
    or None when no car is close enough behind, beside or ahead to show it.

    The game moves a car's position on only every other read or so (about ten times a
    second, seen on a hosted online race), so positions are carried on along each car's
    velocity between its updates, and direction and speed come from the game's own
    values (CarStateUpdater: forward direction and velocity) where it has them, else
    from the car's movement. The radar shows at once when a car comes close; when none
    counts any more it stays for RADAR_HOLD and fades, so it does not blink."""

    def __init__(self, within=RADAR_FROM):
        self.within = within  # seconds: a car this close counts (a setting)
        self.cone = True  # draw the slipstream behind cars ahead (a setting)
        self.tracks = {}  # player name -> [(read time, (x, z))], only when it changed
        self.read_at = None
        self.opacity = 0.0
        self.counted_at = None  # read time a car last counted
        self.view = None  # how far it shows now (radar_zoom, eased); None: not shown
        self.touched = {}  # driver -> when their car last touched the local one (CONTACT_HOLD)

    def _record(self, players, read_at):
        names = set()
        for player in players:
            if player.position is None:
                continue
            names.add(player.name)
            track = self.tracks.setdefault(player.name, [])
            if not track or track[-1][1] != player.position:
                track.append((read_at, player.position))
            while len(track) > 2 and read_at - track[0][0] > HEADING_KEEP:
                track.pop(0)
        for name in set(self.tracks) - names:
            del self.tracks[name]

    def _motion(self, player, now):
        """(position now, direction, speed) of a car, or None without enough to go on."""
        track = self.tracks.get(player.name)
        if not track:
            return None
        changed_at, position = track[-1]
        velocity = player.velocity
        if velocity is None:
            moved = _heading(track, now)
            if moved is None:
                return None
            (fx, fz), speed = moved
            velocity = (fx * speed, fz * speed)
        speed = math.hypot(*velocity)
        ahead = min(max(now - changed_at, 0.0), MAX_CARRY)
        position = (position[0] + velocity[0] * ahead, position[1] + velocity[1] * ahead)
        direction = player.forward
        if direction is None or not any(direction):
            if speed <= 0:
                return None
            direction = (velocity[0] / speed, velocity[1] / speed)
        else:
            length = math.hypot(*direction)
            direction = (direction[0] / length, direction[1] / length)
        return position, direction, speed

    def _posed(self, player, now, poses):
        """_motion, with the car's place and heading from `poses` where it is there: its speed stays _motion's."""
        motion = self._motion(player, now)
        pose = poses.get(player.name)
        if pose is None:
            return motion
        place, heading = pose
        if motion is None:
            return (place, heading, 0.0) if heading is not None else None
        return place, heading or motion[1], motion[2]

    def _held(self, blips, rough, now):
        """`blips` with each touching car (not one of the drivers in `rough`) still touching for CONTACT_HOLD
        seconds."""
        for blip in blips:
            if blip.touching and blip.name not in rough:
                self.touched[blip.name] = now
        self.touched = {name: at for name, at in self.touched.items() if 0 <= now - at <= CONTACT_HOLD}
        return tuple(
            dataclasses.replace(blip, touching=blip.name in self.touched)
            if blip.touching != (blip.name in self.touched)
            else blip
            for blip in blips
        )

    def update(
        self, players, read_at, draft=None, classes=None, poses=None, now=None, ghosted=False, flags=None
    ):
        """`classes` (car_classes, {} outside a multi-class race): a car of another class than
        the local one gets its class's colour. `poses` ({driver: ((x, z), (x, z) heading or None)}, where TSU draws the
        cars now, read 60 times a second: race.poses_of): those cars are shown there, not carried on from their
        position, which TSU moves on about ten times a second. `now`: when, for the contact's hold (else `read_at`).
        `flags`: {driver: the colour of the flag they carry} (carried_flags)."""
        poses = poses or {}
        if not self.cone:
            draft = None
        fresh = read_at != self.read_at
        if fresh:
            self.read_at = read_at
            self._record(players, read_at)
        players = [p for p in players if not p.estimated]  # not exact enough for the radar
        me = next((p for p in players if p.local), None)
        mine = None if me is None or me.in_pit or me.finished else self._posed(me, read_at, poses)
        if mine is None or mine[2] < RADAR_MIN_SPEED:
            self.opacity, self.counted_at, self.view = 0.0, None, None
            return None
        position, direction, speed = mine
        exact = me.name in poses and not ghosted  # ghosts drive through each other: no contact
        classes = classes or {}
        colors = radar_class_colors(classes)
        my_class = classes.get(id(me))
        others = []
        for player in players:
            if player.local or player.in_pit or player.finished:
                continue
            theirs = self._posed(player, read_at, poses)
            if theirs is not None:
                theirs_class = classes.get(id(player))
                color = colors.get(theirs_class) if theirs_class != my_class else None
                # Contact only from where TSU draws both cars: carried-on places are too rough for it.
                direction_known = theirs[1] if exact and player.name in poses else None
                others.append((theirs[0], theirs[1], color, player.name, direction_known))
        blips = self._held(
            radar_blips((position, direction), speed, [o[:4] for o in others], draft, self.within),
            {o[3] for o in others if o[4] is None},
            read_at if now is None else now,
        )
        if flags:
            blips = tuple(
                dataclasses.replace(blip, flag=flags[blip.name]) if blip.name in flags else blip
                for blip in blips
            )
        if fresh:
            nearest = min((b.seconds for b in blips if b.seconds is not None), default=None)
            target = radar_opacity(nearest, self.within)
            if target is not None:
                self.counted_at = read_at
                # Up at once (a car beside matters now), down gently.
                self.opacity = (
                    target if target >= self.opacity else self.opacity + (target - self.opacity) * RADAR_EASE
                )
            elif self.counted_at is not None and read_at - self.counted_at <= RADAR_HOLD:
                self.opacity = max(RADAR_FAINT, self.opacity + (RADAR_FAINT - self.opacity) * RADAR_EASE)
            else:
                self.opacity, self.counted_at = 0.0, None
            target = radar_zoom(blips, radar_view(speed, self.within))
            if self.view is None:
                self.view = target
            else:
                ease = RADAR_ZOOM_OUT_EASE if target > self.view else RADAR_ZOOM_EASE
                self.view += (target - self.view) * ease
        if self.opacity <= 0:
            self.view = None
            return None
        view = self.view if self.view is not None else radar_view(speed, self.within)
        cone = (draft.reach, draft.angle) if draft is not None and draft.reach is not None else None
        return RadarView(self.opacity, blips, view, cone, self.within)


def poses_of(read, now):
    """{driver: ((x, z), heading (x, z) or None)} where TSU draws the cars in `read` (carnames.NamesRead), for the
    radar; None without a read, or one older than carnames.STALE at `now` (time.perf_counter)."""
    if read is None or now - read.at > carnames.STALE:
        return None
    return {car.name: ((car.place[0], car.place[2]), car.forward) for car in read.cars}


def race_rows(snapshot, now):
    """All sections' rows in one list, top to bottom (for the terminal and tests)."""
    sections = race_sections(snapshot, now)
    order = (
        'lap',
        'current',
        'delta',
        'times',
        'fuel',
        'fuelfinish',
        'tires',
        'health',
        'draft',
        'speed',
        'players',
    )
    return [row for name in order for row in sections.get(name, [])]
