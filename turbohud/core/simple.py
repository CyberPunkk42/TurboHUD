"""The Simple menu of move mode (asked for by the user on 2026-12-27: players told them the full menu is a lot at once): which
sections it lists for races, watching and arena events, each with a few words on what it shows, and where sections go so
that none lies on another as they are switched on, sized or drawn in another look. The menu itself: overlay.simple_menu."""

from dataclasses import replace

from turbohud.core.hud import ARENA_CATEGORIES, IMAGE_NAMES, PANEL_CATEGORIES, screen_of
from turbohud.core.settings import WATCHING

# The menu's three kinds of event: (key, its name, the Load by itself key of its layout (settings.auto_preset_key)).
KINDS = (
    ('race', 'Races', 'race'),
    ('watch', 'Watching', 'race' + WATCHING),
    ('arena', 'Arena events', 'arena'),
)
# What each lists, in this order. Any other section on in the layout is listed after them (listed).
SECTIONS = {
    'race': (
        ('laptimes', 'Every driver in race order'),
        ('lap', 'Your lap and the time left'),
        ('carstatus', 'Health, tires and fuel'),
        ('trackmap', 'You and the others on the track'),
        ('yellowflag', 'Trouble ahead of you'),
        ('blueflag', 'Let the faster car by'),
        ('shortcut', 'Shortcuts and jump starts'),
        ('players', 'Gaps ahead and behind'),
        ('radar', 'Cars right beside you'),
        ('times', 'Last lap, best lap, sectors'),
        ('deltabar', 'Faster or slower than your best'),
        ('speed', 'Speed, throttle and brake'),
        ('fastest', 'Who just set it'),
        ('leader', 'New leader and final lap'),
        ('draft', 'How much draft you have'),
        ('localtime', 'The time of day'),
    ),
    'watch': (
        ('laptimes', 'Every driver in race order'),
        ('lap', 'The lap and the time left'),
        ('watched', 'Who the camera follows'),
        ('battle', 'Who is fighting for which place'),
        ('trackmap', 'Everyone on the track'),
        ('yellowflag', 'Who went off, and where'),
        ('fastest', 'Who just set it'),
        ('leader', 'New leader, final lap, winner'),
        ('carstatus', 'The watched car'),
        ('players', 'Gaps round the watched car'),
        ('shortcut', 'Shortcuts and jump starts'),
        ('speed', "The watched car's speed"),
        ('radar', 'Cars beside the watched car'),
        ('blueflag', 'A faster car behind it'),
        ('localtime', 'The time of day'),
    ),
    'arena': (
        ('soccer', 'Goals, scorers and time left'),
        ('teamscore', 'Capture the flag: round wins'),
        ('flagalert', 'Capture the flag: taken, dropped'),
        ('hill', "Who is on it, everyone's time"),
        ('sumo', 'Who is still in'),
        ('deathmatch', 'Who is still in, health bars'),
        ('tagevent', 'Who is it, who is free'),
        ('arenatimes', 'Every driver in the event'),
        ('arenawatched', 'While watching: who is on camera'),
        ('carstatus', "Your car's health"),
        ('pitchmap', 'Soccer: the pitch from above'),
        ('rocketbar', 'Your next rocket loading'),
        ('crosshair', 'To aim missiles by'),
        ('flagfeed', 'Capture the flag: the last moves'),
        ('arenamap', 'The arena from above'),
        ('teams', 'Who plays with whom'),
        ('pitchclose', 'Soccer: around your car'),
        ('speed', 'Speed, throttle and brake'),
        ('radar', 'Cars right beside you'),
        ('localtime', 'The time of day'),
    ),
}
# Never on the screen together: of each pair the first shows in races, the other in arena events.
TWINS = (('laptimes', 'arenatimes'), ('watched', 'arenawatched'))
_ANY_ARENA = {'Every arena event', 'Team events', 'Rockets'}  # sections of more than one kind of event
# {section: the one kind of arena event it shows in}, as the Teams & Arena page's headings have them.
EVENT_OF = {
    name: heading
    for heading, names in PANEL_CATEGORIES
    if heading in ARENA_CATEGORIES - _ANY_ARENA
    for name in names
}
OVER_ALL = frozenset({'crosshair', *IMAGE_NAMES})  # they may lie on the others, or under them
# Where one switched on goes when its own place is taken: beside this one, at its left (the user, 2026-12-28).
BESIDE = {'players': 'speed'}
GAP = 8  # pixels kept between a section moved out of the way and its neighbours
LARGER, SMALLER = 1.1, 1 / 1.1  # a step of the Size buttons
ROOM_STEPS = (1.0, 0.85, 0.7)  # the sizes a section switched on is tried at where there is little room


