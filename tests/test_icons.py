import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ['EDGEDOCK_NO_ICON_NETWORK'] = '1'

import unittest
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

from edgedock.icons import entry_icon, glossy_icon, openai_icon, shortcut_icon, tile_icon
from edgedock.model import Entry

APP = QApplication.instance() or QApplication([])


class GlossyIconsTests(unittest.TestCase):
    def test_visible_marks_match_the_classic_white_circle_size(self):
        extents = []
        for target in ('OpenAI.ChatGPT-Desktop_example!ChatGPT',
                       'OpenAI.Codex_example!App', 'Claude_example!Claude'):
            image = shortcut_icon(Entry('App', target, 'installed', 'installed')).pixmap(176,176).toImage()
            points = [(x,y) for y in range(image.height()) for x in range(image.width())
                      if image.pixelColor(x,y).alpha() > 200]
            extents.append((max(x for x,y in points)-min(x for x,y in points)+1,
                            max(y for x,y in points)-min(y for x,y in points)+1))
        # Four physical pixels are one logical pixel in the shipped 44px icon.
        for width, height in extents[1:]:
            self.assertLessEqual(abs(width-extents[0][0]), 4)
            self.assertLessEqual(abs(height-extents[0][1]), 4)

    def test_automatic_website_preview_accepts_other_hosts_and_incomplete_input(self):
        for target in ('https://www.naver.com', 'https://example.com', 'https://['):
            with self.subTest(target=target):
                self.assertFalse(entry_icon(Entry('Site', target, icon='auto')).isNull())

    def test_claude_uses_its_vivid_orange_mark_without_an_added_background(self):
        entry = Entry('Claude', 'Claude_example!Claude', 'installed', 'installed')
        image = entry_icon(entry).pixmap(176,176).toImage()
        self.assertEqual(image.pixelColor(88,88).name(), '#d97757')
        self.assertEqual(image.pixelColor(0,0).alpha(), 0)
        self.assertFalse(any(image.pixelColor(x,y).alpha()>250 and image.pixelColor(x,y).red()>245
                             for y in range(image.height()) for x in range(image.width())))

    def test_classic_white_disc_and_codex_transparent_black_mark_follow_app_identity(self):
        classic = Entry('ChatGPT Classic', 'OpenAI.ChatGPT-Desktop_example!ChatGPT', 'installed', 'installed')
        codex = Entry('ChatGPT', 'OpenAI.Codex_example!App', 'installed', 'installed')
        self.assertEqual(entry_icon(classic).cacheKey(), openai_icon('classic').cacheKey())
        self.assertEqual(entry_icon(codex).cacheKey(), openai_icon('transparent').cacheKey())
        transparent = entry_icon(codex).pixmap(176, 176).toImage()
        disc = entry_icon(classic).pixmap(176, 176).toImage()
        white = lambda image: sum(image.pixelColor(x,y).alpha()>250 and image.pixelColor(x,y).red()>245
                                  for y in range(image.height()) for x in range(image.width()))
        self.assertGreater(white(disc), 1000)
        self.assertEqual(white(transparent), 0)
        self.assertEqual(disc.pixelColor(0,0).alpha(), 0)
        self.assertTrue(any(transparent.pixelColor(x,88).alpha()>200 for x in range(176)))

    def test_native_color_face_and_transparency_are_not_whitened(self):
        source = QPixmap(96, 96)
        source.fill(Qt.GlobalColor.transparent)
        painter = QPainter(source)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#d97757'))
        painter.drawRect(36, 6, 24, 84)
        painter.drawRect(6, 36, 84, 24)
        painter.end()
        image = glossy_icon(QIcon(source), preserve_face=True).pixmap(176,176).toImage()
        self.assertEqual(image.pixelColor(88,88).name(), '#d97757')
        self.assertEqual(image.pixelColor(5,5).alpha(), 0)

    def test_gloss_does_not_wash_out_the_brand_color_face(self):
        for value in ('#d97757', '#03c75a', '#ff0033', '#146bdf'):
            with self.subTest(color=value):
                source = QPixmap(96, 96)
                source.fill(QColor(value))
                image = glossy_icon(QIcon(source)).pixmap(176, 176).toImage()
                self.assertEqual(image.pixelColor(88, 88).name(), value)

    def test_rectangular_native_or_favicon_canvas_keeps_its_proportions(self):
        source = QPixmap(96, 48)
        source.fill(QColor('#16bdb1'))
        image = glossy_icon(QIcon(source)).pixmap(176, 176).toImage()
        opaque = [(x, y) for y in range(image.height()) for x in range(image.width())
                  if image.pixelColor(x, y).alpha() > 200]
        width = max(x for x, _ in opaque)-min(x for x, _ in opaque)+1
        height = max(y for _, y in opaque)-min(y for _, y in opaque)+1
        # Extra lower bevel adds slight height; the source must never turn square.
        self.assertGreater(width/height, 1.7)
        self.assertLess(width/height, 2.1)

    def test_source_pixels_are_unchanged_and_new_sources_refresh_cached_finish(self):
        red = tile_icon('letter', '#df1928', 'R')
        blue = tile_icon('letter', '#196adf', 'B')
        before = red.pixmap(80, 80).toImage()
        decorated = glossy_icon(red)
        self.assertEqual(red.pixmap(80, 80).toImage(), before)
        self.assertEqual(decorated.cacheKey(), glossy_icon(red).cacheKey())
        self.assertNotEqual(decorated.cacheKey(), glossy_icon(blue).cacheKey())
        self.assertNotEqual(decorated.pixmap(44, 44).toImage(), glossy_icon(blue).pixmap(44, 44).toImage())
        self.assertEqual(decorated.pixmap(44, 44).toImage().pixelColor(0, 0).alpha(), 0)

    def test_native_cutout_icon_keeps_hollow_center_and_irregular_silhouette(self):
        pixmap = QPixmap(96, 96)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#16bdb1'))
        painter.drawEllipse(QRectF(8, 8, 80, 80))
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.drawEllipse(QRectF(28, 28, 40, 40))
        painter.end()
        source = QIcon(pixmap)
        image = glossy_icon(source).pixmap(88, 88).toImage()
        self.assertEqual(image.pixelColor(44, 44).alpha(), 0)
        self.assertEqual(image.pixelColor(4, 4).alpha(), 0)
        self.assertTrue(any(image.pixelColor(x, 44).alpha() > 200 for x in range(12, 32)))


if __name__ == '__main__':
    unittest.main()
