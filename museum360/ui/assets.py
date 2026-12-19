"""Loading and drawing images (cached, cover-cropped, rounded)."""

import os

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPixmap, QPainter, QPainterPath

from .theme import ASSETS

_cache = {}


def image_path(name):
    return os.path.join(ASSETS, "images", name)


def pixmap(name):
    """Load once, then reuse. Returns an empty QPixmap if the file is missing,
    so a missing image never crashes the app."""
    if name not in _cache:
        path = image_path(name) if name else ""
        _cache[name] = QPixmap(path) if name and os.path.exists(path) else QPixmap()
    return _cache[name]


def draw_cover(painter, rect, pix, radius=0, align_x=0.5, align_y=0.5):
    """Draw pix to fill rect completely (like CSS object-fit: cover),
    cropping the overflow, with optional rounded corners."""
    rect = QRectF(rect)
    if pix.isNull() or rect.width() <= 0 or rect.height() <= 0:
        return
    scale = max(rect.width() / pix.width(), rect.height() / pix.height())
    sw, sh = rect.width() / scale, rect.height() / scale
    sx = (pix.width() - sw) * align_x
    sy = (pix.height() - sh) * align_y
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    if radius:
        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        painter.setClipPath(path)
    painter.drawPixmap(rect, pix, QRectF(sx, sy, sw, sh))
    painter.restore()


def draw_contain(painter, rect, pix, align=Qt.AlignCenter):
    """Draw pix as large as possible inside rect, keeping its aspect ratio."""
    rect = QRectF(rect)
    if pix.isNull():
        return
    scale = min(rect.width() / pix.width(), rect.height() / pix.height())
    w, h = pix.width() * scale, pix.height() * scale
    x = rect.left() + (rect.width() - w) / 2
    y = rect.top() + (rect.height() - h) / 2
    if align & Qt.AlignBottom:
        y = rect.bottom() - h
    if align & Qt.AlignRight:
        x = rect.right() - w
    painter.save()
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.drawPixmap(QRectF(x, y, w, h), pix, QRectF(pix.rect()))
    painter.restore()