def counts(name, kind):
    """Whether section `name` can show in events of `kind`: in races and while watching one, none made for a kind of arena
    event (a layout may have them on all the same), and of each two TWINS only that kind's."""
    if kind == 'arena':
        return name not in {race for race, _arena in TWINS}
    return name not in EVENT_OF and name not in {arena for _race, arena in TWINS}


def counted(places, kind):
    """Those of `places` {name: SectionPlace} that can show in events of `kind`: only they can be in each other's way."""
    return {name: place for name, place in places.items() if counts(name, kind)}


def listed(kind, shown, known):
    """[(section name, its few words)] of the menu's list for `kind`: its own, then whatever else is on in the layout
    (`shown`), so that everything on the screen has a switch. Only sections in `known`; none that does not show in such
    events (counts)."""
    own = [(name, words) for name, words in SECTIONS[kind] if name in known]
    have = {name for name, _words in own}
    more = [name for name in known if name in shown and name not in have and counts(name, kind)]
    return own + [(name, '') for name in more]


def together(a, b):
    """Whether two sections can be in each other's way: not the twins, nor sections of two kinds of
    arena event, nor the Crosshair, which stays where one aims, nor the player's images."""
    if a in OVER_ALL or b in OVER_ALL:
        return False
    if (a, b) in TWINS or (b, a) in TWINS:
        return False
    return a not in EVENT_OF or b not in EVENT_OF or EVENT_OF[a] == EVENT_OF[b]


