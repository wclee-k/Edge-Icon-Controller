import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from edgedock.favicons import FaviconStore, IconLinks, image_from_bytes, web_origin

APP = QApplication.instance() or QApplication([])


class FaviconTests(unittest.TestCase):
    def test_saving_retries_a_failed_lookup_without_duplicate_requests(self):
        image = QImage(32, 32, QImage.Format.Format_ARGB32)
        image.fill(QColor("#bd351d"))
        output = QBuffer()
        output.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(output, "PNG")
        png = bytes(output.data())
        available, requests = threading.Event(), []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_GET(self):
                requests.append(self.path)
                body = png if available.is_set() else b"missing"
                self.send_response(200 if available.is_set() else 404)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                store = FaviconStore(Path(directory))
                origin = f"http://127.0.0.1:{server.server_port}/"
                store.icon_for(origin)
                for _ in range(120):
                    QTest.qWait(25)
                    if requests and not store.pending: break
                self.assertEqual(requests, ["/favicon.ico", "/"])
                self.assertTrue(store.icon_for(origin).isNull())
                available.set()
                store.icon_for(origin, retry=True)
                store.icon_for(origin, retry=True)
                for _ in range(120):
                    QTest.qWait(25)
                    if origin in store.icons: break
                self.assertFalse(store.icon_for(origin).isNull())
                self.assertEqual(requests, ["/favicon.ico", "/", "/favicon.ico"])
                self.assertEqual(store.pending, set())
                self.assertEqual(store.active, 0)
                store.deleteLater()
                APP.processEvents()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_discovery_accepts_web_links_and_strips_private_path(self):
        self.assertEqual(web_origin("https://Example.com/private?token=secret"), "https://example.com/")
        self.assertEqual(web_origin("https://user:secret@example.com"), "")
        parser = IconLinks("https://example.com/")
        parser.feed('<link rel="shortcut icon" href="/assets/logo.png"><link rel="icon" href="file:///secret">')
        self.assertEqual(parser.urls, ["https://example.com/assets/logo.png"])
        self.assertIsNone(image_from_bytes(b"not an image"))

    def test_icon_fetch_discovers_real_image_caches_and_uses_no_proxy(self):
        image = QImage(32, 32, QImage.Format.Format_ARGB32)
        image.fill(QColor("#03c75a"))
        output = QBuffer()
        output.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(output, "PNG")
        png = bytes(output.data())
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_GET(self):
                requests.append(self.path)
                body = png if self.path == "/logo.png" else b'<link rel="icon" href="/logo.png">'
                self.send_response(404 if self.path == "/favicon.ico" else 200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                store = FaviconStore(Path(directory))
                origin = f"http://127.0.0.1:{server.server_port}/"
                store.icon_for(origin + "private?secret=1")
                for _ in range(120):
                    QTest.qWait(25)
                    if origin in store.icons:
                        break
                self.assertIn(origin, store.icons)
                self.assertEqual(requests, ["/favicon.ico", "/", "/logo.png"])
                self.assertTrue(store.cache_path(origin).exists())
                offline = FaviconStore(Path(directory), network=False)
                self.assertFalse(offline.icon_for(origin).isNull())
                self.assertFalse(offline.queue)
                store.deleteLater()
                offline.deleteLater()
                APP.processEvents()
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
