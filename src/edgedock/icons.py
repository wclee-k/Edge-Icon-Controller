"""Local vector/native icons and asynchronously cached website favicons."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from collections import OrderedDict
from urllib.parse import urlsplit

from PySide6.QtCore import QByteArray, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRegion
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFileIconProvider

ASSETS = Path(__file__).parent / "assets" / "icons"
_GLOSS_CACHE: OrderedDict[tuple[int, int, bool], QIcon] = OrderedDict()


def app_icon() -> QIcon:
    return QIcon(str(ASSETS.parent / "edge-icon-controller.ico"))


STROKES = {
    "apps": ''.join(f'<circle cx="{x}" cy="{y}" r="1" fill="currentColor"/>' for y in (6, 12, 18) for x in (6, 12, 18)),
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "settings": '<path d="m9.2 3-.7 2.2-2 .9L4.4 5 2.8 8l1.7 1.7v2.6L2.8 14l1.6 3 2.1-1.1 2 .9.7 2.2h3.6l.7-2.2 2-.9 2.1 1.1 1.6-3-1.7-1.7V9.7L19.2 8l-1.6-3-2.1 1.1-2-.9-.7-2.2Z"/><circle cx="11" cy="11" r="3"/>',
    "pin": '<path d="m16 3 5 5-3 1-4 5v4l-4-4-4-4h4l5-4Z"/><path d="m10 14-6 6"/>',
    "pin-off": '<path d="m3 3 18 18M15 3l6 5-3 1-2 3M11 7l-1 3H6l8 8v-4M10 14l-6 6"/>',
    "up": '<path d="m6 14 6-6 6 6"/>',
    "down": '<path d="m6 10 6 6 6-6"/>',
    "trash": '<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/>',
    "edit": '<path d="m14 5 5 5M4 20l5-1 12-12-5-5L4 14Z"/>',
    "link": '<path d="m10 13 4-4M8 16l-1 1a4 4 0 0 1-6-6l5-5a4 4 0 0 1 6 0M12 8l1-1a4 4 0 0 1 6 6l-5 5a4 4 0 0 1-6 0" transform="translate(2 1)"/>',
    "app": '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M3 9h18M9 9v12"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "dock": '<rect x="6" y="2" width="12" height="20" rx="4"/><path d="M10 7h4M10 12h4M10 17h4"/>',
}


def line_icon(name: str, color: str = "#e4e8ef", size: int = 24) -> QIcon:
    body = STROKES.get(name, STROKES["link"])
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pixmap)


@lru_cache(maxsize=256)
def native_icon(path: str) -> QIcon:
    from PySide6.QtCore import QFileInfo
    return QFileIconProvider().icon(QFileInfo(path))


def openai_variant(entry) -> str | None:
    target = entry.target.casefold()
    if entry.kind == "installed":
        if target.startswith("openai.chatgpt-desktop_"):
            return "classic"
        if target.startswith("openai.codex_"):
            return "transparent"
    if entry.icon == "openai":
        return "transparent"
    if entry.kind == "website" and entry.icon in {"auto", "link"}:
        try:
            host = urlsplit(entry.target).hostname or ""
        except ValueError:
            return None
        if host in {"chatgpt.com", "www.chatgpt.com", "chat.openai.com"}:
            return "transparent"
    return None


@lru_cache(maxsize=8)
def openai_icon(variant: str, size: int = 44) -> QIcon:
    pixmap = QPixmap(size*4, size*4)
    pixmap.setDevicePixelRatio(4)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    if variant == "classic":
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(1, 1, size-2, size-2))
        inset = size*.21
    else:
        inset = 1.5
    svg = (ASSETS / "openai.svg").read_text(encoding="utf-8")
    svg = svg.replace("<path ", '<path fill="#111111" ')
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(inset, inset, size-2*inset, size-2*inset))
    painter.end()
    return QIcon(pixmap)


@lru_cache(maxsize=8)
def claude_icon(size: int = 44) -> QIcon:
    pixmap = QPixmap(size*4, size*4)
    pixmap.setDevicePixelRatio(4)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    svg = (ASSETS / "claude.svg").read_text(encoding="utf-8")
    svg = svg.replace("<path ", '<path fill="#d97757" ')
    QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(1.5, 1.5, size-3, size-3))
    painter.end()
    return QIcon(pixmap)


def entry_icon(entry) -> QIcon:
    variant = openai_variant(entry)
    if variant:
        return openai_icon(variant)
    if entry.icon == "claude" or (entry.kind == "installed" and entry.target.casefold().startswith("claude_")):
        return claude_icon()
    if entry.kind == "website" and entry.icon in {"auto", "link"}:
        try:
            if urlsplit(entry.target).hostname in {"claude.ai", "www.claude.ai"}:
                return claude_icon()
        except ValueError:
            pass
    if entry.kind == "installed" and entry.icon in {"installed", "native", "auto"}:
        from .installed import shell_app_icon
        icon = shell_app_icon(entry.target)
        if not icon.isNull():
            return icon
    if entry.kind == "website" and entry.icon in {"auto", "link"}:
        from .favicons import favicon_store, web_origin
        icon = favicon_store().icon_for(entry.target)
        if not icon.isNull():
            return icon
        host = urlsplit(web_origin(entry.target)).hostname or ""
        if host == "naver.com" or host.endswith(".naver.com"):
            return tile_icon("naver", "#03c75a", "N")
    if entry.icon == "native" and entry.kind in {"application", "file", "folder"}:
        icon = native_icon(entry.target)
        if not icon.isNull():
            return icon
    return tile_icon(entry.icon, entry.color, entry.name)


def _tint_alpha(source: QPixmap, color: QColor) -> QPixmap:
    """Color only the original silhouette, including holes and irregular icons."""
    tinted = QPixmap(source.size())
    tinted.setDevicePixelRatio(source.devicePixelRatio())
    tinted.fill(Qt.GlobalColor.transparent)
    painter = QPainter(tinted)
    painter.drawPixmap(0, 0, source)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(QRectF(0, 0, source.width()/source.devicePixelRatio(),
                            source.height()/source.devicePixelRatio()), color)
    painter.end()
    return tinted


def _contour_light(source: QPixmap, dx: float, dy: float, color: QColor) -> QPixmap:
    edge = QPixmap(source.size())
    edge.setDevicePixelRatio(source.devicePixelRatio())
    edge.fill(Qt.GlobalColor.transparent)
    painter = QPainter(edge)
    painter.drawPixmap(0, 0, source)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    painter.drawPixmap(QPointF(dx, dy), source)
    painter.end()
    return _tint_alpha(edge, color)


def glossy_icon(source: QIcon, size: int = 44, *, preserve_face: bool = False) -> QIcon:
    """B style: an offset shadow, colored thickness and a polished glass face.

    Render once per source cache key at 4x density. Source icons and favicon
    files remain intact; a newly downloaded favicon receives a new cache key.
    All layers follow source alpha rather than a generic square icon mask.
    """
    if source.isNull():
        return source
    key = (source.cacheKey(), size, preserve_face)
    if key in _GLOSS_CACHE:
        _GLOSS_CACHE.move_to_end(key)
        return _GLOSS_CACHE[key]
    density = 4
    pixmap = QPixmap(size*density, size*density)
    pixmap.setDevicePixelRatio(density)
    pixmap.fill(Qt.GlobalColor.transparent)
    face = QPixmap(pixmap.size())
    face.setDevicePixelRatio(density)
    face.fill(Qt.GlobalColor.transparent)
    painter = QPainter(face)
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
    raw = source.pixmap(size*density, size*density)
    if raw.isNull():
        painter.end()
        return source
    source_rect = raw.rect()
    if raw.hasAlphaChannel():
        bounds = QRegion(raw.mask()).boundingRect()
        if not bounds.isEmpty():
            source_rect = bounds.adjusted(-2, -2, 2, 2).intersected(raw.rect())
    area = QRectF(2, 1.5, size-4, size-5)
    fitted = QSizeF(source_rect.size()).scaled(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
    target = QRectF(QPointF(), fitted)
    target.moveCenter(area.center())
    painter.drawPixmap(target, raw, QRectF(source_rect))
    painter.end()

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    # Soft contact shadow is offset down/right, never a centered halo.
    for offset, alpha in ((3.1, 15), (2.4, 24), (1.7, 36)):
        shadow = _tint_alpha(face, QColor(0, 0, 0, alpha))
        painter.drawPixmap(QPointF(.5, offset), shadow)
        painter.drawPixmap(QPointF(1.0, offset-.4), shadow)
    painter.drawPixmap(QPointF(0, 1.6), face)
    painter.drawPixmap(QPointF(0, 1.6), _tint_alpha(face, QColor(0, 0, 0, 125)))

    if preserve_face:
        # Native artwork already has its own finish. Keep its exact face colors
        # and transparent cutouts, with only an offset extruded edge/shadow.
        painter.drawPixmap(0, 0, face)
        painter.end()
        result = QIcon(pixmap)
        _GLOSS_CACHE[key] = result
        if len(_GLOSS_CACHE) > 256:
            _GLOSS_CACHE.popitem(last=False)
        return result

    finish = QPixmap(face)
    surface = QPainter(finish)
    surface.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
    # Keep the brand-color face untouched; reflections belong to the rim.
    shine = QLinearGradient(0, 1.5, 0, size*.20)
    shine.setColorAt(0, QColor(255, 255, 255, 38))
    shine.setColorAt(.3, QColor(255, 255, 255, 12))
    shine.setColorAt(.65, QColor(255, 255, 255, 0))
    shine.setColorAt(1, QColor(255, 255, 255, 0))
    surface.fillRect(QRectF(0, 0, size, size), shine)
    lower = QLinearGradient(0, size*.83, 0, size-2)
    lower.setColorAt(0, QColor(0, 0, 0, 0))
    lower.setColorAt(.7, QColor(0, 0, 0, 18))
    lower.setColorAt(1, QColor(0, 0, 0, 70))
    surface.fillRect(QRectF(0, 0, size, size), lower)
    glint = QLinearGradient(0, 3, 0, size*.17)
    glint.setColorAt(0, QColor(255, 255, 255, 90))
    glint.setColorAt(.4, QColor(255, 255, 255, 28))
    glint.setColorAt(1, QColor(255, 255, 255, 0))
    surface.setPen(Qt.PenStyle.NoPen)
    surface.setBrush(glint)
    surface.drawEllipse(QRectF(6, 3, size*.45, size*.09))
    surface.end()
    painter.drawPixmap(0, 0, finish)
    # A broad inner bevel plus a thin reflected rim gives the approved B finish.
    painter.drawPixmap(0, 0, _contour_light(face, 1.3, 1.6, QColor(255, 255, 255, 35)))
    painter.drawPixmap(0, 0, _contour_light(face, -1.8, -2.2, QColor(5, 18, 29, 115)))
    painter.drawPixmap(0, 0, _contour_light(face, .45, .6, QColor(255, 255, 255, 100)))
    painter.drawPixmap(0, 0, _contour_light(face, -.5, -.65, QColor(231, 250, 255, 40)))
    painter.end()
    result = QIcon(pixmap)
    _GLOSS_CACHE[key] = result
    if len(_GLOSS_CACHE) > 256:
        _GLOSS_CACHE.popitem(last=False)
    return result


def shortcut_icon(entry) -> QIcon:
    variant = openai_variant(entry)
    preserve = variant == "transparent" or entry.icon == "claude" or (
        variant != "classic" and entry.icon in {"native", "installed", "auto", "link"}
    )
    return glossy_icon(entry_icon(entry), preserve_face=preserve)


@lru_cache(maxsize=256)
def tile_icon(name: str, color: str = "#3b82f6", label: str = "", size: int = 40) -> QIcon:
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    box = QRectF(1, 1, size - 2, size - 2)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    if name == "youtubemusic":
        painter.drawEllipse(box)
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(2, 11)
        path.lineTo(2, 8)
        path.quadTo(2, 5, 5, 5)
        path.lineTo(15, 5)
        path.lineTo(19, 9)
        path.lineTo(size - 5, 9)
        path.quadTo(size - 2, 9, size - 2, 12)
        path.lineTo(size - 2, size - 6)
        path.quadTo(size - 2, size - 3, size - 5, size - 3)
        path.lineTo(5, size - 3)
        path.quadTo(2, size - 3, 2, size - 6)
        path.closeSubpath()
        painter.drawPath(path)
        painter.setBrush(QColor("#ffd365"))
        painter.drawRoundedRect(QRectF(2, 12, size - 4, size - 15), 3, 3)
    else:
        painter.drawRoundedRect(box, 9 if name != "youtube" else 11, 9 if name != "youtube" else 11)
    path = ASSETS / f"{name}.svg"
    if name == "youtube":
        painter.setBrush(QColor("#ffffff"))
        triangle = QPainterPath()
        triangle.moveTo(16, 12)
        triangle.lineTo(29, 20)
        triangle.lineTo(16, 28)
        triangle.closeSubpath()
        painter.drawPath(triangle)
    elif name in {"openai", "youtubemusic"} and path.is_file():
        svg = path.read_text(encoding="utf-8").replace("<path ", '<path fill="#ffffff" ')
        inset = 6 if name != "youtube" else 5
        QSvgRenderer(QByteArray(svg.encode())).render(painter, QRectF(inset, inset, size - 2 * inset, size - 2 * inset))
    elif name == "gmail":
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#4285f4"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(8, 13), QPointF(8, 29))
        painter.setPen(QPen(QColor("#34a853"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(32, 13), QPointF(32, 29))
        painter.setPen(QPen(QColor("#ea4335"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline([QPointF(8, 12), QPointF(20, 22), QPointF(32, 12)])
    elif name == "calculator":
        painter.setBrush(QColor("#dbe5ee"))
        painter.drawRoundedRect(QRectF(8, 6, 24, 28), 3, 3)
        painter.setBrush(QColor("#87b7dd"))
        painter.drawRoundedRect(QRectF(11, 9, 18, 6), 1, 1)
        for row in range(3):
            for col in range(3):
                painter.setBrush(QColor("#347fe3" if col == 2 else "#7e8c9d"))
                painter.drawRoundedRect(QRectF(11 + col * 6.5, 18 + row * 5, 4.5, 3.5), .8, .8)
    elif name != "folder":
        painter.setPen(QColor("#172237" if QColor(color).lightness() > 180 else "#ffffff"))
        font = QFont("Segoe UI", 17)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, (label.strip()[:1] or "E").upper())
    painter.end()
    return QIcon(pixmap)
