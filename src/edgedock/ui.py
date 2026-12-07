"""Native, edge-attached launcher and the local shortcut editor."""

from __future__ import annotations

import copy
import sys
from dataclasses import asdict
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve, QEvent, QPoint, QPointF, QPropertyAnimation, QRectF, QSize,
    Qt, QTimer, Signal,
)
from PySide6.QtGui import QAction, QColor, QCursor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient, QRegion
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog,
    QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QLabel,
    QGridLayout, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton,
    QScrollArea, QSlider, QSystemTrayIcon, QTabWidget, QToolButton,
    QVBoxLayout, QWidget,
)

from . import __version__
from .icons import app_icon, shortcut_icon, line_icon, tile_icon
from .favicons import favicon_store
from .installed import InstalledAppsLoader
from .drop import entries_from_mime
from .dial import DialSurface
from .monitors import monitor_key
from .model import Config, ConfigStore, Entry, MAX_ENTRIES, normalize_website, validate_entry
from .platform import launch_entry, set_startup, startup_enabled

STYLE = """
QDialog { background: #191d24; color: #edf1f7; }
QWidget { font-family: 'Malgun Gothic'; font-size: 13px; }
QLabel, QCheckBox { color: #e5eaf2; }
QLabel[muted="true"] { color: #aab4c3; }
QLineEdit, QComboBox { background: #252b35; border: 1px solid #4d5665;
    border-radius: 6px; color: #f2f5f9; padding: 8px 10px; min-height: 20px; }
QLineEdit:focus, QComboBox:focus { border: 1px solid #74a9ff; }
QComboBox QAbstractItemView { background: #252b35; color: #f2f5f9;
    selection-background-color: #2c4c7c; }
QPushButton { color: #e5eaf2; background: #2b323e; border: 1px solid #4a5565;
    padding: 8px 14px; border-radius: 6px; min-height: 20px; }
QPushButton:hover { background: #39465a; border-color: #7da8e8; }
QPushButton:pressed { background: #1f3352; }
QPushButton:disabled { color: #788393; border-color: #343c47; background: #222831; }
QPushButton:default { background: #256cce; border-color: #4d95f5; color: white; }
QPushButton:default:hover { background: #307ee5; }
QListWidget { background: #202630; border: 1px solid #414b59;
    border-radius: 8px; color: #ecf0f7; outline: none; padding: 5px; }
QListWidget::item { padding: 10px 8px; border-radius: 5px; }
QListWidget::item:selected { background: #2b4876; color: white; }
QListWidget::item:hover:!selected { background: #303b4b; }
QTabWidget::pane { border: 1px solid #424c5b; border-radius: 8px; padding: 12px; }
QTabBar::tab { background: #222933; color: #b9c4d4; padding: 10px 18px; }
QTabBar::tab:selected { color: #ffffff; background: #344762; }
QCheckBox { spacing: 8px; padding: 7px 0; }
QCheckBox::indicator { width: 17px; height: 17px; }
QSlider::groove:horizontal { height: 4px; background: #434f60; border-radius: 2px; }
QSlider::handle:horizontal { width: 16px; margin: -6px 0; background: #78aaff; border-radius: 8px; }
QMenu { background: #252b35; color: #edf1f7; border: 1px solid #536075; padding: 5px; }
QMenu::item { padding: 8px 20px; border-radius: 4px; }
QMenu::item:selected { background: #34547d; }
QMenu::separator { height: 1px; background: #46505e; margin: 5px; }
QToolTip { color: #edf1f7; background: #242a33; border: 1px solid #596372;
    border-radius: 5px; padding: 7px; }
QMessageBox { background: #191d24; }
"""


def muted(text: str, parent: QWidget | None = None) -> QLabel:
    label = QLabel(text, parent)
    label.setProperty("muted", True)
    label.setWordWrap(True)
    return label


def tool(name: str, label: str, callback, size: int = 28) -> QToolButton:
    button = QToolButton()
    button.setIcon(line_icon(name, size=20))
    button.setIconSize(QSize(20, 20))
    button.setFixedSize(size, size)
    button.setToolTip(label)
    button.setAccessibleName(label)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet("QToolButton { border: none; border-radius: 6px; background: transparent; }"
                         "QToolButton:hover { background: #3b485c; }"
                         "QToolButton:focus { border: 1px solid #80b0ff; }")
    button.clicked.connect(callback)
    return button


class LaunchButton(QPushButton):
    edit_requested = Signal(str)
    remove_requested = Signal(str)

    def __init__(self, entry: Entry, callback, parent=None):
        super().__init__(parent)
        self.entry = entry
        self.setFixedHeight(76)
        self.setMinimumWidth(68)
        # Override the general dialog button padding/min-height: each icon tile
        # must retain its full painted icon + label area inside the grid.
        self.setStyleSheet("QPushButton { padding: 0; min-height: 76px; max-height: 76px; border: none; background: transparent; }")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(f"{entry.name} 열기")
        self.setToolTip(f"{entry.name}\n{entry.target}")
        self.clicked.connect(lambda: callback(entry))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.context_menu)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._hover = False
        favicon_store().changed.connect(self.icon_updated)

    def icon_updated(self, _origin):
        self.update()

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._hover or self.hasFocus() or self.isDown() or self.property("dialSelected"):
            painter.setBrush(QColor("#304d79") if not self.isDown() else QColor("#24416d"))
            painter.setPen(QPen(QColor("#6b9ef8"), 1))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1.5, 2, -1.5, -2), 10, 10)
        icon = shortcut_icon(self.entry)
        icon.paint(painter, (self.width() - 44) // 2, 7, 44, 44)
        painter.setPen(QColor("#f4f6fa"))
        painter.setFont(QFont("Malgun Gothic", 8))
        text = painter.fontMetrics().elidedText(self.entry.name, Qt.TextElideMode.ElideRight, self.width() - 8)
        if isinstance(self.parentWidget(), DialSurface):
            label_width = min(self.width() - 4, painter.fontMetrics().horizontalAdvance(text) + 8)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(30, 37, 48, 190))
            painter.drawRoundedRect(QRectF((self.width() - label_width) / 2, 54, label_width, 17), 4, 4)
            painter.setPen(QColor("#f4f6fa"))
        painter.drawText(QRectF(3, 53, self.width() - 6, 19), Qt.AlignmentFlag.AlignCenter, text)
        painter.end()

    def context_menu(self, pos):
        dock = self.window()
        dock.busy += 1
        try:
            menu = QMenu(self)
            menu.addAction("바로가기 수정", lambda: self.edit_requested.emit(self.entry.id))
            menu.addAction("바로가기 삭제", lambda: self.remove_requested.emit(self.entry.id))
            menu.exec(self.mapToGlobal(pos))
        finally:
            dock.busy -= 1

    def wheelEvent(self, event):
        parent = self.parentWidget()
        if isinstance(parent, DialSurface):
            parent.wheelEvent(event)
        else:
            super().wheelEvent(event)


class AppPickerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_entry = None
        self.setWindowTitle("Installed Apps — Edge Icon Controller")
        self.resize(640, 560)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 20)
        root.setSpacing(14)
        title = QLabel("설치된 앱")
        title.setStyleSheet("font-size: 23px; font-weight: 600;")
        root.addWidget(title)
        self.search = QLineEdit()
        self.search.setPlaceholderText("앱 이름 검색")
        self.search.setAccessibleName("설치된 앱 검색")
        self.search.textChanged.connect(self.filter_items)
        root.addWidget(self.search)
        self.status = muted("컴퓨터의 설치된 앱을 불러오는 중…")
        root.addWidget(self.status)
        self.apps_list = QListWidget()
        self.apps_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.apps_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.apps_list.setMovement(QListWidget.Movement.Static)
        self.apps_list.setIconSize(QSize(40, 40))
        self.apps_list.setGridSize(QSize(112, 104))
        self.apps_list.setWordWrap(True)
        self.apps_list.setSpacing(5)
        self.apps_list.setAccessibleName("설치된 앱 목록. 클릭하여 바로가기 추가")
        self.apps_list.itemClicked.connect(self.choose)
        self.apps_list.itemActivated.connect(self.choose)
        root.addWidget(self.apps_list, 1)
        footer = QHBoxLayout()
        self.reload_button = QPushButton("다시 불러오기")
        self.reload_button.setAutoDefault(False)
        self.reload_button.clicked.connect(self.reload)
        footer.addWidget(self.reload_button)
        footer.addStretch()
        close = QPushButton("취소")
        close.setAutoDefault(False)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        root.addLayout(footer)
        self.loader = InstalledAppsLoader(self)
        self.loader.loaded.connect(self.populate)
        self.loader.failed.connect(self.failed)
        self.reload()

    def reload(self):
        self.reload_button.setEnabled(False)
        self.status.setText("컴퓨터의 설치된 앱을 불러오는 중…")
        self.loader.start()

    def populate(self, entries):
        self.apps_list.clear()
        for entry in entries:
            item = QListWidgetItem(shortcut_icon(entry), entry.name)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            item.setToolTip(entry.name)
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.apps_list.addItem(item)
        self.reload_button.setEnabled(True)
        self.filter_items()

    def filter_items(self, *_):
        query = self.search.text().strip().casefold()
        visible = 0
        for index in range(self.apps_list.count()):
            item = self.apps_list.item(index)
            match = query in item.text().casefold()
            item.setHidden(not match)
            visible += match
        self.status.setText(f"{visible}개 앱 · 아이콘을 클릭하면 바로가기에 추가됩니다." if visible else
                            "검색 결과가 없습니다. 다른 앱 이름을 입력해 주세요." if query else "등록된 앱을 찾지 못했습니다. 다시 불러오기를 눌러 주세요.")

    def failed(self, message):
        self.reload_button.setEnabled(True)
        self.status.setText(message)

    def choose(self, item):
        self.selected_entry = copy.deepcopy(item.data(Qt.ItemDataRole.UserRole))
        self.accept()


class EntryDialog(QDialog):
    def __init__(self, parent=None, entry: Entry | None = None):
        super().__init__(parent)
        self.original = copy.deepcopy(entry)
        self.result_entry: Entry | None = None
        self.setWindowTitle(("Edit Shortcut" if entry else "Add Shortcut") + " — Edge Icon Controller")
        self.setMinimumWidth(470)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)
        title = QLabel("자주 여는 곳을 가까이에")
        title.setStyleSheet("font-size: 19px; font-weight: 600;")
        layout.addWidget(title)
        form = QFormLayout()
        form.setSpacing(12)
        self.name_edit = QLineEdit(entry.name if entry else "")
        self.name_edit.setMaxLength(80)
        self.name_edit.setPlaceholderText("예: 네이버, 작업 폴더")
        self.name_edit.setAccessibleName("바로가기 이름")
        self.kind_combo = QComboBox()
        for label, value in (("웹사이트", "website"), ("프로그램", "application"), ("폴더", "folder"), ("파일 / 문서", "file"), ("기본 앱 · 계산기", "builtin"), ("설치된 앱", "installed")):
            self.kind_combo.addItem(label, value)
        self.kind_combo.setAccessibleName("바로가기 종류")
        self.target_edit = QLineEdit(entry.target if entry else "")
        self.target_edit.setMaxLength(4096)
        self.target_edit.setAccessibleName("주소 또는 경로")
        target_row = QHBoxLayout()
        target_row.addWidget(self.target_edit, 1)
        self.browse = QPushButton("찾아보기")
        self.browse.clicked.connect(self.browse_target)
        target_row.addWidget(self.browse)
        self.icon_combo = QComboBox()
        for label, value in (("자동 · 사이트 아이콘", "auto"), ("이름의 첫 글자", "letter"), ("ChatGPT", "openai"), ("YouTube", "youtube"),
                             ("YT Music", "youtubemusic"), ("Gmail", "gmail"), ("계산기", "calculator"), ("폴더", "folder"), ("파일의 원래 아이콘", "native"), ("설치된 앱의 원래 아이콘", "installed")):
            self.icon_combo.addItem(label, value)
        self.color_combo = QComboBox()
        for label, value in (("블루", "#3b82f6"), ("그린", "#03c75a"), ("민트", "#10a78d"), ("레드", "#ff183d"),
                             ("퍼플", "#8760d5"), ("옐로", "#f5ba3d"), ("슬레이트", "#738da7"), ("화이트", "#ffffff")):
            self.color_combo.addItem(label, value)
        self.preview = QLabel()
        self.preview.setFixedSize(48, 48)
        appearance = QHBoxLayout()
        appearance.addWidget(self.preview)
        appearance.addWidget(self.icon_combo, 1)
        appearance.addWidget(self.color_combo, 1)
        form.addRow("이름", self.name_edit)
        form.addRow("종류", self.kind_combo)
        form.addRow("주소 / 경로", target_row)
        form.addRow("아이콘", appearance)
        layout.addLayout(form)
        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("color: #ffb2ae;")
        self.error_label.hide()
        layout.addWidget(self.error_label)
        self.hint_label = muted("웹사이트는 기본 브라우저에서 열립니다.")
        layout.addWidget(self.hint_label)
        buttons = QDialogButtonBox()
        buttons.addButton("취소", QDialogButtonBox.ButtonRole.RejectRole)
        save = buttons.addButton("저장", QDialogButtonBox.ButtonRole.AcceptRole)
        save.setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        footer = QHBoxLayout()
        self.apps_button = QToolButton()
        self.apps_button.setIcon(line_icon("apps"))
        self.apps_button.setIconSize(QSize(22, 22))
        self.apps_button.setText("설치된 앱")
        self.apps_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.apps_button.setToolTip("이 컴퓨터의 설치된 앱에서 추가")
        self.apps_button.setAccessibleName("설치된 앱 목록에서 추가")
        self.apps_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apps_button.setStyleSheet("QToolButton { color:#e5eaf2; border:1px solid #4a5565; border-radius:6px; padding:8px; background:#2b323e; } QToolButton:hover { background:#39465a; }")
        self.apps_button.clicked.connect(self.pick_installed_app)
        footer.addWidget(self.apps_button)
        footer.addStretch()
        footer.addWidget(buttons)
        layout.addLayout(footer)
        self.kind_combo.currentIndexChanged.connect(self.kind_changed)
        self.icon_combo.currentIndexChanged.connect(self.update_preview)
        self.color_combo.currentIndexChanged.connect(self.update_preview)
        self.name_edit.textChanged.connect(self.update_preview)
        self.target_edit.textChanged.connect(self.schedule_preview)
        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(500)
        self.preview_timer.timeout.connect(self.update_preview)
        favicon_store().changed.connect(self.update_preview)
        if entry:
            self.kind_combo.setCurrentIndex(self.kind_combo.findData(entry.kind))
            self.icon_combo.setCurrentIndex(max(0, self.icon_combo.findData("auto" if entry.kind == "website" and entry.icon == "link" else entry.icon)))
            self.color_combo.setCurrentIndex(max(0, self.color_combo.findData(entry.color)))
        self.kind_changed()
        self.update_preview()

    def update_preview(self, *_):
        target = self.target_edit.text()
        if self.kind_combo.currentData() == "website":
            try:
                target = normalize_website(target)
            except ValueError:
                pass
        entry = Entry(self.name_edit.text(), target, self.kind_combo.currentData(),
                      self.icon_combo.currentData(), self.color_combo.currentData())
        self.preview.setPixmap(shortcut_icon(entry).pixmap(40, 40))

    def schedule_preview(self, *_):
        if hasattr(self, "preview_timer"):
            self.preview_timer.start()

    def pick_installed_app(self):
        picker = AppPickerDialog(self)
        if picker.exec() == QDialog.DialogCode.Accepted and picker.selected_entry:
            self.result_entry = validate_entry(picker.selected_entry)
            if self.original:
                self.result_entry.id = self.original.id
            super().accept()

    def kind_changed(self, *_):
        kind = self.kind_combo.currentData()
        self.browse.setVisible(kind in {"application", "folder", "file"})
        self.target_edit.setEnabled(kind not in {"builtin", "installed"})
        self.target_edit.setPlaceholderText("https://example.com" if kind == "website" else "찾아보기에서 선택하세요")
        self.hint_label.setText({
            "website": "사이트 아이콘을 자동으로 불러옵니다. 없는 경우 선택한 색상의 첫 글자로 표시합니다.",
            "application": "설치된 프로그램(.exe) 또는 Windows 바로가기(.lnk)를 선택하세요.",
            "folder": "자주 사용하는 폴더를 선택하세요.",
            "file": "문서나 파일을 선택하면 기본 프로그램으로 엽니다.",
            "builtin": "Windows 계산기를 엽니다.",
            "installed": "왼쪽 아래 점 9개 버튼에서 설치된 앱을 선택하세요.",
        }[kind])
        if kind == "builtin":
            self.target_edit.setText("calculator")
        if not self.original:
            self.icon_combo.setCurrentIndex(self.icon_combo.findData({"website": "auto", "folder": "folder", "builtin": "calculator", "installed": "installed"}.get(kind, "native")))
            if kind == "folder":
                self.color_combo.setCurrentIndex(self.color_combo.findData("#f5ba3d"))

    def browse_target(self):
        if self.kind_combo.currentData() == "folder":
            path = QFileDialog.getExistingDirectory(self, "폴더 선택", str(Path.home()))
        elif self.kind_combo.currentData() == "application":
            path, _ = QFileDialog.getOpenFileName(self, "프로그램 선택", str(Path.home()), "프로그램 및 바로가기 (*.exe *.lnk)")
        else:
            path, _ = QFileDialog.getOpenFileName(self, "파일 선택", str(Path.home()), "모든 파일 (*)")
        if path:
            self.target_edit.setText(path)
            if not self.name_edit.text().strip():
                self.name_edit.setText(Path(path).stem)

    def accept(self):
        entry = Entry(self.name_edit.text(), self.target_edit.text(), self.kind_combo.currentData(),
                      self.icon_combo.currentData(), self.color_combo.currentData())
        if self.original:
            entry.id = self.original.id
        try:
            self.result_entry = validate_entry(entry)
        except ValueError as error:
            self.error_label.setText(str(error))
            self.error_label.show()
            return
        if self.result_entry.kind == "website" and self.result_entry.icon in {"auto", "link"}:
            favicon_store().icon_for(self.result_entry.target, retry=True)
        super().accept()


