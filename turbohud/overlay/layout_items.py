"""Drops the Python objects PySide makes for the items of a layout that is added to another one.

QBoxLayout.addLayout and its like make one for each item inside and keep it with the parent (PySide 6.11's addLayoutOwnership),
but Qt deletes an item, unknown to PySide, as its widget is moved or deleted. The object left stands for freed memory: the
next thing Qt puts there comes to Python as a QWidgetItem ("'QWidgetItem' object has no attribute 'unpolish'") or crashes it
(2026-12-26). Importing this module mends those calls for the whole process."""

import functools

import shiboken6
from PySide6.QtWidgets import QBoxLayout, QGridLayout, QSpacerItem, QWidgetItem

ITEMS = (QWidgetItem, QSpacerItem)  # not a layout inside: a QObject, whose end PySide is told of


def forget_items(layout):
    """Drop the Python objects of `layout`'s items, also in the layouts inside; Qt's own stay as they are."""
    own = getattr(layout, '_items', None)  # a folding layout (overlay.flow) keeps its items itself
    for index in range(layout.count()):
        item = layout.itemAt(index)
        kind = type(item)
        if kind in ITEMS:
            (address,) = shiboken6.getCppPointer(item)
            shiboken6.invalidate(item)
            if own is not None:
                own[index] = shiboken6.wrapInstance(address, kind)  # held by it alone, gone with its takeAt
        elif item.layout() is not None:
            forget_items(item.layout())


def _mend(owner, name, place):
    """`owner`'s method `name`, whose argument number `place` is the layout added, then forgets its items."""
    add = getattr(owner, name)
    if hasattr(add, '__wrapped__'):
        return  # mended already

    @functools.wraps(add)
    def mended(self, *args, **kwargs):
        done = add(self, *args, **kwargs)
        forget_items(args[place])
        return done

    setattr(owner, name, mended)


_mend(QBoxLayout, 'addLayout', 0)
_mend(QBoxLayout, 'insertLayout', 1)
_mend(QGridLayout, 'addLayout', 0)
