"""Fetch site icons asynchronously from the registered site, with a local PNG cache."""
from __future__ import annotations

import hashlib
import os
import time
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QIcon, QImageReader, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QApplication

MAX_BYTES = 512 * 1024
CACHE_SECONDS = 30 * 24 * 3600


def web_origin(address: str) -> str:
    try:
        parts = urlsplit(address)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
            return ""
        _ = parts.port
        return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), "/", "", ""))
    except ValueError:
        return ""


class IconLinks(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base, self.urls = base, []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "link" or len(self.urls) >= 8:
            return
        values = dict(attrs)
        rel = (values.get("rel") or "").lower().split()
        if "icon" not in rel and "apple-touch-icon" not in rel:
            return
        url = urljoin(self.base, values.get("href") or "")
        if web_origin(url) and url not in self.urls:
            self.urls.append(url)


def image_from_bytes(data: bytes):
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer)
    size = reader.size()
    if not size.isValid() or max(size.width(), size.height()) > 2048:
        return None
    image = reader.read()
    if image.isNull():
        return None
    from PySide6.QtCore import Qt
    return image.scaled(128, 128, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


class FaviconStore(QObject):
    changed = Signal(str)

    def __init__(self, cache_dir: Path, parent=None, *, network=True):
        super().__init__(parent)
        self.cache_dir = cache_dir
        self.network = network
        self.manager = QNetworkAccessManager(self)
        self.icons = {}
        self.attempted = set()
        self.pending = set()
        self.queue = deque()
        self.active = 0

    def cache_path(self, origin):
        return self.cache_dir / (hashlib.sha256(origin.encode()).hexdigest() + ".png")

    def icon_for(self, address, *, retry=False):
        origin = web_origin(address)
        if not origin:
            return QIcon()
        # A manual save retries failed/offline lookups without duplicating
        # queued or active requests. Ordinary painting does not retry.
        if retry and origin not in self.pending and origin not in self.icons:
            self.attempted.discard(origin)
        if origin not in self.attempted:
            self.attempted.add(origin)
            path = self.cache_path(origin)
            fresh = False
            try:
                if path.stat().st_size <= MAX_BYTES:
                    image = image_from_bytes(path.read_bytes())
                    if image is not None:
                        self.icons[origin] = QIcon(QPixmap.fromImage(image))
                        fresh = time.time() - path.stat().st_mtime < CACHE_SECONDS
            except OSError:
                pass
            if self.network and not fresh:
                self.pending.add(origin)
                self.queue.append(origin)
                QTimer.singleShot(0, self.pump)
        return self.icons.get(origin, QIcon())

    def pump(self):
        while self.queue and self.active < 4:
            origin = self.queue.popleft()
            self.active += 1
            self.fetch(origin, urljoin(origin, "favicon.ico"), "icon", [], 0)

    def fetch(self, origin, url, kind, candidates, attempt):
        request = QNetworkRequest(QUrl(url))
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, "EdgeDock/0.1 (site icon)")
        request.setTransferTimeout(4000)
        request.setMaximumRedirectsAllowed(3)
        request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        request.setAttribute(QNetworkRequest.Attribute.CookieLoadControlAttribute, QNetworkRequest.LoadControl.Manual)
        request.setAttribute(QNetworkRequest.Attribute.CookieSaveControlAttribute, QNetworkRequest.LoadControl.Manual)
        request.setAttribute(QNetworkRequest.Attribute.AuthenticationReuseAttribute, QNetworkRequest.LoadControl.Manual)
        reply = self.manager.get(request)
        data = bytearray()
        overflow = [False]

        def read():
            chunk = bytes(reply.readAll())
            if len(data) + len(chunk) > MAX_BYTES:
                overflow[0] = True
                reply.abort()
            else:
                data.extend(chunk)

        def done():
            read()
            success = not overflow[0] and reply.error() == QNetworkReply.NetworkError.NoError
            image = image_from_bytes(bytes(data)) if success and kind == "icon" else None
            final_url = reply.url().toString()
            reply.deleteLater()
            if image is not None:
                self.icons[origin] = QIcon(QPixmap.fromImage(image))
                try:
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    image.save(str(self.cache_path(origin)), "PNG")
                except OSError:
                    pass
                self.changed.emit(origin)
                self.finish(origin)
            elif kind == "icon" and attempt == 0:
                self.fetch(origin, origin, "html", [], 1)
            else:
                links = candidates
                if success and kind == "html":
                    parser = IconLinks(final_url)
                    parser.feed(bytes(data).decode("utf-8", errors="replace"))
                    links = parser.urls[:3]
                if links and attempt < 4:
                    self.fetch(origin, links[0], "icon", links[1:], attempt + 1)
                else:
                    self.finish(origin)

        reply.readyRead.connect(read)
        reply.finished.connect(done)

    def finish(self, origin):
        self.pending.discard(origin)
        self.active -= 1
        QTimer.singleShot(0, self.pump)


def favicon_store():
    app = QApplication.instance()
    if not hasattr(app, "_edgedock_favicons"):
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".cache")))
        app._edgedock_favicons = FaviconStore(base / "EdgeDock" / "icons", app,
                                              network=os.environ.get("EDGEDOCK_NO_ICON_NETWORK") != "1")
    return app._edgedock_favicons
