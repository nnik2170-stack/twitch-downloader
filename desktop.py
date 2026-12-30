import os
import re
import sys
import time
import json
import shutil
import threading
import uuid
import workfiles
import subprocess
from pathlib import Path
from datetime import datetime
from functools import partial

os.environ.setdefault(
    "QT_FFMPEG_PROTOCOL_WHITELIST", "https,http,httpproxy,tls,tcp,crypto"
)
from PySide6.QtCore import Qt, QTimer, QUrl, Signal, QObject, QRectF, QPointF, QSize
from PySide6.QtGui import QIcon, QPixmap, QColor, QPainter, QPen, QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QCheckBox,
    QFrame,
    QTabWidget,
    QStackedWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QProgressBar,
    QSpinBox,
    QDoubleSpinBox,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QFileDialog,
    QSystemTrayIcon,
    QMenu,
    QMessageBox,
    QSizePolicy,
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
from PySide6.QtMultimediaWidgets import QVideoWidget
import languages as lang
from languages import tr
import features as ft
import media, source, updater

HOME = lang.FILE.parent
ICON = Path(__file__).with_name("app.ico")
FORMATS = ["MP4", "MP3", "WAV", "M4A", "JSON", "MOV"]
MODES = ["Всё видео", "Выбор фрагментов", "Live сейчас", "Live с начала"]
STATUS = ["Ожидание", "Скачивание…", "Готово", "Ошибка скачивания", "Остановлено"]