class EntryList(QListWidget):
    external_drop = Signal(object)

    def dragEnterEvent(self, event):
        if event.source() is self:
            super().dragEnterEvent(event)
        elif event.possibleActions() & Qt.DropAction.CopyAction and (event.mimeData().hasUrls() or event.mimeData().hasText()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.source() is self:
            super().dragMoveEvent(event)
        else:
            self.dragEnterEvent(event)

    def dropEvent(self, event):
        if event.source() is self:
            super().dropEvent(event)
        elif event.possibleActions() & Qt.DropAction.CopyAction:
            event.setDropAction(Qt.DropAction.CopyAction)
            if event.dropAction() == Qt.DropAction.CopyAction:
                event.accept()
                self.external_drop.emit(event.mimeData())
            else:
                event.ignore()
        else:
            event.ignore()


class SettingsDialog(QDialog):
    def __init__(self, dock: "DockWindow", *, shortcuts=True):
        super().__init__(dock)
        self.dock = dock
        self.config = copy.deepcopy(dock.config)
        self.setWindowTitle("Edge Icon Controller Settings")
        self.setAcceptDrops(True)
        self.setMinimumSize(640, 510)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 20)
        root.setSpacing(16)
        title = QLabel("Edge Icon Controller")
        title.setStyleSheet("font-size: 23px; font-weight: 600;")
        root.addWidget(title)
        self.screen_label = muted(f"현재 화면: {dock.selected_screen().name()}\n모든 설정은 공통입니다. 어느 화면에서 변경해도 전체 화면에 적용됩니다.")
        root.addWidget(self.screen_label)
        tabs = QTabWidget()
        self.tabs = tabs
        root.addWidget(tabs, 1)
        entries_page = QWidget()
        entries_layout = QHBoxLayout(entries_page)
        self.entries_list = EntryList()
        self.entries_list.external_drop.connect(self.import_mime)
        self.entries_list.setIconSize(QSize(32, 32))
        self.entries_list.setAccessibleName("바로가기 목록")
        self.entries_list.setToolTip("바탕화면 아이콘을 끌어 추가 · 목록 안에서 끌어 순서 변경")
        self.entries_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.entries_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.entries_list.itemDoubleClicked.connect(lambda _: self.edit_entry())
        entries_layout.addWidget(self.entries_list, 1)
        actions = QVBoxLayout()
        for label, function in (("설치된 앱", self.add_installed_app), ("추가", self.add_entry), ("수정", self.edit_entry), ("삭제", self.remove_entry),
                                ("위로", lambda: self.move_entry(-1)), ("아래로", lambda: self.move_entry(1))):
            button = QPushButton(label)
            if label == "설치된 앱":
                button.setIcon(line_icon("apps"))
                button.setToolTip("이 컴퓨터에 설치된 전체 앱 목록에서 추가")
            button.clicked.connect(function)
            actions.addWidget(button)
        actions.addStretch()
        entries_layout.addLayout(actions)
        tabs.addTab(entries_page, "바로가기")
        self.populate()
        behavior = QWidget()
        form = QFormLayout(behavior)
        form.setSpacing(14)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("바 모드 · 세로 아이콘", "bar")
        self.mode_combo.addItem("다이얼 모드 · 휠로 회전", "dial")
        self.mode_combo.setCurrentIndex(max(0, self.mode_combo.findData(self.config.mode)))
        form.addRow("표시 모드", self.mode_combo)
        self.side_combo = QComboBox()
        self.side_combo.addItem("오른쪽", "right")
        self.side_combo.addItem("왼쪽", "left")
        self.side_combo.setCurrentIndex(0 if self.config.side == "right" else 1)
        form.addRow("화면 가장자리", self.side_combo)
        self.open_mode_combo = QComboBox()
        self.open_mode_combo.addItem("손잡이를 클릭하면 열기", "click")
        self.open_mode_combo.addItem("마우스를 대면 자동으로 열기", "hover")
        self.open_mode_combo.setCurrentIndex(max(0, self.open_mode_combo.findData(self.config.open_mode)))
        form.addRow("열기 방식", self.open_mode_combo)
        self.monitor_mode_combo = QComboBox()
        self.monitor_mode_combo.addItem("주 모니터에만 표시", "primary")
        self.monitor_mode_combo.addItem("모든 모니터에 표시", "all")
        self.monitor_mode_combo.setCurrentIndex(max(0, self.monitor_mode_combo.findData(self.config.monitor_mode)))
        form.addRow("다중 모니터", self.monitor_mode_combo)
        count = len(QApplication.screens())
        form.addRow("", muted(f"연결된 모니터 {count}개 · 바로가기·열기 방식·모양·위치를 모두 공유합니다."))
        self.autohide_check = QCheckBox("마우스가 벗어나면 자동으로 숨기기")
        self.autohide_check.setChecked(self.config.auto_hide)
        form.addRow("", self.autohide_check)
        self.pinned_check = QCheckBox("사이드바를 펼친 상태로 고정")
        self.pinned_check.setChecked(self.config.pinned)
        form.addRow("", self.pinned_check)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(60, 100)
        self.opacity_slider.setValue(self.config.opacity)
        self.opacity_label = QLabel(f"{self.config.opacity}%")
        self.opacity_slider.valueChanged.connect(lambda value: self.opacity_label.setText(f"{value}%"))
        opacity_row = QHBoxLayout()
        opacity_row.addWidget(self.opacity_slider, 1)
        opacity_row.addWidget(self.opacity_label)
        form.addRow("불투명도", opacity_row)
        self.dial_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.dial_opacity_slider.setRange(10, 90)
        self.dial_opacity_slider.setValue(self.config.dial_opacity)
        self.dial_opacity_label = QLabel(f"{self.config.dial_opacity}%")
        self.dial_opacity_slider.valueChanged.connect(lambda value: self.dial_opacity_label.setText(f"{value}%"))
        dial_opacity_row = QHBoxLayout()
        dial_opacity_row.addWidget(self.dial_opacity_slider, 1)
        dial_opacity_row.addWidget(self.dial_opacity_label)
        form.addRow("다이얼 배경 불투명도", dial_opacity_row)
        self.startup_check = QCheckBox("Windows 로그인 시 Edge Icon Controller 실행")
        self.startup_check.setChecked(startup_enabled())
        self._startup_baseline = self.startup_check.isChecked()
        self.startup_check.setEnabled(sys.platform == "win32")
        form.addRow("", self.startup_check)
        form.addRow("", muted("열기 방식에서 손잡이 클릭 또는 가장자리 자동 열기를 선택하세요. Esc로 닫습니다.\n손잡이 또는 독의 빈 곳을 끌어 높이를 바꾸세요.\n바: 7개부터 두 열 · 다이얼: 휠로 모든 아이콘 순환"))
        behavior_scroll = QScrollArea()
        behavior_scroll.setFrameShape(QFrame.Shape.NoFrame)
        behavior_scroll.setWidgetResizable(True)
        behavior_scroll.setWidget(behavior)
        behavior_scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget { background:#191d24; border:none; }"
                                     "QScrollBar:vertical { width:8px; background:#222933; }"
                                     "QScrollBar::handle:vertical { background:#67768b; min-height:24px; }"
                                     "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }")
        tabs.addTab(behavior_scroll, "모양 및 동작")
        about = QWidget()
        info = QVBoxLayout(about)
        info.addWidget(QLabel(f"Edge Icon Controller {__version__}"))
        author = QLabel('Created by <a href="https://github.com/wclee-k" style="color:#87b5ff">wclee-k</a> · Independent Developer')
        author.setOpenExternalLinks(True)
        info.addWidget(author)
        info.addWidget(muted("핸드폰의 엣지 패널에서 영감을 받은 Windows 바로가기 도구입니다.\n\n"
                            "등록한 주소는 기본 브라우저에서 열고, 앱과 폴더는 Windows에서 실행합니다.\n"
                            "설정은 이 컴퓨터에만 저장합니다. 사이트 아이콘은 등록한 사이트에서 직접 불러와 보관합니다.\n\n"
                            "MIT License · Edge Icon Controller contributors\n브랜드 아이콘: Simple Icons (CC0). 각 상표는 해당 소유자의 자산입니다."))
        open_settings = QPushButton("설정 폴더 열기")
        open_settings.clicked.connect(self.open_config_folder)
        info.addWidget(open_settings)
        info.addStretch()
        tabs.addTab(about, "정보")
        self.set_shortcuts_visible(shortcuts)
        self.error_label = QLabel()
        self.error_label.setStyleSheet("color: #ffb2ae;")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        root.addWidget(self.error_label)
        buttons = QDialogButtonBox()
        buttons.addButton("취소", QDialogButtonBox.ButtonRole.RejectRole)
        buttons.addButton("저장", QDialogButtonBox.ButtonRole.AcceptRole).setDefault(True)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        footer = QHBoxLayout()
        credit = QLabel(f'<span style="color:#aab4c3">Created by</span> <a href="https://github.com/wclee-k" style="color:#87b5ff">wclee-k</a> <span style="color:#aab4c3">· v{__version__}</span>')
        credit.setOpenExternalLinks(True)
        credit.setAccessibleName(f"제작 wclee-k, Edge Icon Controller {__version__}")
        footer.addWidget(credit)
        footer.addStretch()
        footer.addWidget(buttons)
        root.addLayout(footer)
        favicon_store().changed.connect(self.refresh_icons)

    def set_shortcuts_visible(self, visible):
        self.tabs.setTabVisible(0, visible)
        self.tabs.setCurrentIndex(0 if visible else 1)

    def refresh_icons(self, _origin):
        for index in range(self.entries_list.count()):
            item = self.entries_list.item(index)
            item.setIcon(shortcut_icon(item.data(Qt.ItemDataRole.UserRole)))

    def open_config_folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.dock.store.path.parent)))

    def import_mime(self, mime):
        entries, errors = entries_from_mime(mime)
        added = self.include_entries(entries)
        if added:
            self.error_label.setStyleSheet("color: #b4d4ff;")
            self.error_label.setText(f"{added}개 추가했습니다. 저장을 누르면 모든 모니터에 적용됩니다.")
            self.error_label.show()
        elif errors:
            self.error_label.setStyleSheet("color: #ffb2ae;")
            self.error_label.setText(errors[0])
            self.error_label.show()

    def include_entries(self, entries):
        existing = {(entry.kind, entry.target.casefold() if entry.kind != "website" else entry.target) for entry in self.ordered_entries()}
        added = 0
        for entry in entries:
            key = (entry.kind, entry.target.casefold() if entry.kind != "website" else entry.target)
            if key not in existing and self.entries_list.count() < MAX_ENTRIES:
                self.append_item(entry)
                existing.add(key)
                added += 1
        return added

    def dragEnterEvent(self, event):
        self.entries_list.dragEnterEvent(event)

    def dragMoveEvent(self, event):
        self.entries_list.dragMoveEvent(event)

    def dropEvent(self, event):
        self.entries_list.dropEvent(event)

    def ordered_entries(self) -> list[Entry]:
        return [self.entries_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.entries_list.count())]

    def populate(self):
        self.entries_list.clear()
        for entry in self.config.entries:
            self.append_item(entry)
        if self.entries_list.count():
            self.entries_list.setCurrentRow(0)

    def append_item(self, entry):
        item = QListWidgetItem(shortcut_icon(entry), f"{entry.name}\n{entry.target}")
        item.setData(Qt.ItemDataRole.UserRole, entry)
        item.setToolTip(entry.target)
        self.entries_list.addItem(item)

    def sync_dock_entry(self, entry=None, *, removed_id=None):
        """Immediate dock changes remain saved even if this editor is cancelled.

        Merge by ID so unrelated unsaved edits, removals and ordering survive.
        """
        wanted_id = removed_id or entry.id
        for row in range(self.entries_list.count()):
            item = self.entries_list.item(row)
            if item.data(Qt.ItemDataRole.UserRole).id == wanted_id:
                if removed_id:
                    self.entries_list.takeItem(row)
                else:
                    item.setData(Qt.ItemDataRole.UserRole, copy.deepcopy(entry))
                    item.setText(f"{entry.name}\n{entry.target}")
                    item.setToolTip(entry.target)
                    item.setIcon(shortcut_icon(entry))
                return
        if entry:
            self.append_item(copy.deepcopy(entry))

    def merge_shared_entries(self, previous, entries):
        """Rebase a modeless draft on changes saved from a different monitor."""
        before = {entry.id: entry for entry in previous}
        after = {entry.id: entry for entry in entries}
        draft = self.ordered_entries()
        draft_ids = [entry.id for entry in draft if entry.id in before]
        reordered = (any(entry.id not in before for entry in draft) or
                     draft_ids != [entry.id for entry in previous if entry.id in draft_ids])
        for entry_id in before.keys() - after.keys():
            self.sync_dock_entry(removed_id=entry_id)
        for entry in entries:
            if entry.id not in before or entry != before[entry.id]:
                self.sync_dock_entry(entry)
        if not reordered:
            current = {entry.id: entry for entry in self.ordered_entries()}
            ordered = [current[entry.id] for entry in entries if entry.id in current]
            ordered += [entry for entry in self.ordered_entries() if entry.id not in after]
            self.entries_list.clear()
            for entry in ordered:
                self.append_item(entry)

    def merge_shared_settings(self, previous, config):
        if previous.entries != config.entries:
            self.merge_shared_entries(previous.entries, config.entries)
        for field, widget in (("side", self.side_combo), ("mode", self.mode_combo),
                              ("open_mode", self.open_mode_combo), ("monitor_mode", self.monitor_mode_combo)):
            if widget.currentData() == getattr(previous, field):
                widget.setCurrentIndex(widget.findData(getattr(config, field)))
        for field, widget in (("auto_hide", self.autohide_check), ("pinned", self.pinned_check)):
            if widget.isChecked() == getattr(previous, field):
                widget.setChecked(getattr(config, field))
        for field, widget in (("opacity", self.opacity_slider), ("dial_opacity", self.dial_opacity_slider)):
            if widget.value() == getattr(previous, field):
                widget.setValue(getattr(config, field))
        startup = startup_enabled()
        if self.startup_check.isChecked() == self._startup_baseline:
            self.startup_check.setChecked(startup)
        self._startup_baseline = startup
        self.config = copy.deepcopy(config)

    def add_entry(self):
        if self.entries_list.count() >= MAX_ENTRIES:
            QMessageBox.information(self, "바로가기 개수", "바로가기는 최대 100개까지 등록할 수 있습니다.")
            return
        dialog = EntryDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.append_item(dialog.result_entry)
            self.entries_list.setCurrentRow(self.entries_list.count() - 1)

    def add_installed_app(self):
        if self.entries_list.count() >= MAX_ENTRIES:
            QMessageBox.information(self, "바로가기 개수", "바로가기는 최대 100개까지 등록할 수 있습니다.")
            return
        picker = AppPickerDialog(self)
        if picker.exec() == QDialog.DialogCode.Accepted and picker.selected_entry:
            added = self.include_entries([validate_entry(picker.selected_entry)])
            if added:
                self.entries_list.setCurrentRow(self.entries_list.count() - 1)
            else:
                self.error_label.setText("이미 등록된 앱입니다.")
                self.error_label.show()

    def edit_entry(self):
        row = self.entries_list.currentRow()
        if row < 0:
            return
        dialog = EntryDialog(self, self.entries_list.item(row).data(Qt.ItemDataRole.UserRole))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            item = self.entries_list.item(row)
            entry = dialog.result_entry
            item.setData(Qt.ItemDataRole.UserRole, entry)
            item.setText(f"{entry.name}\n{entry.target}")
            item.setIcon(shortcut_icon(entry))

    def remove_entry(self):
        row = self.entries_list.currentRow()
        if row >= 0:
            self.entries_list.takeItem(row)

    def move_entry(self, delta: int):
        row = self.entries_list.currentRow()
        target = row + delta
        if row >= 0 and 0 <= target < self.entries_list.count():
            item = self.entries_list.takeItem(row)
            self.entries_list.insertItem(target, item)
            self.entries_list.setCurrentRow(target)

    def accept(self):
        self.config.entries = self.ordered_entries()
        self.config.side = self.side_combo.currentData()
        self.config.open_mode = self.open_mode_combo.currentData()
        self.config.mode = self.mode_combo.currentData()
        self.config.monitor_mode = self.monitor_mode_combo.currentData()
        self.config.monitor_key = ""
        self.config.auto_hide = self.autohide_check.isChecked()
        self.config.pinned = self.pinned_check.isChecked()
        self.config.opacity = self.opacity_slider.value()
        self.config.dial_opacity = self.dial_opacity_slider.value()
        self.config.y_ratio = self.dock.config.y_ratio
        was_startup = startup_enabled()
        desired = self.startup_check.isChecked()
        try:
            if was_startup != desired:
                set_startup(desired)
            self.dock.store.save(self.config)
        except (OSError, ValueError) as error:
            if was_startup != desired:
                try:
                    set_startup(was_startup)
                except OSError:
                    pass
            self.error_label.setText(f"저장하지 못했습니다: {error}")
            self.error_label.show()
            return
        self.dock.config = self.config
        self.dock.apply_config()
        super().accept()