def _over(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _boxes(places):
    return {name: (p.x, p.y, p.width, p.height) for name, p in places.items() if p.visible}


def _overlapping(boxes):
    names = sorted(boxes)
    return {
        (a, b)
        for i, a in enumerate(names)
        for b in names[i + 1 :]
        if _over(boxes[a], boxes[b]) and together(a, b)
    }


def overlapping(places):
    """The pairs of shown sections of `places` {name: SectionPlace} that lie on each other: {(name, name)}."""
    return _overlapping(_boxes(places))


def opened_with(places, kept=()):
    """The pairs that stay on each other in a layout opened in the Simple menu: `kept` (put so in this menu before) and all that
    lie so in `places`, as it was saved: opening it moves nothing (reported by the user on 2026-12-31)."""
    return set(kept) | overlapping(places)


def _round(boxes):
    """The box round all of `boxes`."""
    x, y = min(b[0] for b in boxes), min(b[1] for b in boxes)
    return x, y, max(b[0] + b[2] for b in boxes) - x, max(b[1] + b[3] for b in boxes) - y


def _spot(unit, boxes, screen):
    """The boxes of the sections `unit` moved as one to the nearest spot on `screen` clear of every other box, or None."""
    x, y, width, height = _round([boxes[name] for name in unit])
    sx, sy, sw, sh = screen
    if width > sw or height > sh:
        return None
    others = [
        (name, box)
        for name, box in boxes.items()
        if name not in unit and any(together(name, n) for n in unit)
    ]
    right, bottom = sx + sw - width, sy + sh - height
    # The nearest clear spot touches the screen's edge or another box's, or keeps the line it was on.
    xs = {min(max(x, sx), right), sx, right}
    ys = {min(max(y, sy), bottom), sy, bottom}
    for _name, (ox, oy, ow, oh) in others:
        xs |= {ox + ow + GAP, ox - GAP - width, ox, ox + ow - width}
        ys |= {oy + oh + GAP, oy - GAP - height, oy, oy + oh - height}
    spots = sorted(
        ((a, b) for a in xs if sx <= a <= right for b in ys if sy <= b <= bottom),
        key=lambda spot: (abs(spot[0] - x) + abs(spot[1] - y), spot),
    )
    for to_x, to_y in spots:
        moved = {
            name: (boxes[name][0] + to_x - x, boxes[name][1] + to_y - y, *boxes[name][2:]) for name in unit
        }
        if not any(
            _over(box, other) and together(n, name) for n, box in moved.items() for name, other in others
        ):
            return moved
    return None


def parted(places, allowed, screens, first=None):
    """(`places` {name: SectionPlace} with no shown section on another, the pairs left that no move parts). Those in
    `allowed` (they lay so before: the player's own doing) stay. Of two on each other the section `first` (just switched
    on) moves, else the smaller one, to the nearest spot clear of all the others on its screen of `screens`; a group moves
    as one, so its own sections are not parted. Sizes stay."""
    boxes = _boxes(places)
    left = set()

    def unit(name):
        group = places[name].group
        return [n for n in boxes if n == name or (group and places[n].group == group)]

    def size(name):
        _x, _y, width, height = _round([boxes[n] for n in unit(name)])
        return width * height

    while bad := sorted(
        _overlapping(boxes) - set(allowed) - left, key=lambda pair: (first not in pair, pair)
    ):
        a, b = bad[0]
        moved = None
        if b not in unit(a):
            for mover in sorted((a, b), key=lambda name: (first not in unit(name), size(name))):
                screen = screen_of(boxes[mover], screens)
                moved = _spot(unit(mover), boxes, screen) if screen is not None else None
                if moved is not None:
                    break
        if moved is None:
            left.add((a, b))
        else:
            boxes.update(moved)
    return {n: replace(p, x=boxes[n][0], y=boxes[n][1]) if n in boxes else p for n, p in places.items()}, left


def below_bars(screens, usable):
    """`screens` [(x, y, width, height)] from where `usable`, the same screens without the system's bars, begin at the top."""
    found = []
    for (x, y, width, height), (_x, top, _width, _height) in zip(screens, usable, strict=True):
        top = max(y, top)
        found.append((x, top, width, y + height - top))
    return found


def within(places, screens):
    """`places` {name: SectionPlace} with each shown section wholly on its screen of `screens`, a group moved as one."""
    boxes, found, done = _boxes(places), dict(places), set()
    for name in boxes:
        if name in done:
            continue
        group = places[name].group
        unit = [n for n in boxes if n == name or (group and places[n].group == group)]
        done.update(unit)
        x, y, width, height = _round([boxes[n] for n in unit])
        screen = screen_of((x, y, width, height), screens)
        if screen is None:
            continue
        dx = max(min(x, screen[0] + screen[2] - width), screen[0]) - x
        dy = max(min(y, screen[1] + screen[3] - height), screen[1]) - y
        if dx or dy:
            found.update({n: replace(places[n], x=places[n].x + dx, y=places[n].y + dy) for n in unit})
    return found


def beside(places, name):
    """The place of section `name` at the left of the one it belongs beside (BESIDE), their lower edges in line; its own
    where that one is off or it has none."""
    place, by = places[name], places.get(BESIDE.get(name))
    if by is None or not by.visible:
        return place
    return replace(place, x=by.x - GAP - place.width, y=by.y + by.height - place.height)


def _kept_at(start, size, low, room, new):
    """Where a stretch of `size` at `start` begins once it is `new` long, on a screen from `low`, `room` long: as far along as
    it was, so what was at an edge or in the middle stays there."""
    free = room - size
    share = min(max((start - low) / free, 0.0), 1.0) if free > 0 else 0.5
    return round(low + share * (room - new))


def resized(places, sizes, screens):
    """`places` {name: SectionPlace} with each section's box as large as `sizes` {name: (width, height)} says, those at an edge
    of their screen or in its middle still there, a group's sections as far from each other as their sizes ask."""
    units = {}
    for name in sizes:
        units.setdefault(places[name].group or f' {name}', []).append(name)
    found = dict(places)
    for names in units.values():
        old = {n: (places[n].x, places[n].y, places[n].width, places[n].height) for n in names}
        x, y, width, height = _round(list(old.values()))
        screen = screen_of((x, y, width, height), screens)
        if screen is None:
            continue
        across = max(sizes[n][0] / max(old[n][2], 1) for n in names)
        down = max(sizes[n][1] / max(old[n][3], 1) for n in names)
        inside = {
            n: (round((old[n][0] - x) * across), round((old[n][1] - y) * down), *sizes[n]) for n in names
        }
        _x, _y, new_width, new_height = _round(list(inside.values()))
        to_x = _kept_at(x, width, screen[0], screen[2], new_width)
        to_y = _kept_at(y, height, screen[1], screen[3], new_height)
        for n, (dx, dy, w, h) in inside.items():
            found[n] = replace(places[n], x=to_x + dx, y=to_y + dy, width=w, height=h)
    return found
