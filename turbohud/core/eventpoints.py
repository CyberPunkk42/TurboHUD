"""What each kind of arena event gives its drivers in the session's points, besides their place (the user, 2026-12-23: the
Standings and Session points live in a session of races and arena events).

Found in the game's metadata on 2026-12-23, names and defaults only; how TSU adds them up is not known, so the reader
checks each event once TSU has counted it (race.LapReader._check_points, the log's `points check:` lines):
- one table for the places in every kind of event (EventSettings.race.points), given once, twice, three times or not
  at all (EventPoints.eventScoring);
- each kind's own settings beside it: points for wrecks, goals, flags, for surviving, and for the winning team;
- in teams a King of the hill and a battle give points for the places only where the host says so.
No Qt and no game memory here."""

from dataclasses import dataclass

from turbohud.core.eventcolumns import EventCounts

BATTLES = ('ctf', 'infiltration', 'deathmatch', 'teamdeathmatch')
SCORING = {0: 0, 1: 1, 2: 2, 3: 3}  # TS.EventScoringType: None, Standard, Double, Triple -> times the table
SPREAD_TAG = (
    0  # TS.TagRulesType: Spread; its survivors and taggers get points, Transfer goes by the rank alone
)

# A kind of event -> (its statistics in TS.EventStats, a ranking entry's player index). TSU keeps no statistics for
# Sumo; taken to be the battle's, as its drivers are wrecked too (not seen yet).
RANKINGS = {
    'hill': ('hillStats', 'm_playerIndex'),
    'tag': ('tagStats', 'm_playerIndex'),
    'collector': ('collectorStats', 'm_index'),
    'soccer': ('soccerStats', 'm_playerIndex'),
    'sumo': ('battleStats', 'm_playerIndex'),
    **{kind: ('battleStats', 'm_playerIndex') for kind in BATTLES},
}

# A kind of event -> (its settings in TS.EventSettings, ((what a ranking entry counts, what each is worth, sign), ...)).
# A battle's entry has its points worked out by TSU (m_points): no worth.
EXTRAS = {
    'hill': ('hill', (('m_kills', 'hillWreckPoints', 1), ('m_deaths', 'hillPointsLostWhenWrecked', -1))),
    'sumo': ('sumo', (('m_kills', 'sumoWreckPoints', 1),)),
    'soccer': ('soccer', (('m_goals', 'soccerGoalPoints', 1), ('m_assists', 'soccerAssistPoints', 1))),
    'tag': ('tag', (('m_taggedOthersCount', 'spreadTagPointsForTagging', 1),)),
    **{kind: ('battle', (('m_points', None, 1),)) for kind in BATTLES},
}

# In teams: (settings, whether places give points, settings, the points of each driver of the winning team).
IN_TEAMS = {
    'hill': ('hill', 'giveTeamHillPositionPoints', 'hill', 'hillTeamWinPoints'),
    'soccer': (None, None, 'teams', 'teamWinPlayerPoints'),
    **{kind: ('battle', 'giveTeamBattlePositionPoints', 'battle', 'battleTeamWinPoints') for kind in BATTLES},
}


@dataclass(frozen=True)
class EventScore:
    """Where TSU ranks a driver in an arena event, and what it gives them besides their place's points."""

    place: int  # from 1, in TSU's own order for the event
    bonus: int = 0  # the points for wrecks, goals ... and for the winning team; may be below 0
    by_place: bool = True  # whether their place gives them the table's points
    counts: 'EventCounts | None' = None  # what they did in it, for the Arena standings' event columns


def leading_team(scores):
    """The team leading alone, from (team, score) pairs; 0 where none does (level, or nothing scored yet)."""
    ordered = sorted(((score, team) for team, score in scores if team), reverse=True)
    if not ordered or ordered[0][0] <= 0 or (len(ordered) > 1 and ordered[1][0] == ordered[0][0]):
        return 0
    return ordered[0][1]


def event_gain(player, place_points):
    """What the event gives `player` (a PlayerState) if it ended now, `place_points` being their place's."""
    score = getattr(player, 'event_score', None)
    if score is None:
        return place_points
    return (place_points if score.by_place else 0) + score.bonus


def compared(expected, given):
    """(how many of the drivers in both got what was worked out, [(driver, worked out, given)] of the others)."""
    both = [key for key in expected if key in given]
    wrong = [(key, expected[key], given[key]) for key in both if expected[key] != given[key]]
    return len(both) - len(wrong), wrong