class EdgeHandle(QWidget):
    def __init__(self, dock: "DockWindow"):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.dock = dock
        self.setWindowTitle("Edge Icon Controller Handle")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedSize(12, 62)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Show Edge Icon Controller. 드래그하여 높이 조절")
        self.setToolTip("Edge Icon Controller · 클릭하여 펼치기\n위아래로 끌어 높이 조절")
        self.drag_origin: QPoint | None = None
        self.dragged = False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#69a4ff" if self.underMouse() else "#477ed1"))
        painter.drawRoundedRect(QRectF(3, 7, 5, self.height() - 14), 2.5, 2.5)

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_origin = event.globalPosition().toPoint()
            self.dragged = False
            self.dock.busy += 1

    def mouseMoveEvent(self, event):
        if self.drag_origin is not None and event.buttons() & Qt.MouseButton.LeftButton:
            if abs(event.globalPosition().toPoint().y() - self.drag_origin.y()) > 4:
                self.dragged = True
                self.dock.move_center(event.globalPosition().toPoint().y())

    def mouseReleaseEvent(self, event):
        if self.drag_origin is not None:
            self.drag_origin = None
            self.dock.busy = max(0, self.dock.busy - 1)
            if self.dragged:
                self.dock.persist()
            else:
                self.dock.expand(activate=True)

    def contextMenuEvent(self, event):
        self.dock.open_menu(event.globalPos())

    def dragEnterEvent(self, event):
        self.dock.dragEnterEvent(event)

    def dragMoveEvent(self, event):
        self.dock.dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        self.dock.dragLeaveEvent(event)

    def dropEvent(self, event):
        self.dock.dropEvent(event)


