"""The blue and yellow flags in one spot (asked for by the user on 2026-11-11). A player may
place both in the same spot. Stacked one next to the other, they covered twice as much of the
track (seen by the user), so where both are out and their boxes overlap they are combined
instead: the yellow box alone, where and as large as it is, and no separate blue card. With the
option "Blue frame on the yellow flag" (off at first, asked for by the user on 2026-12-15: most
players place the two apart) it gets a blue frame, in the blue flag's colour and fade. Placed
apart, each shows in its own spot. Nothing is ever moved. Places are (x, y, width, height) in screen pixels.
"""

FLAG_SECTIONS = ('yellowflag', 'blueflag')


def overlap(a, b):
    """Whether boxes `a` and `b` share any area."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def combined(yellow_place, blue_place, yellow_out, blue_out):
    """Whether the yellow box stands for both flags: both out, overlapping."""
    return bool(yellow_out and blue_out) and overlap(yellow_place, blue_place)


def blue_shown(name, blue, together, frame):
    """The blue flag's opacity `blue` as section `name` draws it, or None: the blue flag's own card unless the
    yellow box stands for both (`together`), and the yellow box's frame then, with the option on (`frame`). No other
    section has it: the Penalties box got a blue frame with every blue flag (the user, 2026-12-18)."""
    if name == 'blueflag':
        return None if together else blue
    if name == 'yellowflag':
        return blue if together and frame else None
    return None