def clock(sec):
    ms = round(sec * 1000)
    return ft.stamp(ms // 1000) + f".{ms % 1000:03d}"


def parse(value):
    m = re.fullmatch(
        r"(?:(\d{1,5}):)?(\d{1,5}):(\d\d)(?:[.,](\d{1,3}))?", value.strip()
    )
    if not m or int(m[3]) >= 60 or (m[1] and (len(m[2]) != 2 or int(m[2]) >= 60)):
        raise ValueError(tr("Введите время в формате ЧЧ:ММ:СС или ММ:СС."))
    return (
        int(m[1] or 0) * 3600
        + int(m[2]) * 60
        + int(m[3])
        + int((m[4] or "").ljust(3, "0")) / 1000
    )


def read():
    try:
        return json.loads((HOME / "studio.json").read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}


def size(n):
    if not n:
        return "—"
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{n / 1e6:.1f} MB"


def box(*widgets, vertical=False):
    w = QWidget()
    layout = (QVBoxLayout if vertical else QHBoxLayout)(w)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(8)
    for child in widgets:
        if child is None:
            layout.addStretch()
        elif isinstance(child, tuple):
            layout.addWidget(*child)
        else:
            layout.addWidget(child)
    return w


def panel():
    w = QFrame()
    w.setObjectName("card")
    layout = QVBoxLayout(w)
    layout.setContentsMargins(15, 14, 15, 14)
    layout.setSpacing(10)
    return w, layout


def table(widths):
    t = QTableWidget(0, len(widths))
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(38)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setShowGrid(False)
    t.setAlternatingRowColors(True)
    for i, width in enumerate(widths):
        if width:
            t.setColumnWidth(i, width)
        else:
            t.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
    return t


def fill(t, rows):
    n = t.currentRow()
    t.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            t.setItem(r, c, item)
    if 0 <= n < len(rows):
        t.selectRow(n)


class PreviewVideo(QVideoWidget):
    """Keep the decoder's native frame size out of layout calculations on restyle."""

    def sizeHint(self):
        return QSize(320, 180)

    def minimumSizeHint(self):
        return QSize(0, 0)


class Timeline(QWidget):
    seek = Signal(float)
    pick = Signal(float, float)

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(72)
        self.setCursor(Qt.PointingHandCursor)
        self.pos = self.duration = 0
        self.anchor = None
        self.active = None
        self.ranges = []
        self.chapters = []

    def seconds(self, e):
        return (
            min(1, max(0, (e.position().x() - 8) / max(1, self.width() - 16)))
            * self.duration
        )

    def mousePressEvent(self, e):
        if self.duration:
            self.anchor = self.seconds(e)
            self.pos = self.anchor
            self.update()

    def mouseMoveEvent(self, e):
        if self.anchor is not None:
            self.pos = self.seconds(e)
            self.active = sorted((self.anchor, self.pos))
            self.update()

    def mouseReleaseEvent(self, e):
        if self.anchor is None:
            return
        a, b = sorted((self.anchor, self.seconds(e)))
        self.anchor = None
        if b - a > self.duration * 3 / self.width():
            self.active = [a, b]
            self.pick.emit(a, b)
        else:
            self.seek.emit(b)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width() - 16

        def x(t):
            return 8 + min(w, max(0, w * t / (self.duration or 1)))

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#393751"))
        p.drawRoundedRect(QRectF(8, 27, w, 20), 5, 5)
        for a, b in self.ranges:
            p.setBrush(QColor("#9362ee"))
            p.drawRoundedRect(QRectF(x(a), 27, max(2, x(b) - x(a)), 20), 3, 3)
        if self.active:
            a, b = self.active
            p.setBrush(QColor("#42cfb9"))
            p.drawRoundedRect(QRectF(x(a), 27, max(2, x(b) - x(a)), 20), 3, 3)
        p.setPen(QPen(QColor("#b69aff"), 2))
        for c in self.chapters:
            p.drawLine(int(x(c[0])), 20, int(x(c[0])), 26)
        p.setPen(self.palette().windowText().color())
        for i in range(5):
            p.drawText(
                QRectF(w * i / 4 + 8 - (i * 80 / 4), 49, 80, 22),
                [
                    Qt.AlignLeft,
                    Qt.AlignCenter,
                    Qt.AlignCenter,
                    Qt.AlignCenter,
                    Qt.AlignRight,
                ][i],
                ft.stamp(self.duration * i / 4),
            )
        p.setPen(QPen(QColor("#ff856e"), 3))
        p.drawLine(QPointF(x(self.pos), 14), QPointF(x(self.pos), 50))
        p.end()


class Bridge(QObject):
    done = Signal(object, object)
    progress = Signal(float, str)


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Twitch Downloader " + ft.VERSION)
        self.setWindowIcon(QIcon(str(ICON)))
        self.resize(1190, 850)
        self.setMinimumSize(820, 590)
        self.state = read()
        self.conf = self.state.setdefault("preferences", {})
        self.jobs = self.state.setdefault("queue", [])
        self.history = self.state.setdefault("history", [])
        self.favorites = self.state.setdefault("favorites", {})
        self.ranges = []
        self.info = {}
        self.serial = 0
        self.active = None
        self.recorders = {}
        self.updating = False
        self.checking = False
        self.pending = None
        self.exiting = False
        self.scanning = False
        self.stop = threading.Event()
        self.texts = []
        self.clip = ""
        self.bus = Bridge(self)
        self.bus.done.connect(self.deliver)
        self.bus.progress.connect(self.progress)
        self.jobs_failed = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.load)
        self.watch = QTimer(self)
        self.watch.timeout.connect(self.monitor)
        self.countdown = QTimer(self)
        self.countdown.timeout.connect(self.shutdown_tick)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.audio.setVolume(0.45)
        self.player.setAudioOutput(self.audio)
        self.frame_serial = 0
        self.frame_timer = QTimer(self)
        self.frame_timer.setSingleShot(True)
        self.frame_timer.timeout.connect(self.decode_frame)
        self.pending_seek = None
        self.player.mediaStatusChanged.connect(self.media_ready)
        self.player.positionChanged.connect(self.position)
        self.player.errorOccurred.connect(self.player_error)
        self.player.playbackStateChanged.connect(self.player_state)
        window = QWidget()
        self.setCentralWidget(window)
        layout = QVBoxLayout(window)
        layout.setContentsMargins(20, 14, 20, 10)
        logo = QLabel()
        logo.setPixmap(self.windowIcon().pixmap(38, 38))
        title = QLabel("Twitch Downloader")
        title.setObjectName("title")
        self.languages = QComboBox()
        self.languages.addItems(lang.NAMES)
        self.languages.setCurrentIndex(lang.language)
        self.dark = self.conf.get(
            "dark",
            not (HOME / "theme.txt").exists()
            or (HOME / "theme.txt").read_text(errors="ignore") != "light",
        )
        self.theme_btn = self.button("", self.theme)
        layout.addWidget(
            box(
                logo,
                title,
                QLabel("  v" + ft.VERSION),
                None,
                self.theme_btn,
                self.languages,
            )
        )
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.pages = []
        for i in range(5):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            inner = QWidget()
            scroll.setWidget(inner)
            self.tabs.addTab(scroll, "")
            page = QVBoxLayout(inner)
            page.setContentsMargins(8, 12, 8, 8)
            page.setSpacing(10)
            self.pages.append(page)
        self.settings_page()
        self.tabs.currentChanged.connect(
            lambda i: self.refresh_temp() if i == 4 else None
        )
        self.download_page()
        self.list_pages()
        self.favorites_page()
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(7)
        layout.addWidget(self.bar)
        self.activity = QLabel()
        self.activity.setTextFormat(Qt.PlainText)
        self.activity.setObjectName("soft")
        self.activity.setMinimumWidth(1)
        self.activity.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.stop_btn = self.button("Остановить", self.cancel)
        self.stop_btn.hide()
        credit = QLabel("by BuBLiK")
        credit.setStyleSheet("font-size:11px")
        layout.addWidget(box((self.activity, 1), self.stop_btn, credit))
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip("Twitch Downloader")
        self.menu = QMenu(self)
        self.show_action = self.menu.addAction("", self.restore)
        self.quit_action = self.menu.addAction("", self.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(
            lambda reason: (
                self.restore()
                if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick)
                else None
            )
        )
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.languages.currentIndexChanged.connect(self.translate)
        self.translate(lang.language)
        self.activity.setText(tr("Готов к работе"))
        self.player.setVideoOutput(self.video)
        self.clipboard_slot = self.clipboard
        QApplication.clipboard().dataChanged.connect(self.clipboard_slot)
        self.watch.start(120000)
        QTimer.singleShot(1300, self.monitor)
        QTimer.singleShot(1700, lambda: self.check(False))
        QTimer.singleShot(6000, updater.cleanup)
        QTimer.singleShot(500, self.pump)

    def label(self, key):
        w = QLabel(tr(key))
        w.setObjectName("soft")
        self.texts.append((w, key))
        return w

    def button(self, key, fn, primary=False):
        w = QPushButton(tr(key) if key else "")
        if key:
            self.texts.append((w, key))
        if primary:
            w.setObjectName("primary")
        w.clicked.connect(lambda checked=False: fn())
        w.setCursor(Qt.PointingHandCursor)
        return w

    def toggle(self, key, default=False, persist=True):
        w = QCheckBox(tr(key))
        self.texts.append((w, key))
        if persist:
            w.setChecked(self.conf.get(key, default))
            w.toggled.connect(lambda b: self.preference(key, b))
        return w

    def preference(self, key, value):
        self.conf[key] = value
        self.save()

    def save(self):
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            tmp = HOME / "studio.tmp"
            tmp.write_text(json.dumps(self.state, ensure_ascii=False), encoding="utf8")
            tmp.replace(HOME / "studio.json")
        except OSError:
            self.statusBar().showMessage(tr("Не удалось сохранить настройки."))

    def async_call(self, fn, ok, err=None):
        def task():
            try:
                value = fn()
            except Exception as exc:
                callback, result = err or self.error, exc
            else:
                callback, result = ok, value
            try:
                self.bus.done.emit(callback, result)
            except RuntimeError:
                pass

        threading.Thread(target=task, daemon=True).start()

    def deliver(self, callback, result):
        try:
            callback(result)
        except Exception as exc:
            self.error(exc)

    def error(self, exc):
        self.activity.setText(str(exc))
        self.activity.setToolTip(str(exc))

    def warn(self, text):
        QMessageBox.warning(self, "Twitch Downloader", str(text))

    def settings_page(self):
        page = self.pages[4]
        card, layout = panel()
        page.addWidget(card)
        form = QFormLayout()
        form.setSpacing(14)
        layout.addLayout(form)
        self.folder = QLineEdit(self.conf.get("folder", str(Path.home() / "Downloads")))
        self.folder.editingFinished.connect(self.folder_saved)
        form.addRow(
            self.label("Папка сохранения"),
            box(
                (self.folder, 1),
                self.button("Выбрать…", self.browse),
                self.button("Открыть папку", self.open_folder),
            ),
        )
        self.rate = QDoubleSpinBox()
        self.rate.setRange(0, 10000)
        self.rate.setValue(self.conf.get("rate", 0))
        self.rate.setSingleStep(0.5)
        self.rate.valueChanged.connect(self.speed)
        media.limit.rate = self.rate.value() * 1e6
        form.addRow(self.label("Лимит · МБ/с (0 = без ограничений)"), self.rate)
        self.parallel = QSpinBox()
        self.parallel.setRange(1, 4)
        self.parallel.setValue(self.conf.get("parallel", 2))
        self.parallel.valueChanged.connect(lambda n: self.preference("parallel", n))
        form.addRow(self.label("Параллельные фрагменты"), self.parallel)
        self.detect = self.toggle("Предлагать ссылки Twitch из буфера обмена")
        self.detect.toggled.connect(lambda _: self.clip_btn.hide())
        self.notifications = self.toggle("Уведомления Windows", True)
        self.hide_on_close = self.toggle("Сворачивать в трей при закрытии")
        for widget in [self.detect, self.notifications, self.hide_on_close]:
            layout.addWidget(widget)
        self.temp_size = QLabel("…")
        self.temp_clear = self.button("Очистить временные файлы", self.clear_temp)
        self.temp_clear.setEnabled(False)
        self.temp_check = self.button("Обновить размер", self.refresh_temp)
        self.temp_running = False
        layout.addWidget(
            box(
                self.label("Временные файлы"),
                self.temp_size,
                None,
                self.temp_check,
                self.temp_clear,
            )
        )
        self.update_btn = self.button("Проверить обновления", self.check, True)
        layout.addWidget(box(self.update_btn, None))
        page.addStretch()

    def refresh_temp(self, remove=False):
        if self.temp_running:
            return
        self.temp_running = True
        self.temp_clear.setEnabled(False)
        self.temp_check.setEnabled(False)
        self.temp_size.setText("…")

        def result(data):
            self.temp_running = False
            self.temp_check.setEnabled(True)
            if isinstance(data, Exception):
                self.temp_size.setText("—")
                self.error(data)
                return
            amount, count, skipped = data
            value = f"{amount:,} B" if amount < 100000 else size(amount)
            note = f"   {tr('Пропущено')}: {skipped}" if skipped else ""
            if remove:
                self.activity.setText(tr("Освобождено") + "  " + value + note)
                self.refresh_temp()
            else:
                self.temp_size.setText(value + note)
                self.temp_clear.setEnabled(count > 0)

        self.async_call(lambda: workfiles.scan(remove), result, result)

    def clear_temp(self):
        question = tr(
            "Удалить неиспользуемые временные файлы? Активные загрузки и сохранённые видео останутся."
        )
        if (
            QMessageBox.question(
                self,
                tr("Временные файлы"),
                question,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        ):
            self.refresh_temp(True)

    def speed(self, value):
        media.limit.rate = value * 1e6
        media.limit.next = 0
        self.preference("rate", value)

    def folder_saved(self):
        self.preference("folder", self.folder.text().strip())
        self.estimate()

    def browse(self):
        path = QFileDialog.getExistingDirectory(
            self, tr("Папка сохранения"), self.folder.text()
        )
        if path:
            self.folder.setText(path)
            self.folder_saved()

    def open_folder(self):
        try:
            if not self.folder.text().strip():
                raise ValueError(tr("Выберите папку сохранения."))
            d = Path(self.folder.text()).expanduser().resolve()
            d.mkdir(exist_ok=True, parents=True)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(d)))
        except Exception as e:
            self.warn(e)

    def download_page(self):
        page = self.pages[0]
        self.link = QLineEdit()
        self.link.setClearButtonEnabled(True)
        self.link.textChanged.connect(self.changed)
        self.link.returnPressed.connect(self.load)
        self.clip_btn = self.button(
            "Вставить ссылку из буфера", lambda: self.link.setText(self.clip)
        )
        self.clip_btn.hide()
        page.addWidget(
            box(
                (self.link, 1),
                self.clip_btn,
                self.button(
                    "Вставить",
                    lambda: self.link.setText(QApplication.clipboard().text()),
                ),
                self.button("Загрузить данные", self.load, True),
            )
        )
        left, l = panel()
        right, r = panel()
        page.addWidget(box((left, 6), (right, 5)), 1)
        self.avatar = QLabel("◉")
        self.avatar.setFixedSize(40, 40)
        self.title = QLabel()
        self.title.setObjectName("headline")
        self.title.setWordWrap(True)
        self.title.setMaximumHeight(55)
        self.title.setTextFormat(Qt.PlainText)
        self.title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.author = QLabel()
        self.author.setObjectName("soft")
        self.author.setTextFormat(Qt.PlainText)
        l.addWidget(box(self.avatar, (box(self.title, self.author, vertical=True), 1)))
        self.stack = QStackedWidget()
        self.cover = QLabel()
        self.cover.setAlignment(Qt.AlignCenter)
        self.cover.setStyleSheet("background:#100f1a;color:#c2b9de;border-radius:10px")
        self.cover.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.stack.addWidget(self.cover)
        self.video = PreviewVideo()
        self.video.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.video.setAspectRatioMode(Qt.KeepAspectRatio)
        self.stack.addWidget(self.video)
        self.still = QLabel()
        self.still.setAlignment(Qt.AlignCenter)
        self.still.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.stack.addWidget(self.still)
        self.stack.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.stack.setMinimumSize(310, 180)
        l.addWidget(self.stack, 1)
        self.play = self.button("", self.play_pause, True)
        self.position_label = QLabel("00:00:00.000")
        self.position_label.setObjectName("code")
        self.fps = QLabel()
        back = self.button("", lambda: self.step(-1))
        nxt = self.button("", lambda: self.step(1))
        back.setText("−1f")
        nxt.setText("+1f")
        l.addWidget(box(self.play, back, nxt, None, self.position_label, self.fps))
        self.line = Timeline()
        self.line.seek.connect(self.seek)
        self.line.pick.connect(self.mark)
        l.addWidget(self.line)
        l.addWidget(self.label("Потяните мышью для выделения. Клик для перемотки."))
        self.mode = QComboBox()
        self.form = QComboBox()
        self.quality = QComboBox()
        self.category = QComboBox()
        self.mode.currentIndexChanged.connect(self.mode_changed)
        self.form.currentIndexChanged.connect(self.format_changed)
        self.quality.currentIndexChanged.connect(self.quality_changed)
        self.category.activated.connect(self.choose_chapter)
        r.addWidget(self.mode)
        r.addWidget(box((self.label("Качество"), 1), (self.label("Формат"), 1)))
        r.addWidget(box((self.quality, 1), (self.form, 1)))
        r.addWidget(box(self.label("Категория"), (self.category, 1)))
        self.a = QLineEdit("00:00:00.000")
        self.b = QLineEdit("00:01:00.000")
        self.a.textEdited.connect(self.edited)
        self.b.textEdited.connect(self.edited)
        self.set_a = self.button("От", lambda: self.boundary(self.a))
        self.set_b = self.button("До", lambda: self.boundary(self.b))
        r.addWidget(box(self.set_a, (self.a, 1), self.set_b, (self.b, 1)))
        self.cliptable = table([0, 0, 110])
        self.cliptable.setMinimumHeight(96)
        # Let the table take spare height instead of spreading controls apart.
        self.cliptable.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.cliptable.cellDoubleClicked.connect(self.review)
        r.addWidget(
            box(
                self.button("Добавить интервал", self.add_range),
                self.button("Убрать", self.remove_range),
                self.button("Очистить", self.clear_ranges),
            )
        )
        r.addWidget(self.cliptable, 1)
        self.merge = self.toggle("Склеить в один MP4")
        r.addWidget(self.merge)
        self.only_merged = self.toggle("Сохранить только склеенное видео")
        self.only_merged.toggled.connect(self.choose_only_merged)
        self.merge.toggled.connect(self.choose_merge)
        r.addWidget(self.only_merged)
        self.summary = QLabel()
        self.summary.setObjectName("soft")
        self.summary.setWordWrap(True)
        r.addWidget(self.summary)
        self.enqueue_btn = self.button("В очередь", self.enqueue, True)
        r.addWidget(self.enqueue_btn)
        self.path_label = QLabel()
        self.path_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        page.addWidget(
            box(
                self.label("Папка сохранения"),
                (self.path_label, 1),
                self.button("Выбрать…", self.browse),
                self.button("Открыть папку", self.open_folder),
            )
        )

    def clipboard(self):
        if not self.detect.isChecked():
            return
        value = QApplication.clipboard().text()
        if "twitch.tv/" not in value.lower() or len(value) > 1500:
            return
        try:
            self.clip = source.canonical(value)
        except ValueError:
            return
        if self.clip != self.link.text():
            self.clip_btn.show()

    def changed(self):
        self.timer.stop()
        self.serial += 1
        self.reset_frame()
        self.player.stop()
        self.player.setSource(QUrl())
        self.stack.setCurrentIndex(0)
        self.info = {}
        self.line.duration = 0
        self.line.chapters = []
        self.clear_ranges()
        self.position(0)
        self.author.clear()
        self.title.setText(tr("Вставьте ссылку Twitch для начала"))
        self.avatar.setText("◉")
        self.cover.setText("▶")
        self.clip_btn.hide()
        self.populate()
        try:
            source.canonical(self.link.text())
        except ValueError:
            return
        self.timer.start(680)

    def load(self):
        self.timer.stop()
        try:
            url = source.canonical(self.link.text())
        except ValueError as exc:
            return self.warn(exc)
        self.serial += 1
        serial = self.serial
        self.title.setText(tr("Проверка…"))

        def received(info):
            if serial != self.serial:
                return
            self.info = info
            self.title.setText(info.get("title", "Twitch"))
            self.title.setToolTip(self.title.text())
            d = info.get("duration") or 0
            self.line.duration = d
            user = info.get("uploader_id") or ""
            date = info.get("upload_date") or ""
            if len(date) == 8:
                date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
            self.author.setText(
                "   •   ".join(
                    x
                    for x in [
                        info.get("uploader") or user,
                        date,
                        ft.stamp(d) if d else "LIVE",
                    ]
                    if x
                )
            )
            self.line.chapters = [
                (
                    max(0, c.get("start_time") or 0),
                    min(d, c.get("end_time") or d),
                    c.get("title") or "…",
                )
                for c in info.get("chapters") or []
            ]
            self.populate()
            if info.get("is_live") and not source.vod(url):
                self.mode.setCurrentIndex(self.conf.get("live_mode", 2))
            else:
                self.mode.setCurrentIndex(0)
            self.b.setText(clock(min(60, d)))
            self.estimate()

            def image(widget, data):
                if serial != self.serial or not data:
                    return
                pix = QPixmap()
                if pix.loadFromData(data):
                    widget.setPixmap(
                        pix.scaled(
                            widget.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )
                    )

            self.async_call(
                lambda: source.picture(info.get("thumbnail")),
                partial(image, self.cover),
                lambda e: None,
            )
            if user:
                self.async_call(
                    lambda: source.picture(source.channel(user)[0]),
                    partial(image, self.avatar),
                    lambda e: None,
                )

        def failure(e):
            if serial == self.serial:
                self.title.setText(tr("Видео недоступно"))
                self.error(e)

        self.async_call(
            lambda: source.metadata(
                url,
                lambda msg: self.bus.progress.emit(-1, msg),
                lambda: serial != self.serial,
            ),
            received,
            failure,
        )

    def populate(self):
        self.quality.blockSignals(True)
        self.quality.clear()
        self.quality.addItem(tr("Лучшее"), "")
        for k, f in self.info.get("choices", {}).items():
            self.quality.addItem(k, k)
        self.quality.setCurrentIndex(
            max(0, self.quality.findData(self.conf.get("quality", "")))
        )
        self.quality.blockSignals(False)
        self.category.clear()
        self.category.addItem(tr("Все главы"))
        self.category.addItems(list(dict.fromkeys(c[2] for c in self.line.chapters)))
        self.category.setEnabled(bool(self.line.chapters))
        self.line.update()
        self.estimate()

    def selected(self):
        return source.select(self.info, self.quality.currentData()) if self.info else {}

    def quality_changed(self):
        self.reset_frame()
        self.preference("quality", self.quality.currentData() or "")
        self.player.stop()
        self.player.setSource(QUrl())
        self.stack.setCurrentIndex(0)
        self.estimate()

    def choose_only_merged(self, checked):
        if checked:
            self.merge.setChecked(True)

    def choose_merge(self, checked):
        if not checked:
            self.only_merged.setChecked(False)

    def merge_options(self):
        allowed = (
            self.form.currentIndex() == 0
            and self.mode.currentIndex() == 1
            and len(self.ranges) >= 2
        )
        self.merge.setEnabled(allowed)
        self.only_merged.setEnabled(allowed)

    def mode_changed(self, index):
        self.merge_options()
        if index in (2, 3):
            self.preference("live_mode", index)
        if index != 1:
            self.line.active = None
        self.line.update()
        self.estimate()

    def format_changed(self, index):
        self.merge_options()
        self.preference("format", index)
        self.estimate()

    def player_state(self, *_):
        self.play.setText(tr("Пауза" if self.player.isPlaying() else "Смотреть"))

    def player_error(self, *_):
        self.stack.setCurrentIndex(0)
        self.error(tr("Предпросмотр недоступен для этого качества."))

    def play_pause(self):
        if not self.info:
            return self.load()
        if self.player.isPlaying():
            self.player.pause()
            return
        frozen = self.stack.currentIndex() == 2
        self.reset_frame()
        self.stack.setCurrentIndex(1)
        if frozen and not self.player.source().isEmpty():
            self.player.setPosition(round(self.line.pos * 1000))
        if self.player.source().isEmpty():
            wanted = self.line.pos
            self.player.setSource(QUrl(self.selected()["url"]))
            self.pending_seek = wanted
        self.player.play()

    def media_ready(self, status):
        if (
            status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia)
            and self.pending_seek is not None
        ):
            pos = self.pending_seek
            self.pending_seek = None
            if pos:
                self.player.setPosition(round(pos * 1000))

    def position(self, ms):
        if not hasattr(self, "line") or self.stack.currentIndex() == 2:
            return
        self.line.pos = ms / 1000
        self.position_label.setText(clock(self.line.pos))
        self.line.update()

    def seek(self, t):
        self.reset_frame()
        self.stack.setCurrentIndex(1)
        t = max(0, min(self.line.duration, t))
        if self.player.source().isEmpty() and self.info:
            self.stack.setCurrentIndex(1)
            self.player.setSource(QUrl(self.selected()["url"]))
            self.pending_seek = t
            self.player.pause()
        if self.pending_seek is not None:
            self.pending_seek = t
        self.player.setPosition(round(t * 1000))
        self.position(t * 1000)

    def step(self, delta):
        fps = self.selected().get("fps") or 30
        self.player.pause()
        if not self.info or not self.line.duration:
            return
        self.seek((round(self.line.pos * fps) + delta) / fps)
        self.frame_time = max(
            0, min(self.line.duration, (round(self.line.pos * fps)) / fps)
        )
        self.frame_timer.start(220)

    def reset_frame(self):
        self.frame_serial += 1
        self.frame_timer.stop()

    def decode_frame(self):
        token = self.frame_serial
        t = self.frame_time
        f = self.selected()
        duration = self.line.duration

        def display(data):
            if token != self.frame_serial or self.player.isPlaying():
                return
            pix = QPixmap()
            if pix.loadFromData(data):
                self.still.setPixmap(
                    pix.scaled(
                        self.stack.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
                    )
                )
                self.stack.setCurrentIndex(2)
                self.line.pos = t
                self.position_label.setText(clock(t))
                self.line.update()

        self.async_call(
            lambda: media.frame_at(f, t, duration, lambda: token != self.frame_serial),
            display,
            lambda err: None,
        )

    def boundary(self, entry):
        entry.setText(clock(self.line.pos))
        self.edited()

    def edited(self):
        self.mode.setCurrentIndex(1)
        try:
            self.line.active = self.current_range()
        except ValueError:
            self.line.active = None
        self.line.update()
        self.estimate()

    def mark(self, a, b):
        self.a.setText(clock(a))
        self.b.setText(clock(b))
        self.edited()

    def current_range(self):
        a, b = parse(self.a.text()), parse(self.b.text())
        if a >= b:
            raise ValueError(tr("Конец должен быть позже начала."))
        if self.line.duration and b > self.line.duration:
            raise ValueError(
                tr(
                    "Выбранный интервал выходит за пределы VOD. Длительность записи — {0}."
                ).format(ft.stamp(self.line.duration))
            )
        return [a, b]

    def choose_chapter(self, i):
        if not i:
            self.clear_ranges()
            self.mode.setCurrentIndex(0)
            return
        title = self.category.itemText(i)
        self.ranges = [
            [a, b] for a, b, name in self.line.chapters if title == name and b > a
        ]
        if self.ranges:
            self.mark(*self.ranges[0])
        self.draw_ranges()

    def review(self, i, col):
        self.mark(*self.ranges[i])
        self.seek(self.ranges[i][0])

    def add_range(self):
        try:
            a, b = self.current_range()
        except ValueError as e:
            return self.warn(e)
        if [a, b] not in self.ranges:
            self.ranges.append([a, b])
        self.mode.setCurrentIndex(1)
        self.draw_ranges()

    def remove_range(self):
        i = self.cliptable.currentRow()
        if i >= 0:
            self.ranges.pop(i)
        self.draw_ranges()

    def clear_ranges(self):
        self.ranges = []
        self.line.active = None
        self.draw_ranges()

    def draw_ranges(self):
        self.merge_options()
        self.line.ranges = self.ranges
        self.line.update()
        fill(
            self.cliptable, [(clock(a), clock(b), clock(b - a)) for a, b in self.ranges]
        )
        self.estimate()

    def estimate(self, *_):
        if not hasattr(self, "summary"):
            return
        self.path_label.setText(self.folder.text())
        self.path_label.setToolTip(self.folder.text())
        f = self.selected()
        self.fps.setText(f"{f.get('fps') or '—'} fps")
        d = self.line.duration
        if self.mode.currentIndex() == 1:
            try:
                d = sum(b - a for a, b in self.ranges or [self.current_range()])
            except ValueError:
                d = 0
        fmt = FORMATS[max(0, self.form.currentIndex())]
        n = source.estimate(f, d, fmt) if fmt not in ["MOV", "JSON"] else 0
        try:
            free = shutil.disk_usage(self.folder.text()).free
        except OSError:
            free = 0
        self.summary.setText(
            f"{ft.stamp(d)}   •   {tr('Примерный размер')} ≈ {size(n)}\n{tr('Свободно')}  {size(free)}"
        )

    def list_pages(self):
        self.queue = table([0, 85, 155, 250])
        self.hist = table([0, 95, 160, 165])
        q, h = self.pages[1:3]
        q.addWidget(
            box(
                self.label("Оставьте программу запущенной до завершения очереди."),
                None,
                self.button("Убрать", self.drop),
            )
        )
        q.addWidget(self.queue)
        self.shutdown = self.toggle(
            "Выключить ПК после успешной очереди • один раз", persist=False
        )
        self.shutdown.toggled.connect(self.arm)
        self.shutdown.setEnabled(bool(self.jobs))
        q.addWidget(self.shutdown)
        h.addWidget(
            box(
                self.button("Повторить", self.retry),
                self.button("Открыть папку", self.open_result),
                self.button("Скопировать ссылку", self.copy_link),
                None,
                self.button("Очистить историю", self.clear_history),
            )
        )
        h.addWidget(self.hist)
        self.hist.doubleClicked.connect(lambda *_: self.open_result())

    def draw(self):
        fill(
            self.queue,
            [
                (
                    j["title"],
                    j["format"],
                    len(j["ranges"]) or 1,
                    tr(STATUS[int(j is self.active or j["id"] in self.recorders)]),
                )
                for j in self.jobs
            ],
        )
        fill(
            self.hist,
            [
                (j["title"], j["format"], j.get("date", ""), tr(STATUS[j["status"]]))
                for j in self.history
            ],
        )
        for i, j in enumerate(self.history):
            self.hist.item(i, 3).setToolTip(j.get("note", "") or j.get("path", ""))
        self.shutdown.setEnabled(bool(self.jobs) or self.shutdown.isChecked())
        self.tabs.setTabText(1, f"{tr('Очередь')}  {len(self.jobs)}")
        self.save()

    def enqueue(self):
        try:
            url = source.canonical(self.link.text())
            if not self.info:
                self.load()
                return
            mode = self.mode.currentIndex()
            fmt = FORMATS[self.form.currentIndex()]
            if (mode == 1 or fmt in ("JSON", "MOV")) and not source.vod(url):
                raise ValueError(tr("Для чата или фрагментов нужна ссылка на VOD."))
            pairs = self.ranges.copy() or [self.current_range()] if mode == 1 else []
            if not self.folder.text().strip():
                raise ValueError(tr("Выберите папку сохранения."))
            self.push(
                url,
                self.info["title"],
                fmt,
                pairs,
                mode == 3,
                self.merge.isChecked() and fmt == "MP4" and len(pairs) > 1,
                only_merged=self.only_merged.isChecked(),
            )
        except Exception as e:
            self.warn(e)

    def push(
        self,
        url,
        title,
        fmt="MP4",
        pairs=None,
        rewind=False,
        merge=False,
        auto=False,
        only_merged=False,
    ):
        if self.countdown.isActive():
            self.shutdown.setChecked(False)
        if auto and self.shutdown.isChecked():
            self.shutdown.setChecked(False)
        self.jobs.append(
            dict(
                url=url,
                title=title,
                format=fmt,
                ranges=pairs or [],
                rewind=rewind,
                merge=merge,
                only_merged=merge and only_merged,
                folder=self.folder.text().strip() or str(Path.home() / "Downloads"),
                quality=self.conf.get("quality", ""),
                parallel=self.parallel.value(),
                id=uuid.uuid4().hex[:10],
                auto=auto,
            )
        )
        self.draw()
        self.pump()

    def pump(self):
        if self.updating or self.exiting or not self.jobs:
            return
        for item in self.jobs:
            uid = item["id"]
            if (
                item.get("auto")
                and not source.vod(item["url"])
                and uid not in self.recorders
            ):
                self.record_live(item)
        if self.active:
            return
        job = next((x for x in self.jobs if x["id"] not in self.recorders), None)
        if job is None:
            return
        self.active = job
        self.stop.clear()
        self.stop_btn.show()
        self.update_btn.setEnabled(False)
        self.bar.setValue(0)
        self.activity.setText(tr("Скачивание…") + "  " + job["title"])
        self.draw()
        self.async_call(
            lambda: media.run(job, self.stop.is_set, self.bus.progress.emit),
            lambda path: self.finish(2, path, ""),
            lambda e: self.finish(4 if self.stop.is_set() else 3, "", str(e)),
        )

    def progress(self, n, msg):
        if n < 0 and self.active:
            return
        if n >= 0:
            self.bar.setValue(int(n * 10))
        text = (f"{n:.1f}%   " if n >= 0 else "") + msg
        if self.active:
            self.queue.item(self.jobs.index(self.active), 3).setText(text)
        self.activity.setText(text)
        self.activity.setToolTip(text)

    def record_live(self, job):
        flag = threading.Event()
        self.recorders[job["id"]] = flag
        self.update_btn.setEnabled(False)

        def report(n, msg):
            self.bus.done.emit(self.record_progress, (job, msg))

        def end(path="", exc=None):
            self.recorders.pop(job["id"], None)
            self.completed(
                job,
                2 if path else (4 if flag.is_set() else 3),
                path,
                str(exc or ""),
                flag.is_set(),
            )

        self.async_call(
            lambda: media.run(job, flag.is_set, report), end, lambda e: end(exc=e)
        )
        self.draw()

    def record_progress(self, data):
        j, msg = data
        if j in self.jobs:
            self.queue.item(self.jobs.index(j), 3).setText("LIVE   " + msg)

    def finish(self, status, path, note):
        j = self.active
        self.active = None
        self.stop_btn.hide()
        self.bar.setValue(1000 if status == 2 else 0)
        self.completed(j, status, path, note, self.stop.is_set())

    def completed(self, j, status, path, note, cancelled):
        self.jobs.remove(j)
        self.update_btn.setEnabled(not self.jobs)
        if status != 2 or cancelled:
            self.jobs_failed = True
            self.shutdown.setChecked(False)
        self.history.insert(
            0,
            dict(
                **j,
                path=path,
                note=note,
                status=status,
                date=datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        self.draw()
        msg = tr(STATUS[status]) + "   " + (note or j["title"])
        self.error(msg)
        if self.notifications.isChecked() and self.tray.isVisible():
            self.tray.showMessage(
                "Twitch Downloader", msg, QSystemTrayIcon.Information, 5000
            )
        if self.exiting:
            if not self.recorders and not self.active:
                self.exit_now()
            return
        if self.jobs:
            self.pump()
            return
        if self.shutdown.isChecked() and not self.jobs_failed:
            self.start_countdown()
        elif self.pending:
            self.offer(self.pending)
        self.jobs_failed = False

    def drop(self):
        i = self.queue.currentRow()
        if i < 0:
            return
        self.shutdown.setChecked(False)
        uid = self.jobs[i]["id"]
        if uid in self.recorders:
            self.recorders[uid].set()
        elif self.jobs[i] is self.active:
            self.cancel()
        else:
            self.jobs.pop(i)
            self.draw()

    def cancel(self):
        self.stop.set()
        self.shutdown.setChecked(False)
        self.activity.setText(tr("Остановка…"))

    def history_item(self):
        i = self.hist.currentRow()
        if i < 0:
            self.error(tr("Выберите строку"))
            return None
        return self.history[i]

    def retry(self):
        j = self.history_item()
        if j:
            new = {
                k: v
                for k, v in j.items()
                if k not in ("status", "date", "path", "note")
            }
            new["id"] = uuid.uuid4().hex[:10]
            self.shutdown.setChecked(False)
            self.jobs.append(new)
            self.draw()
            self.pump()

    def copy_link(self):
        j = self.history_item()
        if j:
            QApplication.clipboard().setText(j["url"])

    def open_result(self):
        j = self.history_item()
        if j and not QDesktopServices.openUrl(
            QUrl.fromLocalFile(j.get("path") or j["folder"])
        ):
            self.warn(tr("Не удалось открыть папку."))

    def clear_history(self):
        if (
            QMessageBox.question(
                self, "Twitch Downloader", tr("Очистить историю") + "?"
            )
            == QMessageBox.Yes
        ):
            self.history.clear()
            self.draw()

    def arm(self, checked):
        if not checked:
            self.countdown.stop()
            if hasattr(self, "countbox"):
                self.countbox.hide()
            return
        if (
            not self.jobs
            or QMessageBox.question(
                self,
                "Twitch Downloader",
                tr("Выключить ПК после успешной очереди • один раз") + "?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            != QMessageBox.Yes
        ):
            self.shutdown.setChecked(False)

    def start_countdown(self):
        self.restore()
        self.countbox = QMessageBox(self)
        self.countbox.setWindowTitle("Twitch Downloader")
        self.countbox.setStandardButtons(QMessageBox.Cancel)
        self.countbox.rejected.connect(lambda: self.shutdown.setChecked(False))
        self.countbox.buttonClicked.connect(lambda *_: self.shutdown.setChecked(False))
        self.remaining = 60
        self.countbox.setText(tr("Выключить компьютер через 60 секунд?"))
        self.countbox.open()
        self.countdown.start(1000)

    def shutdown_tick(self):
        self.remaining -= 1
        self.countbox.setText(
            tr("Выключить компьютер через 60 секунд?").replace(
                "60", str(self.remaining)
            )
        )
        if self.remaining <= 0:
            self.countdown.stop()
            if (
                os.name == "nt"
                and self.shutdown.isChecked()
                and not self.jobs
                and not self.updating
            ):
                subprocess.Popen(
                    [
                        str(
                            Path(os.environ["SystemRoot"]) / "System32" / "shutdown.exe"
                        ),
                        "/s",
                        "/t",
                        "0",
                    ],
                    creationflags=source.FLAGS,
                )
            self.shutdown.setChecked(False)

    def favorites_page(self):
        layout = self.pages[3]
        self.login = QLineEdit()
        self.login.setPlaceholderText("@channel")
        self.auto_live = self.toggle("Записывать эфиры", persist=False)
        self.auto_vod = self.toggle("Скачивать новые VOD", persist=False)
        self.fav = table([0, 180, 180, 200])
        self.fav.cellClicked.connect(self.select_fav)
        layout.addWidget(
            box(
                (self.login, 1),
                self.auto_live,
                self.auto_vod,
                self.button("Добавить или изменить", self.add_fav, True),
            )
        )
        layout.addWidget(self.fav)
        layout.addWidget(
            box(
                (
                    self.label(
                        "Проверка каждые 2 минуты, пока программа запущена. Старые VOD пропускаются."
                    ),
                    1,
                ),
                self.button("Проверить сейчас", self.monitor),
                self.button("Убрать", self.remove_fav),
            )
        )

    def show_favs(self):
        fill(
            self.fav,
            [
                (
                    k,
                    "✓" if v["live"] else "—",
                    "✓" if v["vod"] else "—",
                    v.get("status", "…"),
                )
                for k, v in self.favorites.items()
            ],
        )
        self.save()

    def select_fav(self, i, c):
        login = list(self.favorites)[i]
        self.login.setText(login)
        self.auto_live.setChecked(self.favorites[login]["live"])
        self.auto_vod.setChecked(self.favorites[login]["vod"])

    def add_fav(self):
        login = self.login.text().lower().strip().lstrip("@").rstrip("/").split("/")[-1]
        if not re.fullmatch("[a-z0-9_]{1,25}", login):
            return self.warn("@channel")
        v = self.favorites.setdefault(login, {})
        if not v.get("vod"):
            v.pop("seen", None)
        if not v.get("live"):
            v.pop("stream", None)
        v.update(live=self.auto_live.isChecked(), vod=self.auto_vod.isChecked())
        self.show_favs()
        self.monitor()

    def remove_fav(self):
        i = self.fav.currentRow()
        if i >= 0:
            self.favorites.pop(list(self.favorites)[i])
            self.show_favs()

    def monitor(self):
        if (
            self.scanning
            or not self.favorites
            or self.exiting
            or self.updating
            or self.countdown.isActive()
        ):
            return
        self.scanning = True
        names = list(self.favorites)

        def scan():
            for name in names:
                try:
                    value = source.channel(name)
                except Exception as exc:
                    value = exc
                self.bus.done.emit(partial(self.found, name), value)
                time.sleep(0.5)

        self.async_call(scan, lambda _: setattr(self, "scanning", False))

    def found(self, name, result):
        v = self.favorites.get(name)
        if not v or self.exiting or self.updating:
            return
        if isinstance(result, Exception):
            v["status"] = str(result)[:140]
        else:
            _, live, vods = result
            v["status"] = ("LIVE" if live else "●") + "   " + time.strftime("%H:%M")
            if v["live"] and live and v.get("stream") != live["id"]:
                v["stream"] = live["id"]
                self.push(
                    "https://www.twitch.tv/" + name,
                    live.get("title") or name,
                    auto=True,
                )
            if v["vod"]:
                seen = set(v.get("seen", []))
                fresh = (
                    [x for x in reversed(vods) if x["id"] not in seen]
                    if "seen" in v
                    else []
                )
                v["seen"] = list(
                    dict.fromkeys([x["id"] for x in vods] + v.get("seen", []))
                )[:500]
                for x in fresh:
                    self.push(
                        "https://www.twitch.tv/videos/" + x["id"],
                        x.get("title") or name,
                        auto=True,
                    )
        self.show_favs()

    def check(self, manual=True):
        if self.checking or self.updating or self.exiting:
            return
        self.checking = True
        self.update_btn.setEnabled(False)

        def done(tag):
            self.checking = False
            self.update_btn.setEnabled(not self.jobs)
            if tag and ft.version_tuple(tag) > ft.version_tuple(ft.VERSION):
                self.offer(tag)
            elif manual:
                QMessageBox.information(
                    self,
                    "Twitch Downloader",
                    tr(
                        "Новых версий нет."
                        if tag
                        else "Не удалось проверить GitHub. Повторите позже."
                    ),
                )

        self.async_call(ft.latest_version, done, lambda e: done(None))

    def offer(self, tag):
        if (
            self.jobs
            or self.countdown.isActive()
            or self.exiting
            or not self.isVisible()
        ):
            self.pending = tag
            return
        self.pending = None
        box = QMessageBox(self)
        box.setWindowTitle(tr("Доступно обновление"))
        box.setText(f"Twitch Downloader   {ft.VERSION} → {tag}")
        box.setInformativeText(
            tr("Программа скачает обновление, установит его и перезапустится.")
        )
        update = box.addButton(tr("Обновить"), QMessageBox.AcceptRole)
        box.addButton(tr("Позже"), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() != update:
            return
        if self.jobs:
            self.pending = tag
            return
        self.updating = True
        self.stop.clear()
        self.player.stop()
        self.tabs.setEnabled(False)
        self.stop_btn.show()

        def failed(exc):
            self.updating = False
            self.tabs.setEnabled(True)
            self.stop_btn.hide()
            self.bar.setValue(0)
            self.error(
                tr("Остановлено")
                if self.stop.is_set()
                else tr("Не удалось обновить программу. Повторите позже.")
            )
            if self.exiting:
                self.exit_now()

        def install(path):
            if self.stop.is_set():
                return failed(None)
            # A completed installer download must never be treated as a job
            # that needs confirmation or can be minimized into the tray.
            self.updating = False
            self.stop_btn.hide()
            self.activity.setText(tr("Установка обновления…"))
            try:
                updater.install(path)
            except Exception as e:
                return failed(e)
            self.exit_now()

        self.async_call(
            lambda: updater.fetch_installer(
                tag,
                lambda n: self.bus.progress.emit(n, tr("Загрузка обновления…")),
                self.stop.is_set,
            ),
            install,
            failed,
        )

    def restore(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if self.pending and not self.jobs:
            self.offer(self.pending)

    def quit(self):
        self.exiting = True
        self.close()

    def closeEvent(self, event):
        if (
            self.tray.isVisible()
            and self.hide_on_close.isChecked()
            and not self.exiting
        ):
            self.player.pause()
            self.hide()
            event.ignore()
            return
        if self.active or self.recorders or self.updating:
            event.ignore()
            if (
                QMessageBox.question(
                    self,
                    "Twitch Downloader",
                    tr("Остановить загрузку и выйти?"),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                == QMessageBox.Yes
            ):
                self.exiting = True
                self.cancel()
                for flag in self.recorders.values():
                    flag.set()
                if not self.active and not self.recorders and not self.updating:
                    self.exit_now()
            else:
                self.exiting = False
            return
        event.accept()
        self.exit_now()

    def exit_now(self):
        # Only called after jobs have completed or cancellation has finished.
        # quit() sends another close event, which can reopen a modal dialog.
        self.exiting = True
        self.watch.stop()
        self.timer.stop()
        self.frame_timer.stop()
        self.countdown.stop()
        self.save()
        self.tray.hide()
        self.player.stop()
        self.hide()
        QApplication.exit(0)

    def translate(self, i):
        if i != lang.language:
            lang.select(i)
        for w, key in self.texts:
            w.setText(tr(key))
        for idx, key in enumerate(
            ["Загрузка", "Очередь", "История", "Избранное", "Настройки"]
        ):
            self.tabs.setTabText(idx, tr(key))
        for t, keys in [
            (self.cliptable, ["От", "До", "Длительность"]),
            (self.queue, ["Название", "Формат", "Выбор фрагментов", "Прогресс"]),
            (self.hist, ["Название", "Формат", "Дата", "Статус"]),
            (
                self.fav,
                ["Канал", "Записывать эфиры", "Скачивать новые VOD", "Наблюдение"],
            ),
        ]:
            t.setHorizontalHeaderLabels([tr(k) for k in keys])
        for combo, items, index in [
            (
                self.form,
                FORMATS[:4] + [tr("Чат · JSON"), tr("Чат с прозрачностью · MOV")],
                self.conf.get("format", 0),
            ),
            (self.mode, [tr(k) for k in MODES], max(0, self.mode.currentIndex())),
        ]:
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(items)
            combo.setCurrentIndex(index)
            combo.blockSignals(False)
        self.merge_options()
        self.show_action.setText(tr("Открыть"))
        self.quit_action.setText(tr("Выйти"))
        self.set_a.setToolTip(tr("Взять время с плеера"))
        self.set_b.setToolTip(tr("Взять время с плеера"))
        self.link.setPlaceholderText("https://www.twitch.tv/videos/…")
        if self.activity.text() in lang.labels["Готов к работе"]:
            self.activity.setText(tr("Готов к работе"))
        if not self.info:
            self.title.setText(tr("Вставьте ссылку Twitch для начала"))
            self.cover.setText("▶  " + tr("Предпросмотр"))
        self.player_state()
        self.populate()
        self.show_favs()
        self.draw()
        self.paint_theme()

    def theme(self):
        self.dark = not self.dark
        self.preference("dark", self.dark)
        self.paint_theme()

    def paint_theme(self):
        self.theme_btn.setText(tr("Светлая тема" if self.dark else "Тёмная тема"))
        bg, card, field, text, dim, line, btn, hover = (
            (
                "#12121c",
                "#1c1c2a",
                "#131420",
                "#f4f3fc",
                "#bcbad1",
                "#353449",
                "#302f44",
                "#454360",
            )
            if self.dark
            else (
                "#f2f3fa",
                "#ffffff",
                "#f6f7fb",
                "#232135",
                "#56536b",
                "#dedfeb",
                "#eae9f6",
                "#dfdcf3",
            )
        )
        self.setStyleSheet(f"""
        QWidget {{color:{text};font-family:"Segoe UI","Arial";font-size:13px;}}
        QMainWindow,QScrollArea,QScrollArea>QWidget>QWidget,QTabWidget::pane,QMessageBox,QMenu {{background:{bg};border:none;}}
        QFrame#card {{background:{card};border:1px solid {line};border-radius:14px;}}
        QLabel#title {{font-size:22px;font-weight:700;}}
        QLabel#headline {{font-size:16px;font-weight:600;}}
        QLabel#soft {{color:{dim};}}
        QLabel#code {{font-family:Consolas,monospace;font-size:14px;}}
        QPushButton,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {{background:{field};border:1px solid {line};padding:7px 10px;border-radius:7px;min-height:18px;selection-background-color:#7040dc;selection-color:white;}}
        QComboBox QAbstractItemView,QMenu {{color:{text};background:{card};selection-color:white;selection-background-color:#7144d2;outline:0;}}
        QComboBox QAbstractItemView::item,QMenu::item {{padding:7px;}}
        QMenu::item:selected {{background:#7144d2;color:white;}}
        QLineEdit:focus,QComboBox:focus {{border:1px solid #9770ff;}}
        QPushButton {{background:{btn};font-weight:600;}}
        QPushButton:hover {{background:{hover};}}
        QPushButton#primary {{background:#7040db;color:white;border:1px solid #8050e7;}}
        QPushButton#primary:hover {{background:#8151ea;}}
        QPushButton:disabled,QCheckBox:disabled {{color:{dim};}}
        QTabBar::tab {{color:{dim};font-size:14px;padding:12px 19px;font-weight:600;border-bottom:2px solid {line};}}
        QTabBar::tab:selected {{color:{text};border-bottom:3px solid #9364ff;}}
        QTableWidget {{border:1px solid {line};background:{field};alternate-background-color:{card};selection-background-color:#6742bc;selection-color:white;border-radius:7px;outline:none;}}
        QHeaderView::section {{background:{btn};border:0;color:{dim};padding:8px;}}
        QProgressBar {{border:0;background:{line};border-radius:3px;}}
        QProgressBar::chunk {{background:#8c5cff;border-radius:3px;}}
        QToolTip {{color:{text};background:{card};border:1px solid {line};}}
        """)


if __name__ == "__main__":
    from PySide6.QtCore import QLockFile

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Twitch Downloader")
    HOME.mkdir(parents=True, exist_ok=True)
    instance = QLockFile(str(HOME / "studio.lock"))
    if not instance.tryLock(1600):
        QMessageBox.information(
            None, "Twitch Downloader", "Twitch Downloader • " + tr("Открыть") + " ↗"
        )
        sys.exit(0)
    studio = Studio()
    studio.show()
    try:
        sys.exit(app.exec())
    finally:
        instance.unlock()
