"""A wheel-driven curved carousel using the same launcher buttons as bar mode."""
from __future__ import annotations

import math

from PySide6.QtCore import QEasingCurve, Property, QPropertyAnimation
from PySide6.QtWidgets import QWidget


class DialSurface(QWidget):
    def __init__(self, entries, dock, button_class):
        super().__init__()
        self.dock = dock
        self._position = 0.0
        self.target_position = 0.0
        self.setStyleSheet("background: transparent;")
        self.setToolTip("마우스 휠로 다이얼 회전 · 아이콘을 클릭하여 실행")
        self.buttons = []
        for entry in entries:
            button = button_class(entry, dock.launch, self)
            button.setFixedWidth(72)
            button.edit_requested.connect(dock.edit_entry)
            button.remove_requested.connect(dock.remove_entry)
            button.setProperty("dialSelected", False)
            self.buttons.append(button)
        self.animation = QPropertyAnimation(self, b"position", self)
        self.animation.setDuration(170)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def get_position(self):
        return self._position

    def set_position(self, value):
        self._position = float(value)
        self.position_buttons()

    position = Property(float, get_position, set_position)

    def resizeEvent(self, event):
        self.position_buttons()
        super().resizeEvent(event)

    def position_buttons(self):
        count = len(self.buttons)
        if not count:
            return
        radius = max(56.0, self.height() / 2 - 45)
        center_x = self.width() + 17
        center_y = self.height() / 2
        for index, button in enumerate(self.buttons):
            delta = (index - self._position + count / 2) % count - count / 2
            angle = delta * 25
            visible = abs(angle) <= 77
            button.setVisible(visible)
            if visible:
                radians = math.radians(angle)
                x = center_x - radius * math.cos(radians)
                y = center_y + radius * math.sin(radians)
                button.move(round(x - button.width() / 2), round(y - button.height() / 2))
                button.setProperty("dialSelected", abs(delta) < .25)
                button.update()
        self.dock.update_dial_mask()

    def rotate(self, steps: int):
        if len(self.buttons) < 2:
            return
        self.animation.stop()
        self.target_position += steps
        self.animation.setStartValue(self._position)
        self.animation.setEndValue(self.target_position)
        self.animation.start()

    def wheelEvent(self, event):
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if delta:
            self.rotate(-1 if delta > 0 else 1)
            event.accept()
        else:
            event.ignore()
