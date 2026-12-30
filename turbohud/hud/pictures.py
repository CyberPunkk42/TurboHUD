"""Drawing the player's own images (core.pictures)."""

import logging
from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter, QPen

log = logging.getLogger(__name__)

LARGEST = 4096  # pixels: a larger image is made smaller as it is read
MISSING = '#ff6b6b'

_folder = None
_read = {}  # file name -> (its time and size on the disk, its QImage)
_fitted = {}  # (file name, that time and size, width, height) -> the QImage at that size
FITTED_MOST = 24


def set_images_folder(folder):
    global _folder
    _folder = folder
    _read.clear()
    _fitted.clear()


def _stamp(path):
    found = path.stat()
    return found.st_mtime_ns, found.st_size


def image_size(path):
    """(width, height) of an image file, or None where Qt cannot read it."""
    reader = QImageReader(str(path))
    size = reader.size()
    if not size.isValid() or not reader.canRead():
        return None
    return size.width(), size.height()


def read_image(name):
    """(what tells this version of the file, its QImage) of the image `name` in the folder; None where it cannot be read. The
    disk is looked at once: forget_images() after the files may have changed."""
    if name in _read:
        return _read[name]
    found = None
    if _folder is not None and name:
        path = Path(_folder) / name
        try:
            stamp = _stamp(path)
            reader = QImageReader(str(path))
            size = reader.size()
            if max(size.width(), size.height()) > LARGEST:
                reader.setScaledSize(size.scaled(QSize(LARGEST, LARGEST), Qt.KeepAspectRatio))
            image = reader.read()
            if not image.isNull():
                found = stamp, image.convertToFormat(QImage.Format_ARGB32_Premultiplied)
        except OSError:
            pass
        if found is None:
            log.info('image not found or not readable: %s', path.name)
    _read[name] = found
    return found


def forget_images():
    """Read the files again when next drawn: some may be new, changed or gone."""
    _read.clear()


def _at_size(name, stamp, image, width, height):
    """The image at `width` x `height` pixels: scaled once, not at every frame."""
    key = name, stamp, width, height
    if key not in _fitted:
        while len(_fitted) >= FITTED_MOST:
            _fitted.pop(next(iter(_fitted)))
        _fitted[key] = image.scaled(width, height, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return _fitted[key]


def draw_picture(painter, width, height, picture, placing=False):
    """The Picture in a box `width` x `height`. `placing`: move mode, where a missing file is said."""
    found = read_image(picture.file)
    if found is None:
        if placing and picture.file:
            painter.setPen(QPen(QColor(MISSING), 1))
            box = QRectF(4, 4, width - 8, height - 8)
            painter.drawText(box, int(Qt.AlignCenter | Qt.TextWordWrap), f'{picture.file} is missing')
        return
    stamp, image = found
    across, down = float(width), float(height)
    if picture.keep_shape:
        scale = min(width / image.width(), height / image.height())
        across, down = image.width() * scale, image.height() * scale
    ratio = painter.device().devicePixelRatioF()
    pixels = max(round(across * ratio), 1), max(round(down * ratio), 1)
    painter.save()
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.setOpacity(painter.opacity() * picture.opacity / 100)
    target = QRectF((width - across) / 2, (height - down) / 2, across, down)
    painter.drawImage(target, _at_size(picture.file, stamp, image, *pixels))
    painter.restore()
