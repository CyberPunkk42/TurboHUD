"""A session's points standings, live (backlog item 16, asked for by a player on 2026-12-11: the Sunday cup).

TSU keeps a session of several events' standings (TS.SessionStats, read by race.LapReader._session_standings):
each driver's points so far and rank, and the points table of the event running. Its totals change only once
an event is over, all at once, so where the drivers stand "if the event ended now" is worked out here: each
driver's points so far plus what their place in the running order earns by the current event's table.

What was learnt live (experiments/README.md, 2026-12-11, hosting and joined online):
- the table is the host's own and may change from event to event (3, 2, 1 for the top 3 in one event, a top-10
  table in the next): always the current event's, never a table of our own;
- the fastest-lap bonus went only to a driver who scored (a 5th place got it, a driver outside the top 3 of a
  3-2-1 event did not);
- equal totals: TSU's own rank breaks the tie (its rule is not known).

In an arena event (King of the hill, Sumo ...) the places are TSU's own ranking of it, and the event gives points of its
own beside theirs (core.eventpoints, 2026-12-23).
"""

from dataclasses import dataclass

from turbohud.core.eventpoints import event_gain


@dataclass(frozen=True)
class SessionDriver:
    """One driver's row in TSU's session standings."""

    profile: int  # their TS.PlayerProfile's address: the same object as their car's (PlayerState.profile)
    total: int  # points so far (PlayerSessionStats.m_totalPoints)
    rank: int  # TSU's rank (m_rank, from 1; 0 before the first event is scored)
    name: str = ''  # from the profile, for a driver not in the event running
    flag: int = 0


@dataclass(frozen=True)
class SessionStandings:
    """TSU's standings of the session the event runs in."""

    events: int  # events in the session (SessionStats.m_totalEventCount)
    finished: int  # events scored so far (m_finishedEventsCount)
    drivers: tuple  # SessionDriver, in TSU's standings order
    # Points for 1st, 2nd ... 20th in the current event (TS.EventPoints.position1 to 20, doubled or tripled as set).
    table: tuple
    fastest_lap: int = 0  # points for the event's fastest lap (pointsForFastestLap), to a driver who scores
    counted: bool = False  # this event's points are already in the totals (it is over): none added live


@dataclass(frozen=True)
class LiveStanding:
    """A driver in the live standings."""

    name: str
    flag: int
    total: int  # points so far
    earned: int  # what the current event gives them if it ended now
    rank: int  # TSU's rank, for ties
    local: bool = False

    @property
    def points(self):
        return self.total + self.earned


SHOWN_FROM = 2  # a session of at least this many events: one event alone has no standings worth a section


def worth_showing(session):
    """Whether `session` (SessionStandings or None) is a session of several events with drivers in it."""
    return session is not None and session.events >= SHOWN_FROM and bool(session.drivers)


def earned(table, place, fastest_lap=0, fastest=False):
    """The points `place` (from 1) earns by `table`, with `fastest_lap` more for the event's fastest lap only where
    the place scores (seen live on 2026-12-11)."""
    points = table[place - 1] if 0 < place <= len(table) else 0
    return points + fastest_lap if fastest and points > 0 else points


def player_gain(session, place, player, fastest_name=None):
    """What the event running gives `player` at `place` if it ended now, by the event's table and its own extras; the
    fastest lap's points only on a track."""
    on_a_track = getattr(player, 'event_score', None) is None
    fastest = on_a_track and fastest_name is not None and player.name == fastest_name
    return event_gain(player, earned(session.table, place, session.fastest_lap, fastest))


def event_gains(session, order, fastest_name=None):
    """{profile: what the event running gives them if it ended now} for the drivers of `order` whose profile is known."""
    return {
        player.profile: player_gain(session, place, player, fastest_name)
        for place, player in enumerate(order, start=1)
        if player.profile
    }


def finish_points(session, order, fastest_name=None):
    """{id(player): (points this event, session total)} for each driver of `order` (race order) who has finished, and in
    an arena event for everyone in its ranking, live (the user, 2026-12-23), as it ends for all at once: the
    points their place earns by the event's table (the fastest lap's to `fastest_name` where they score), and their
    total with them; once TSU has counted the event (session.counted) the total is TSU's own. For the Standings'
    Points column (asked for by the user on 2026-12-12: the points as each driver crosses the line). {} outside a
    session of several events."""
    if not worth_showing(session):
        return {}
    totals = {driver.profile: driver.total for driver in session.drivers}
    found = {}
    for place, player in enumerate(order, start=1):
        if not player.finished and getattr(player, 'event_score', None) is None:
            continue
        gain = player_gain(session, place, player, fastest_name)
        total = totals.get(player.profile, 0) if player.profile else 0
        found[id(player)] = (gain, total if session.counted else total + gain)
    return found


def session_places(session, order, fastest_name=None):
    """{id(player): (their place in the session if the event ended now, the places that wins or loses them)} for the drivers of
    `order` (the user, 2026-12-31: where they might end up), ordered as live_standings. No places won or lost (0) while
    nobody has points yet, as in the first event, nor once TSU has counted the event. {} outside a session of several."""
    if not worth_showing(session):
        return {}
    known = {driver.profile: driver for driver in session.drivers}
    unranked = len(session.drivers) + 1
    now, before, racing = [], [], set()
    for place, player in enumerate(order, start=1):
        driver = known.get(player.profile) if player.profile else None
        total, rank = (driver.total, driver.rank or unranked) if driver is not None else (0, unranked)
        if driver is not None:
            racing.add(driver.profile)
        gain = 0 if session.counted else player_gain(session, place, player, fastest_name)
        now.append((-(total + gain), rank, place, id(player)))
        before.append((-total, rank, place, id(player)))
    away = [
        (-driver.total, driver.rank or unranked, len(order) + 1, 0)
        for driver in session.drivers
        if driver.profile not in racing
    ]
    was = {key: place for place, (*_by, key) in enumerate(sorted(before + away), start=1)}
    told = not session.counted and any(driver.total for driver in session.drivers)
    return {
        key: (place, was[key] - place if told else 0)
        for place, (*_by, key) in enumerate(sorted(now + away), start=1)
        if key
    }


def live_standings(session, order, fastest_name=None):
    """[LiveStanding] by points if the event ended now: TSU's total of each driver plus what their place in `order`
    (PlayerState, race order) earns by the event's table, the fastest lap's points to `fastest_name` where they
    score. A driver of the session not in the race keeps their total; a car with no row in the standings (it
    joined since) starts from 0. Ties by TSU's rank (unranked last), then by the race order (those not racing
    after)."""
    totals = {driver.profile: driver for driver in session.drivers}
    unranked = len(session.drivers) + 1
    found = []  # (sort key, LiveStanding)
    racing = set()
    for place, player in enumerate(order, start=1):
        driver = totals.get(player.profile) if player.profile else None
        if driver is not None:
            racing.add(driver.profile)
        gain = 0 if session.counted else player_gain(session, place, player, fastest_name)
        total, rank = (driver.total, driver.rank) if driver is not None else (0, 0)
        found.append(
            (
                (-(total + gain), rank or unranked, place),
                LiveStanding(player.name, player.flag, total, gain, rank, player.local),
            )
        )
    later = len(order) + 1
    for driver in session.drivers:
        if driver.profile not in racing:
            standing = LiveStanding(driver.name, driver.flag, driver.total, 0, driver.rank)
            found.append(((-driver.total, driver.rank or unranked, later), standing))
    return [standing for _key, standing in sorted(found, key=lambda pair: pair[0])]