class DockWindow(QWidget):
    configuration_changed = Signal(object)
    WIDTH = 88
    DOUBLE_WIDTH = 164

    def __init__(self, config: Config, store: ConfigStore, *, create_tray: bool = True, screen_name: str | None = None,
                 monitor_identity: str | None = None, start_hidden: bool = False):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.config, self.store = config, store
        self.screen_override = screen_name
        self.monitor_identity = monitor_identity
        self.on_quit = None
        self.dial_surface = None
        self.drag_origin = None
        self.dragged = False
        self.busy = 0
        self.expanded = False
        self.hiding = False
        self.drop_active = False
        self.hover_suppressed = False
        self._quitting = False
        self._settings: SettingsDialog | None = None
        self.setWindowTitle("Edge Icon Controller")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setWindowIcon(app_icon())
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFixedWidth(self.WIDTH)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.layout_root = QVBoxLayout(self)
        self.layout_root.setContentsMargins(7, 8, 7, 8)
        self.layout_root.setSpacing(0)
        header = QHBoxLayout()
        self.header_layout = header
        header.setContentsMargins(0, 0, 0, 3)
        header.addStretch()
        self.pin_button = tool("pin", "펼친 상태로 고정", self.toggle_pin)
        header.addWidget(self.pin_button)
        header.addStretch()
        self.layout_root.addLayout(header)
        self.top_separator = self.separator()
        self.layout_root.addWidget(self.top_separator)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.viewport().installEventFilter(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }"
                                 "QScrollBar:vertical { width: 4px; background: transparent; }"
                                 "QScrollBar::handle:vertical { background: #67768b; border-radius: 2px; min-height: 25px; }"
                                 "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }")
        self.layout_root.addWidget(self.scroll, 1)
        self.bottom_separator = self.separator()
        self.layout_root.addWidget(self.bottom_separator)
        bottom = QHBoxLayout()
        self.footer_layout = bottom
        bottom.setContentsMargins(0, 6, 0, 0)
        bottom.setSpacing(7)
        bottom.addStretch()
        self.settings_button = tool("settings", "Edge Icon Controller Settings", self.open_settings)
        bottom.addWidget(self.settings_button)
        bottom.addStretch()
        self.layout_root.addLayout(bottom)
        self.handle = EdgeHandle(self)
        # Keep the native window inside its own monitor. Sliding it past an
        # internal desktop edge visibly paints it on the adjacent monitor.
        self.animation = QPropertyAnimation(self, b"windowOpacity", self)
        self.animation.setDuration(170)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.finished.connect(self.animation_finished)
        self.leave_timer = QTimer(self)
        self.leave_timer.setSingleShot(True)
        self.leave_timer.setInterval(650)
        self.leave_timer.timeout.connect(self.collapse)
        self.hover_timer = QTimer(self)
        self.hover_timer.setSingleShot(True)
        self.hover_timer.setInterval(120)
        self.hover_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.hover_timer.timeout.connect(self.open_from_hover)
        self.poll = QTimer(self)
        self.poll.setInterval(60)
        self.poll.timeout.connect(self.check_pointer)
        self.poll.start()
        self.tray = QSystemTrayIcon(self.windowIcon(), self) if create_tray else None
        if self.tray:
            self.tray.setToolTip("Edge Icon Controller")
            menu = QMenu()
            menu.addAction("Show Edge Icon Controller", self.expand)
            menu.addAction("바로가기 추가", self.add_entry)
            menu.addAction("설정", self.open_settings)
            menu.addSeparator()
            menu.addAction("Quit Edge Icon Controller", self.quit)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(lambda reason: self.expand() if reason in
                                        (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick) else None)
            self.tray.show()
        for screen in QApplication.screens():
            screen.availableGeometryChanged.connect(self.reposition)
        QApplication.instance().screenAdded.connect(self.screens_changed)
        QApplication.instance().screenRemoved.connect(self.screens_changed)
        self.apply_config(reveal=not start_hidden)

    @staticmethod
    def separator():
        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background: #42474f;")
        return separator

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(32, 36, 43, round(255 * self.config.opacity / 100)))
        painter.setPen(QPen(QColor("#80b0ff" if self.drop_active else "#59606b"), 2 if self.drop_active else 1))
        if self.config.mode == "dial":
            radius = max(56.0, self.scroll.height() / 2 - 45)
            center_x, center_y = self.width() + 10, self.scroll.y() + self.scroll.height() / 2
            arc = QPainterPath()
            circle = QRectF(center_x - radius, center_y - radius, radius * 2, radius * 2)
            arc.arcMoveTo(circle, 90)
            arc.arcTo(circle, 90, 180)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            alpha = self.config.dial_opacity / 100

            def glass_color(rgb, strength=1.0):
                return QColor(*rgb, min(255, round(255 * alpha * strength)))

            # Shade across the band thickness: a transparent face between
            # reflected inner/outer rims, with the same hollow center and mask.
            outer = radius + 36
            glass = QRadialGradient(QPointF(center_x, center_y), outer)
            for distance, rgb, strength in (
                (radius - 36, (46, 63, 84), 1.5),
                (radius - 34.5, (242, 250, 255), 2.8),
                (radius - 29, (194, 211, 230), 1.5),
                (radius - 15, (146, 165, 185), .95),
                (radius + 2, (94, 111, 134), .8),
                (radius + 20, (171, 192, 214), 1.35),
                (radius + 31.5, (238, 246, 255), 2.4),
                (radius + 34.5, (112, 135, 163), 1.35),
                (outer, (44, 62, 83), 1.65),
            ):
                glass.setColorAt(max(0, distance / outer), glass_color(rgb, strength))
            painter.setPen(QPen(glass, 72,
                                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPath(arc)
            reflection = QLinearGradient(0, self.scroll.y(), self.width(), self.height())
            reflection.setColorAt(0, glass_color((250, 253, 255), 3.1))
            reflection.setColorAt(.48, glass_color((215, 233, 249), .8))
            reflection.setColorAt(1, glass_color((235, 247, 255), 1.8))
            for edge_radius in (radius - 35.2, radius + 34.8):
                edge = QPainterPath()
                edge_circle = QRectF(center_x-edge_radius, center_y-edge_radius,
                                     edge_radius*2, edge_radius*2)
                edge.arcMoveTo(edge_circle, 90)
                edge.arcTo(edge_circle, 90, 180)
                painter.setPen(QPen(reflection, 1.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                painter.drawPath(edge)
            painter.setBrush(QColor(40, 48, 60, 190))
            painter.setPen(QPen(QColor("#59606b"), 1))
            for button in (self.pin_button, self.settings_button):
                painter.drawRoundedRect(self.dial_control_rect(button), 12, 12)
        else:
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.7, 0.7, -0.7, -0.7), 19, 19)

    def selected_screen(self):
        screens = QApplication.screens()
        name = self.screen_override if self.screen_override is not None else self.config.screen_name
        return next((s for s in screens if s.name() == name), QApplication.primaryScreen())

    def screens_changed(self, *_):
        for screen in QApplication.screens():
            try:
                screen.availableGeometryChanged.disconnect(self.reposition)
            except RuntimeError:
                pass
            screen.availableGeometryChanged.connect(self.reposition)
        QTimer.singleShot(80, self.reposition)

    def apply_config(self, *, notify=True, reveal=True):
        if self.config.mode == "dial":
            self.setFixedWidth(260)
            available = self.selected_screen().availableGeometry()
            self.setFixedHeight(min(520, max(250, available.height() - 48)))
            content = DialSurface(self.config.entries, self, LaunchButton)
            content.installEventFilter(self)
            self.dial_surface = content
            self.launch_buttons = content.buttons
            self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.scroll.setWidget(content)
            self.header_layout.setStretch(0, 10)
            self.header_layout.setStretch(2, 0)
            self.footer_layout.setStretch(0, 10)
            self.footer_layout.setStretch(2, 0)
            self.clearMask()
        else:
            self.dial_surface = None
            self.apply_bar_content()
        # Preserve any in-flight visibility fade during shared settings updates.
        # Panel opacity is painted separately and does not dim icons or text.
        self.top_separator.setVisible(self.config.mode != "dial")
        self.bottom_separator.setVisible(self.config.mode != "dial")
        self.pin_button.setIcon(line_icon("pin", "#8bb6ff" if self.config.pinned else "#e4e8ef", 20))
        self.pin_button.setToolTip("고정 해제" if self.config.pinned else "펼친 상태로 고정")
        self.reposition()
        if reveal and (self.config.pinned or not self.config.auto_hide):
            self.expand()
        self.update()
        QTimer.singleShot(0, self.update_dial_mask)
        if notify:
            self.configuration_changed.emit(self)

    def apply_bar_content(self):
        content = QWidget()
        content.installEventFilter(self)
        content.setStyleSheet("background: transparent;")
        rows = QGridLayout(content)
        rows.setContentsMargins(0, 5, 0, 5)
        rows.setHorizontalSpacing(4)
        rows.setVerticalSpacing(0)
        columns = 2 if len(self.config.entries) > 6 else 1
        self.setFixedWidth(self.DOUBLE_WIDTH if columns == 2 else self.WIDTH)
        self.header_layout.setStretch(0, 1)
        self.header_layout.setStretch(2, 1)
        self.footer_layout.setStretch(0, 1)
        self.footer_layout.setStretch(2, 1)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.clearMask()
        self.launch_buttons = []
        for index, entry in enumerate(self.config.entries):
            button = LaunchButton(entry, self.launch, content)
            button.edit_requested.connect(self.edit_entry)
            button.remove_requested.connect(self.remove_entry)
            rows.addWidget(button, index // columns, index % columns)
            self.launch_buttons.append(button)
        if not self.config.entries:
            empty = muted("설정에서\n바로가기를\n추가하세요")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setStyleSheet("font-size: 11px; color: #bcc7d6; background: transparent;")
            rows.addWidget(empty, 0, 0)
        rows.setRowStretch(max(1, (len(self.config.entries) + columns - 1) // columns), 1)
        self.scroll.setWidget(content)
        desired = self.desired_height()
        available = self.selected_screen().availableGeometry()
        self.setFixedHeight(min(desired, max(160, available.height() - 48)))

    def opened_position(self):
        geometry = self.selected_screen().availableGeometry()
        low = geometry.top() + 18
        high = max(low, geometry.bottom() - self.height() - 18)
        y = low + round((high - low) * self.config.y_ratio)
        x = geometry.right() - self.width() - 17 if self.config.side == "right" else geometry.left() + 18
        return QPoint(x, y)

    def desired_height(self):
        if self.config.mode == "dial":
            return 520
        columns = 2 if len(self.config.entries) > 6 else 1
        return max(225, 93 + 76 * ((len(self.config.entries) + columns - 1) // columns))

    @staticmethod
    def dial_control_rect(button):
        return QRectF(button.geometry()).adjusted(-6, -5, 6, 5)

    def update_dial_mask(self):
        if self.config.mode != "dial":
            return
        from PySide6.QtCore import QRect
        radius = max(56, round(self.scroll.height() / 2 - 45))
        center_x, center_y = self.width() + 10, self.scroll.y() + self.scroll.height() // 2
        outer = radius + 37
        inner = max(1, radius - 37)
        region = QRegion(QRect(center_x - outer, center_y - outer, outer * 2, outer * 2), QRegion.RegionType.Ellipse)
        region -= QRegion(QRect(center_x - inner, center_y - inner, inner * 2, inner * 2), QRegion.RegionType.Ellipse)
        for button in (self.pin_button, self.settings_button):
            pill = QPainterPath()
            pill.addRoundedRect(self.dial_control_rect(button).adjusted(-1, -1, 1, 1), 12, 12)
            region |= QRegion(pill.toFillPolygon().toPolygon())
        # Keep icon/label hit targets intact without filling the hollow center.
        if self.dial_surface is not None:
            for button in self.dial_surface.buttons:
                if not button.isHidden():
                    origin = button.mapTo(self, QPoint(0, 0))
                    region |= QRegion(QRect(origin, button.size()))
        self.setMask(region.intersected(QRegion(self.rect())))

    def reposition(self, *_):
        self.animation.stop()
        self.hiding = False
        desired = self.desired_height()
        geometry = self.selected_screen().availableGeometry()
        self.setFixedHeight(min(desired, max(160, geometry.height() - 48)))
        opened = self.opened_position()
        self.move(opened)
        handle_x = geometry.right() - self.handle.width() + 1 if self.config.side == "right" else geometry.left()
        self.handle.move(handle_x, opened.y() + (self.height() - self.handle.height()) // 2)
        self.update_handle_visibility()

    def move_center(self, y: int):
        geometry = self.selected_screen().availableGeometry()
        low = geometry.top() + 18
        span = max(1, geometry.height() - self.height() - 37)
        self.config.y_ratio = max(0.0, min(1.0, (y - self.height() / 2 - low) / span))
        self.reposition()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self.mousePressEvent(event)
            return True
        if event.type() == QEvent.Type.MouseMove and self.drag_origin is not None:
            self.mouseMoveEvent(event)
            return True
        if event.type() == QEvent.Type.MouseButtonRelease and self.drag_origin is not None:
            self.mouseReleaseEvent(event)
            return True
        return super().eventFilter(watched, event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_origin = (event.globalPosition().toPoint(), self.geometry().center().y())
            self.dragged = False
            self.busy += 1
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_origin is not None and event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.globalPosition().toPoint().y() - self.drag_origin[0].y()
            if abs(delta) > 4:
                self.dragged = True
                self.move_center(self.drag_origin[1] + delta)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.drag_origin is not None:
            self.drag_origin = None
            self.busy = max(0, self.busy - 1)
            if self.dragged:
                self.persist()
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def expand(self, *, activate=False):
        self.hover_timer.stop()
        self.leave_timer.stop()
        if self.expanded and not self.hiding:
            self.show()
            if activate:
                self.activateWindow()
                self.setFocus()
            return
        self.animation.stop()
        self.hiding = False
        opened = self.opened_position()
        if not self.isVisible():
            self.move(opened)
            self.setWindowOpacity(0.0)
        self.expanded = True
        self.show()
        self.raise_()
        self.handle.show()
        if activate:
            self.activateWindow()
            self.setFocus()
        self.animation.setStartValue(self.windowOpacity())
        self.animation.setEndValue(1.0)
        self.animation.start()

    def collapse(self, *, force=False):
        if not self.expanded or (self.busy and not force):
            return
        if not force and (self.config.pinned or not self.config.auto_hide):
            return
        self.leave_timer.stop()
        self.hover_timer.stop()
        if force:
            self.hover_suppressed = True
        self.animation.stop()
        self.hiding = True
        self.animation.setStartValue(self.windowOpacity())
        self.animation.setEndValue(0.0)
        self.animation.start()

    def animation_finished(self):
        if self.hiding:
            self.hiding = False
            self.expanded = False
            self.hide()
            self.update_handle_visibility()

    def update_handle_visibility(self):
        area = self.selected_screen().availableGeometry()
        cursor = QCursor.pos()
        distance = area.right() - cursor.x() if self.config.side == "right" else cursor.x() - area.left()
        near_edge = area.top() <= cursor.y() <= area.bottom() and 0 <= distance <= 18
        self.handle.setVisible(self.expanded or near_edge or self.drop_active or self.handle.drag_origin is not None)

    def pointer_near_edge(self, tolerance=18):
        area = self.selected_screen().availableGeometry()
        pointer = QCursor.pos()
        distance = area.right() - pointer.x() if self.config.side == "right" else pointer.x() - area.left()
        return area.top() <= pointer.y() <= area.bottom() and 0 <= distance <= tolerance

    def open_from_hover(self):
        if self.config.open_mode == "hover" and not self.hover_suppressed and not self.expanded and not self.busy and self.pointer_near_edge():
            self.expand(activate=True)

    def check_pointer(self):
        self.update_handle_visibility()
        near_edge = self.pointer_near_edge()
        if not near_edge:
            self.hover_suppressed = False
        if self.config.open_mode == "hover" and near_edge and not self.expanded and not self.hover_suppressed and not self.busy:
            if not self.hover_timer.isActive():
                self.hover_timer.start()
        else:
            self.hover_timer.stop()
        if not self.expanded or self.config.pinned or not self.config.auto_hide or self.busy or self.drop_active:
            self.leave_timer.stop()
            return
        pointer = QCursor.pos()
        inside = (self.geometry().adjusted(-9, -9, 9, 9).contains(pointer) or
                  self.handle.geometry().contains(pointer) or
                  (self.config.open_mode == "hover" and near_edge))
        if inside or QApplication.activePopupWidget() is not None:
            self.leave_timer.stop()
        elif not self.leave_timer.isActive() and not self.hiding:
            self.leave_timer.start()

    def persist(self):
        try:
            self.store.save(self.config)
        except (OSError, ValueError) as error:
            self.show_error("설정을 저장하지 못했습니다", error)

    def toggle_pin(self):
        self.config.pinned = not self.config.pinned
        self.persist()
        if self._settings is not None:
            self._settings.pinned_check.setChecked(self.config.pinned)
        self.apply_config()
        self.expand()

    def launch(self, entry):
        def failed(error):
            if not self._quitting:
                self.show_error(f"{entry.name}을(를) 열지 못했습니다", error)
        try:
            launch_entry(entry, source_window=int(self.winId()), on_error=failed)
            if not self.config.pinned:
                self.collapse(force=True)
        except (OSError, ValueError) as error:
            self.show_error(f"{entry.name}을(를) 열지 못했습니다", error)

    def show_error(self, title, error):
        self.busy += 1
        try:
            QMessageBox.warning(self, title, str(error))
        finally:
            self.busy -= 1

    def add_entry(self):
        if len(self.config.entries) >= MAX_ENTRIES:
            self.show_error("바로가기 개수", "바로가기는 최대 100개까지 등록할 수 있습니다.")
            return
        self.busy += 1
        self.expand()
        try:
            dialog = EntryDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                updated = copy.deepcopy(self.config)
                updated.entries.append(dialog.result_entry)
                self.store.save(updated)
                self.config = updated
                if self._settings is not None:
                    self._settings.sync_dock_entry(dialog.result_entry)
                self.apply_config()
        except (OSError, ValueError) as error:
            self.show_error("바로가기를 저장하지 못했습니다", error)
        finally:
            self.busy -= 1

    def edit_entry(self, entry_id):
        entry = next((item for item in self.config.entries if item.id == entry_id), None)
        if not entry:
            return
        self.busy += 1
        try:
            dialog = EntryDialog(self, entry)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                updated = copy.deepcopy(self.config)
                updated.entries = [dialog.result_entry if item.id == entry_id else item for item in updated.entries]
                self.store.save(updated)
                self.config = updated
                if self._settings is not None:
                    self._settings.sync_dock_entry(dialog.result_entry)
                self.apply_config()
        except (OSError, ValueError) as error:
            self.show_error("수정 내용을 저장하지 못했습니다", error)
        finally:
            self.busy -= 1

    def remove_entry(self, entry_id):
        entry = next((item for item in self.config.entries if item.id == entry_id), None)
        if entry is None:
            return
        self.busy += 1
        try:
            if QMessageBox.question(self, "바로가기 삭제", f"‘{entry.name}’ 바로가기를 삭제할까요?\n원래 파일이나 프로그램은 삭제되지 않습니다.",
                                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                    QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
                updated = copy.deepcopy(self.config)
                updated.entries = [item for item in updated.entries if item.id != entry_id]
                self.store.save(updated)
                self.config = updated
                if self._settings is not None:
                    self._settings.sync_dock_entry(removed_id=entry_id)
                self.apply_config()
        except (OSError, ValueError) as error:
            self.show_error("삭제 내용을 저장하지 못했습니다", error)
        finally:
            self.busy -= 1

    def open_settings(self, *, shortcuts=True, screen=None):
        if self._settings is not None:
            self._settings.set_shortcuts_visible(shortcuts)
        else:
            self.busy += 1
            self._settings = SettingsDialog(self, shortcuts=shortcuts)
            dialog = self._settings

            def finished(_result):
                self._settings = None
                self.busy = max(0, self.busy - 1)
                dialog.deleteLater()

            dialog.finished.connect(finished)
            dialog.setModal(False)
        dialog = self._settings
        screen = screen or self.selected_screen()
        # Select the monitor and geometry before the first visible frame;
        # showing then moving can briefly paint on the default monitor.
        if dialog.isVisible() and dialog.screen() != screen:
            dialog.hide()
        dialog.setScreen(screen)
        dialog.screen_label.setText(f"현재 화면: {screen.name()}\n모든 설정은 공통입니다. 어느 화면에서 변경해도 전체 화면에 적용됩니다.")
        area = screen.availableGeometry()
        dialog.resize(min(700, area.width() - 48), min(775, area.height() - 64))
        dialog.move(area.x() + (area.width() - dialog.width()) // 2,
                    area.y() + max(20, (area.height() - dialog.height()) // 2))
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def open_menu(self, pos):
        self.busy += 1
        try:
            menu = QMenu(self)
            menu.addAction("Show Edge Icon Controller", self.expand)
            menu.addAction("고정 해제" if self.config.pinned else "펼친 상태로 고정", self.toggle_pin)
            menu.addAction("바로가기 추가", self.add_entry)
            menu.addAction("설정", self.open_settings)
            menu.addSeparator()
            menu.addAction("Quit Edge Icon Controller", self.quit)
            menu.exec(pos)
        finally:
            self.busy -= 1

    def contextMenuEvent(self, event):
        self.open_menu(event.globalPos())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.collapse(force=True)
            event.accept()
        else:
            super().keyPressEvent(event)

    def dragEnterEvent(self, event):
        if event.possibleActions() & Qt.DropAction.CopyAction and (event.mimeData().hasUrls() or event.mimeData().hasText()):
            self.drop_active = True
            self.expand()
            self.update()
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if not event.possibleActions() & Qt.DropAction.CopyAction:
            self.drop_active = False
            self.update()
            event.ignore()
            return
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

    def dragLeaveEvent(self, event):
        self.drop_active = False
        self.update()
        event.accept()

    def dropEvent(self, event):
        self.drop_active = False
        self.update()
        if not event.possibleActions() & Qt.DropAction.CopyAction:
            event.ignore()
            return
        event.setDropAction(Qt.DropAction.CopyAction)
        if event.dropAction() != Qt.DropAction.CopyAction:
            event.ignore()
            return
        event.accept()
        self.import_mime(event.mimeData())

    def import_mime(self, mime):
        entries, errors = entries_from_mime(mime)
        updated = copy.deepcopy(self.config)
        existing = {(entry.kind, entry.target.casefold() if entry.kind != "website" else entry.target) for entry in updated.entries}
        added = 0
        imported = []
        for entry in entries:
            key = (entry.kind, entry.target.casefold() if entry.kind != "website" else entry.target)
            if key not in existing and len(updated.entries) < MAX_ENTRIES:
                updated.entries.append(entry)
                imported.append(entry)
                existing.add(key)
                added += 1
        if added:
            try:
                self.store.save(updated)
            except (OSError, ValueError) as error:
                self.show_error("바로가기를 저장하지 못했습니다", error)
                return
            self.config = updated
            if self._settings is not None:
                self._settings.include_entries(imported)
            self.apply_config()
            self.expand()
            self.busy += 1
            QTimer.singleShot(2000, lambda: setattr(self, "busy", max(0, self.busy - 1)))
        elif errors:
            self.show_error("등록하지 못했습니다", errors[0])
        elif self.tray:
            self.tray.showMessage("Edge Icon Controller", "이미 등록된 항목이거나 바로가기 개수가 가득 찼습니다.", QSystemTrayIcon.MessageIcon.Information, 2500)

    def quit(self):
        if self.on_quit is not None:
            self.on_quit()
            return
        self.dispose()
        QApplication.instance().quit()

    def dispose(self):
        self._quitting = True
        self.poll.stop()
        self.leave_timer.stop()
        self.animation.stop()
        self.hover_timer.stop()
        self.handle.close()
        self.close()
        if self.tray:
            self.tray.hide()
        self.deleteLater()

    def closeEvent(self, event):
        if self._quitting:
            event.accept()
        else:
            event.ignore()
            self.collapse()
