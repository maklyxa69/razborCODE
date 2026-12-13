# ============================================================
# razborCODE — main.py
# Windows 10/11 x64
# Python 3.10–3.14
#
# Папка проекта:
# C:\Users\User\OneDrive\Desktop\razborCODE
#
# Установка библиотек в PowerShell:
# python -m pip install -U PySide6-Essentials pyinstaller
#
# Запуск программы:
# python main.py
#
# Сборка EXE со встроенной иконкой:
# python main.py --build
#
# Звуки, иконка и заставка встроены в код.
# Декомпиляторы скачиваются автоматически при первом разборе.
# Поддерживается кэширование результатов.
# Точный оригинальный исходный код восстановить удаётся не всегда.
# Для PyInstaller может быть доступен только код загрузчика.
# Воспроизведение звука и сборка на Windows 11 ещё не проверены.
# ============================================================

import os
import sys
import re
import time
import wave
import base64
import struct
import shutil
import hashlib
import zipfile
import tempfile
import subprocess
import urllib.request

from pathlib import Path
from threading import Event
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import (
    Qt,
    QSize,
    QThread,
    Signal,
    QTimer,
    QSettings,
    QRectF,
    QPropertyAnimation,
    QEasingCurve,
    QVariantAnimation,
    QBuffer,
    QIODevice
)

from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QLinearGradient,
    QPen,
    QFont,
    QSyntaxHighlighter,
    QTextCursor,
    QTextFormat,
    QShortcut,
    QKeySequence,
    QIcon,
    QPixmap
)

from PySide6.QtWidgets import *


# ============================================================
# НАСТРОЙКИ ПРОГРАММЫ
# ============================================================

APP_NAME = "razborCODE"
VERSION = "2.0"

ROOT = Path(
    os.environ.get(
        "LOCALAPPDATA",
        str(Path.home())
    )
) / "razborCODE"

ROOT.mkdir(
    parents=True,
    exist_ok=True
)

OUT = ROOT / "results"
TOOLS = ROOT / "tools"

SOUND_ENABLED = True
ANIMATIONS_ENABLED = True

MAX_ANALYSIS_TIME = 600
MAX_PREVIEW_SIZE = 196608

sound_dir = None


# ============================================================
# КОМПОНЕНТЫ ДЕКОМПИЛЯЦИИ
# ============================================================

PACKS = {
    "dotnet": (
        "dotnet.exe",
        "https://builds.dotnet.microsoft.com/dotnet/Runtime/8.0.34/dotnet-runtime-8.0.34-win-x64.zip",
        "7c605e2a187cb315d90b6b595358260443df863040d6c95597f8d8a2f2061786"
    ),

    "ilspy": (
        "tools/net8.0/any/ilspycmd.dll",
        "https://api.nuget.org/v3-flatcontainer/ilspycmd/9.1.0.7988/ilspycmd.9.1.0.7988.nupkg",
        "2b5058f5ccc164c33b7aabf1a5eb0cf3d3a6af6c145aaf58efd3ed891443af7c"
    ),

    "reko": (
        "decompile.dll",
        "https://github.com/uxmal/reko/releases/download/version-0.12.5/CmdLine-0.12.5-x64-418d3538ee.zip",
        "26a0705ed12928d4c0543e2f2c1846fe293220df66ddb41e922afa7c6a4ff9fe"
    )
}


# ============================================================
# ВСТРОЕННЫЙ ЗВУК НАЖАТИЯ
# ============================================================

CLICK = (
    "gICAgIF/j5qPmpuQlqOJd4F6bXJvXnCIgYCTm5imoYaGjX1qa2VecnlveZKXk6Ca"
    "jZGUf21zbmVtcWpyio2Jk5eRkZWGd3t6b21xb21+hYCEjpCLj4+Cf4N/c3J3c3N9"
    "fnt/iYmFi4uEg4eDeXl9eHZ7e3h6goSAg4iGhIeIgH2AgHp5fHp3fYF/foKFg4OG"
    "hYCBg4B9fH58en1+fHx/goKCg4SDg4ODgH1/f318fX58fICAgICCgoKCg4KAgICA"
    "f359fn59f4B/foCCgYCBgoCAgH5/gICAgIGBgICBgICAgICAf35/gH9/gICAgICA"
    "gICAgICAgICAgICAgICAgH9/gH9/gICAf4CAgICAgICAgICAgIB/f4B/f4CAgICA"
    "gICAgICAgICAgICA"
)


def click():
    global sound_dir

    if not SOUND_ENABLED or os.name != "nt":
        return

    try:
        import winsound

        if sound_dir is None:
            sound_dir = tempfile.TemporaryDirectory(
                prefix="razbor_sound_"
            )

            sound_path = (
                Path(sound_dir.name) / "tap.wav"
            )

            with wave.open(str(sound_path), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(1)
                w.setframerate(12000)

                w.writeframes(
                    base64.b64decode(CLICK)
                )

        winsound.PlaySound(
            str(Path(sound_dir.name) / "tap.wav"),
            winsound.SND_FILENAME
            | winsound.SND_ASYNC
            | winsound.SND_NODEFAULT
        )

    except (OSError, RuntimeError, ImportError):
        pass


# ============================================================
# СОЗДАНИЕ ИКОНКИ
# ============================================================

def app_icon():
    icon = QIcon()

    for size in (16, 24, 32, 48, 64, 128, 256):
        pix = QPixmap(size, size)

        pix.fill(Qt.transparent)

        p = QPainter(pix)

        p.setRenderHint(
            QPainter.Antialiasing
        )

        p.scale(
            size / 100,
            size / 100
        )

        p.setPen(Qt.NoPen)

        gradient = QLinearGradient(
            0, 0, 80, 100
        )

        gradient.setColorAt(
            0,
            QColor("#34343f")
        )

        gradient.setColorAt(
            1,
            QColor("#0b0b10")
        )

        p.setBrush(gradient)

        p.drawRoundedRect(
            QRectF(1, 1, 98, 98),
            23,
            23
        )

        p.setPen(
            QPen(
                QColor("#f5f5ff"),
                8,
                Qt.SolidLine,
                Qt.RoundCap,
                Qt.RoundJoin
            )
        )

        for x, dx in [
            (34, -17),
            (66, 17)
        ]:
            p.drawLine(
                x, 32,
                x + dx, 50
            )

            p.drawLine(
                x + dx, 50,
                x, 68
            )

        p.setPen(
            QPen(
                QColor("#baff48"),
                8,
                Qt.SolidLine,
                Qt.RoundCap
            )
        )

        p.drawLine(
            57, 23,
            43, 77
        )

        p.end()

        icon.addPixmap(pix)

    return icon


def write_icon(icon, path):
    images = []

    sizes = [
        16, 24, 32,
        48, 64, 128, 256
    ]

    data = struct.pack(
        "<HHH",
        0,
        1,
        len(sizes)
    )

    pos = 6 + 16 * len(sizes)

    for size in sizes:
        buffer = QBuffer()

        buffer.open(
            QIODevice.WriteOnly
        )

        icon.pixmap(
            QSize(size, size),
            1.0
        ).save(buffer, "PNG")

        raw = bytes(buffer.data())

        images.append(raw)

        data += struct.pack(
            "<BBBBHHII",
            size % 256,
            size % 256,
            0,
            0,
            1,
            32,
            len(raw),
            pos
        )

        pos += len(raw)

    path.write_bytes(
        data + b"".join(images)
    )


# ============================================================
# АВТОМАТИЧЕСКАЯ СБОРКА EXE
# ============================================================

def build(icon):
    src = Path(__file__).resolve()

    print("=" * 50)
    print("Сборка razborCODE")
    print("=" * 50)

    with tempfile.TemporaryDirectory(
        prefix="razbor_build_"
    ) as temp:

        temp = Path(temp)

        ico = temp / "razborCODE.ico"

        write_icon(icon, ico)

        command = [
            sys.executable,
            "-m",
            "PyInstaller",

            "--noconfirm",
            "--onefile",
            "--windowed",

            "--name",
            APP_NAME,

            "--icon",
            str(ico),

            "--workpath",
            str(temp / "build"),

            "--specpath",
            str(temp),

            "--distpath",
            str(src.parent / "dist"),

            str(src)
        ]

        result = subprocess.call(
            command,
            cwd=src.parent
        )

        if result == 0:
            print("\nСборка завершена!")

            print(
                src.parent
                / "dist"
                / "razborCODE.exe"
            )

        return result


# ============================================================
# ПЛАВНЫЕ АНИМАЦИИ
# ============================================================

def fade(widget, duration=190):
    if not ANIMATIONS_ENABLED:
        return

    if not widget.isVisible():
        return

    if not hasattr(widget, "_fade"):
        effect = QGraphicsOpacityEffect(widget)

        widget.setGraphicsEffect(effect)

        animation = QPropertyAnimation(
            effect,
            b"opacity",
            widget
        )

        animation.setEasingCurve(
            QEasingCurve.OutCubic
        )

        animation.finished.connect(
            lambda: effect.setEnabled(False)
        )

        widget._fade = animation

    animation = widget._fade

    animation.stop()

    widget.graphicsEffect().setEnabled(True)

    animation.setDuration(duration)

    animation.setStartValue(0.12)
    animation.setEndValue(1.0)

    animation.start()


def animate_window(window):
    if not ANIMATIONS_ENABLED:
        return

    window.setWindowOpacity(0.0)

    window.appear = QPropertyAnimation(
        window,
        b"windowOpacity",
        window
    )

    window.appear.setDuration(300)

    window.appear.setStartValue(0.0)
    window.appear.setEndValue(1.0)

    window.appear.setEasingCurve(
        QEasingCurve.OutCubic
    )

    window.appear.start()


# ============================================================
# ОПРЕДЕЛЕНИЕ ТИПА ПРОГРАММЫ
# ============================================================

def managed(path):
    with path.open("rb") as f:
        dos = f.read(64)

        if (
            len(dos) != 64
            or dos[:2] != b"MZ"
        ):
            raise ValueError(
                "Это не Windows EXE или DLL."
            )

        f.seek(
            int.from_bytes(
                dos[60:],
                "little"
            )
        )

        pe = f.read(24)

        if (
            len(pe) != 24
            or pe[:4] != b"PE\0\0"
        ):
            raise ValueError(
                "Не найден заголовок PE."
            )

        header = f.read(
            struct.unpack_from(
                "<H",
                pe,
                20
            )[0]
        )

        base = {
            b"\x0b\x01": 96,
            b"\x0b\x02": 112
        }.get(header[:2])

        if not base or len(header) < base:
            raise ValueError(
                "Повреждён заголовок программы."
            )

        return (
            len(header) >= base + 120
            and struct.unpack_from(
                "<I",
                header,
                base - 4
            )[0] >= 15
            and all(
                struct.unpack_from(
                    "<II",
                    header,
                    base + 112
                )
            )
        )


def sources(folder):
    priority = {
        "SourceCode.cs": 0,
        "program_text.c": 1,
        "program_text.dis": 3
    }

    return sorted(
        (
            p for p in folder.iterdir()
            if p.is_file()
            and not p.is_symlink()
            and p.suffix.lower() in {
                ".cs",
                ".c",
                ".h",
                ".dis",
                ".asm"
            }
        ),
        key=lambda p: (
            priority.get(
                p.name,
                2 if p.suffix == ".c" else 4
            ),
            p.name
        )
    )


# ============================================================
# ФОНОВЫЙ ПОТОК ДЕКОМПИЛЯЦИИ
# ============================================================

class Job(QThread):
    status = Signal(str)
    ready = Signal(object, str)
    error = Signal(str)

    def __init__(self, path, cache):
        super().__init__()

        self.path = path
        self.cache = cache

        self.stop = Event()

    def check(self):
        if self.stop.is_set():
            raise InterruptedError(
                "Разбор остановлен"
            )

    def install(self, name):
        rel, url, expected = PACKS[name]

        dest = TOOLS / name

        if (dest / rel).is_file():
            return dest / rel

        self.status.emit(
            "Загрузка компонентов · " + name
        )

        with tempfile.TemporaryDirectory(
            dir=TOOLS
        ) as temp:

            temp = Path(temp)

            archive = temp / "pack.zip"

            digest = hashlib.sha256()

            with urllib.request.urlopen(
                url,
                timeout=45
            ) as src, archive.open("wb") as out:

                while data := src.read(512 * 1024):
                    self.check()

                    digest.update(data)
                    out.write(data)

            if digest.hexdigest() != expected:
                raise ValueError(
                    "Не совпала контрольная сумма "
                    + name
                )

            self.status.emit(
                "Установка компонентов · " + name
            )

            unpacked = temp / "files"

            with zipfile.ZipFile(archive) as z:
                for item in z.infolist():
                    self.check()

                    z.extract(
                        item,
                        unpacked
                    )

            if not (unpacked / rel).is_file():
                raise RuntimeError(
                    "Неполный комплект " + name
                )

            if dest.exists():
                shutil.copytree(
                    unpacked,
                    dest,
                    dirs_exist_ok=True
                )
            else:
                unpacked.rename(dest)

        return dest / rel

    def run(self):
        try:
            self.analyze()

        except Exception as error:
            self.error.emit(str(error))

    def analyze(self):
        src = self.path

        if (
            src.suffix.lower() not in (
                ".exe",
                ".dll"
            )
            or not src.is_file()
        ):
            raise ValueError(
                "Выберите EXE или DLL."
            )

        net = managed(src)

        dll = src.with_suffix(".dll")

        if (
            not net
            and src.suffix.lower() == ".exe"
            and dll.is_file()
        ):
            config = src.with_suffix(
                ".runtimeconfig.json"
            )

            if config.is_file() and managed(dll):
                src = dll
                net = True

        engine = "ilspy" if net else "reko"

        kind = (
            "C# · ILSpy"
            if net
            else "C-псевдокод · Reko"
        )

        self.status.emit(
            "Проверка файла · " + src.name
        )

        # Проверка кэша

        digest = hashlib.sha256(
            (
                engine
                + "-v2"
                + src.suffix.lower()
            ).encode()
        )

        initial = src.stat()

        with src.open("rb") as f:
            while chunk := f.read(4 * 1024 * 1024):
                self.check()

                digest.update(chunk)

            f.seek(
                max(
                    0,
                    initial.st_size - 65536
                )
            )

            if (
                not net
                and b"MEI\x0c\x0b\x0a\x0b\x0e"
                in f.read()
            ):
                kind = "PyInstaller · только загрузчик"

        OUT.mkdir(
            parents=True,
            exist_ok=True
        )

        key = digest.hexdigest()

        if self.cache:
            folders = sorted(
                OUT.glob(
                    "*_" + key[:20] + "_*"
                ),
                key=lambda p: p.stat().st_mtime_ns,
                reverse=True
            )

            for folder in folders:
                self.check()

                marker = folder / ".ready"

                if (
                    marker.is_file()
                    and marker.read_text() == key
                    and sources(folder)
                ):
                    self.ready.emit(
                        folder,
                        kind + " · из кэша"
                    )

                    return

        TOOLS.mkdir(
            parents=True,
            exist_ok=True
        )

        # Параллельная загрузка компонентов

        with ThreadPoolExecutor(
            max_workers=2
        ) as pool:

            runtime, tool = pool.map(
                self.install,
                ("dotnet", engine)
            )

        self.check()

        self.status.emit(
            "Разбор · " + kind
        )

        # Анализ локальной копии файла

        with tempfile.TemporaryDirectory(
            prefix="razbor_analysis_"
        ) as temp:

            temp = Path(temp)

            sample = temp / (
                "program" + src.suffix.lower()
            )

            shutil.copyfile(
                src,
                sample
            )

            self.check()

            now = src.stat()

            if (
                now.st_mtime_ns != initial.st_mtime_ns
                or now.st_size != initial.st_size
            ):
                raise RuntimeError(
                    "Файл изменился. Повторите разбор."
                )

            if net:
                args = [
                    "--disable-updatecheck"
                ]
            else:
                args = [
                    "-q",
                    "--extract-resources",
                    "false"
                ]

            result = temp / "program.reko"

            if net:
                result.mkdir()

            env = dict(
                os.environ,
                DOTNET_ROOT=str(runtime.parent),
                DOTNET_CLI_TELEMETRY_OPTOUT="1",
                DOTNET_NOLOGO="1"
            )

            log = temp / "engine.log"

            output = (
                result / "SourceCode.cs"
                if net
                else temp / "stdout.log"
            )

            command = [
                str(runtime),
                str(tool),
                *args,
                str(sample)
            ]

            with log.open("wb") as err, output.open("wb") as out:
                with subprocess.Popen(
                    command,
                    cwd=temp,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=out,
                    stderr=err,
                    creationflags=getattr(
                        subprocess,
                        "CREATE_NO_WINDOW",
                        0
                    )
                ) as proc:

                    deadline = (
                        time.monotonic()
                        + MAX_ANALYSIS_TIME
                    )

                    while proc.poll() is None:
                        if (
                            self.stop.wait(0.1)
                            or time.monotonic() > deadline
                        ):
                            proc.kill()
                            proc.wait()

                            self.check()

                            raise TimeoutError(
                                "Превышено время разбора."
                            )

            self.check()

            files = (
                sources(result)
                if result.is_dir()
                else []
            )

            if (
                proc.returncode
                or not any(
                    p.stat().st_size
                    for p in files
                )
            ):
                with log.open("rb") as f:
                    detail = f.read(600).decode(
                        "utf-8",
                        "replace"
                    )

                raise RuntimeError(
                    "Не удалось восстановить код.\n"
                    + detail
                )

            self.status.emit(
                "Сохранение результата..."
            )

            dest = Path(
                tempfile.mkdtemp(
                    dir=OUT,
                    prefix=(
                        src.stem[:28]
                        + "_"
                        + key[:20]
                        + "_"
                    )
                )
            )

            try:
                for file in files:
                    self.check()

                    shutil.move(
                        str(file),
                        dest / file.name
                    )

                (dest / ".ready").write_text(key)

            except Exception:
                shutil.rmtree(
                    dest,
                    ignore_errors=True
                )

                raise

            self.ready.emit(
                dest,
                kind
            )


# ============================================================
# ДИЗАЙН ИНТЕРФЕЙСА
# ============================================================

STYLE = """
QWidget {
    background: #0d0d0f;
    color: #d5d5da;
    font: 13px 'Segoe UI';
}

#bar, #side, #card, QTabBar, QStatusBar {
    background: #121215;
}

QFrame#card {
    border: 1px solid #25252a;
    border-radius: 11px;
}

#logo {
    font: bold 17px 'Segoe UI';
    color: #fafafa;
}

#heading {
    font: 600 16px 'Segoe UI';
    color: #fafafa;
}

QLabel {
    background: transparent;
}

#muted {
    color: #909099;
    font-size: 12px;
}

QPushButton {
    background: transparent;
    color: #b4b4bd;
    border: 0;
    border-radius: 6px;
    padding: 7px 12px;
}

QPushButton:hover {
    background: #242429;
    color: #ffffff;
}

QPushButton:pressed {
    background: #34343b;
}

QPushButton:checked {
    background: #242429;
    color: white;
}

QPushButton:disabled {
    color: #58585e;
}

QPushButton#primary {
    background: #eeeeef;
    color: #101014;
    font-weight: 600;
    padding: 10px 22px;
    border-radius: 8px;
}

QPushButton#primary:hover {
    background: #d6d6dd;
}

QPushButton#primary:pressed {
    background: #baff48;
}

QPushButton#quit:hover {
    background: #c64248;
    color: white;
}

QPushButton#nav {
    font: 16px 'Segoe UI';
    padding: 4px 13px;
}

QPlainTextEdit {
    border: 0;
    color: #d5d8e1;
    selection-background-color: #393c53;
}

QLineEdit {
    background: #1b1b20;
    border: 1px solid #303036;
    border-radius: 6px;
    padding: 7px;
}

QLineEdit:focus {
    border: 1px solid #777784;
}

QTabBar::tab {
    background: #121215;
    color: #95959e;
    padding: 8px 15px;
    border-right: 1px solid #222227;
}

QTabBar::tab:selected {
    background: #0d0d0f;
    color: #eeeeee;
    border-top: 1px solid #c7c7d0;
}

QTabBar::tab:hover {
    color: white;
    background: #1b1b20;
}

QProgressBar {
    background: #222228;
    border: 0;
}

QProgressBar::chunk {
    background: #baff48;
}

QScrollBar {
    background: #111115;
    border: none;
    width: 10px;
    height: 10px;
}

QScrollBar::handle {
    background: #37373d;
    min-height: 20px;
    min-width: 20px;
    border-radius: 4px;
}

QScrollBar::handle:hover {
    background: #555560;
}

QScrollBar::add-line, QScrollBar::sub-line {
    width: 0;
    height: 0;
}

QStatusBar {
    border-top: 1px solid #222227;
    color: #aaaab1;
    font-size: 12px;
}

QStatusBar::item {
    border: 0;
}

QToolTip {
    color: white;
    background: #26262e;
    border: 1px solid #383840;
    padding: 5px;
}
"""


# ============================================================
# СОЗДАНИЕ ЭЛЕМЕНТОВ ИНТЕРФЕЙСА
# ============================================================

def row(parent, vertical=False, padding=0, gap=4):
    layout = (
        QVBoxLayout(parent)
        if vertical
        else QHBoxLayout(parent)
    )

    layout.setContentsMargins(
        padding,
        padding,
        padding,
        padding
    )

    layout.setSpacing(gap)

    return layout


def button(layout, text, action, name="", tip=""):
    b = QPushButton(text)

    b.setObjectName(name)

    b.setCursor(
        Qt.PointingHandCursor
    )

    b.setToolTip(tip)

    b.pressed.connect(click)

    b.clicked.connect(
        lambda: action()
    )

    layout.addWidget(b)

    return b


# ============================================================
# АНИМИРОВАННЫЕ ПЕРЕКЛЮЧАТЕЛИ
# ============================================================

class Switch(QCheckBox):
    def __init__(self, value):
        super().__init__()

        self.setFixedSize(42, 24)

        self.setCursor(
            Qt.PointingHandCursor
        )

        self.setChecked(value)

        self.pos_x = 22 if value else 4

        self.slide = QVariantAnimation(self)

        self.slide.setDuration(180)

        self.slide.setEasingCurve(
            QEasingCurve.OutCubic
        )

        self.slide.valueChanged.connect(
            self.move_dot
        )

        self.toggled.connect(
            self.toggle_dot
        )

        self.pressed.connect(click)

    def move_dot(self, x):
        self.pos_x = round(x)

        self.update()

    def toggle_dot(self, enabled):
        self.slide.stop()

        target = 22 if enabled else 4

        if not ANIMATIONS_ENABLED:
            self.move_dot(target)
            return

        self.slide.setStartValue(
            self.pos_x
        )

        self.slide.setEndValue(target)

        self.slide.start()

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)

        p.setRenderHint(
            QPainter.Antialiasing
        )

        p.setPen(Qt.NoPen)

        progress = (
            self.pos_x - 4
        ) / 18

        progress = max(
            0,
            min(1, progress)
        )

        red = int(45 + 185 * progress)
        green = int(45 + 185 * progress)
        blue = int(50 + 185 * progress)

        p.setBrush(
            QColor(red, green, blue)
        )

        p.drawRoundedRect(
            QRectF(1, 1, 40, 22),
            11,
            11
        )

        circle_color = int(
            165 - 145 * progress
        )

        p.setBrush(
            QColor(
                circle_color,
                circle_color,
                circle_color
            )
        )

        p.drawEllipse(
            self.pos_x,
            4,
            16,
            16
        )


# ============================================================
# ЗАСТАВКА С АМ НЯМОМ
# ============================================================

class Splash(QWidget):
    def __init__(self):
        super().__init__(
            None,
            Qt.SplashScreen
            | Qt.FramelessWindowHint
        )

        self.setFixedSize(410, 260)

        self.move(
            QApplication.primaryScreen()
            .availableGeometry()
            .center() - self.rect().center()
        )

        self.setAttribute(
            Qt.WA_TranslucentBackground
        )

        self.start = time.monotonic()

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.update
        )

        self.timer.start(16)

    def paintEvent(self, event):
        p = QPainter(self)

        p.setRenderHint(
            QPainter.Antialiasing
        )

        p.setPen(QColor("#333338"))
        p.setBrush(QColor("#121214"))

        p.drawRoundedRect(
            1, 1,
            408, 258,
            10, 10
        )

        p.setPen(Qt.NoPen)

        def oval(x, y, w, h, color):
            p.setBrush(QColor(color))

            p.drawEllipse(x, y, w, h)

        p.save()

        p.translate(205, 110)
        p.scale(0.93, 0.93)

        # Статичный значок Ам Няма

        oval(-66, 57, 132, 11, "#09090b")

        edge = QColor("#366613")

        green = QLinearGradient(
            0, -43,
            0, 62
        )

        green.setColorAt(0, "#dbff4e")
        green.setColorAt(0.46, "#a9ed12")
        green.setColorAt(1, "#62ad09")

        def shape(path, fill, outline=edge, width=2):
            p.setBrush(fill)

            p.setPen(
                QPen(outline, width)
            )

            p.drawPath(path)

            p.setPen(Qt.NoPen)

        # Антенна

        stalk = QPainterPath()

        stalk.moveTo(-2, -37)

        stalk.quadTo(
            -10, -70,
            19, -67
        )

        p.setPen(
            QPen(
                edge,
                8,
                Qt.SolidLine,
                Qt.RoundCap
            )
        )

        p.drawPath(stalk)

        p.setPen(
            QPen(
                QColor("#adf330"),
                4,
                Qt.SolidLine,
                Qt.RoundCap
            )
        )

        p.drawPath(stalk)

        p.setPen(Qt.NoPen)

        oval(12, -74, 19, 16, "#4c7f13")
        oval(14, -73, 15, 12, "#b2f632")
        oval(16, -72, 7, 4, "#e1ff91")

        # Лапки

        for x in (-61, 26, -37, 2):
            y = 31 if x in (-61, 26) else 38

            oval(x, y, 35, 27, "#35670c")
            oval(x + 2, y + 1, 31, 24, "#88ce0c")
            oval(x + 5, y + 9, 25, 12, "#a5eb13")

        # Тело

        body = QPainterPath()

        body.moveTo(-68, 11)

        body.cubicTo(
            -71, -19,
            -43, -46,
            0, -46
        )

        body.cubicTo(
            42, -46,
            71, -22,
            68, 11
        )

        body.cubicTo(
            65, 41,
            36, 54,
            0, 54
        )

        body.cubicTo(
            -37, 54,
            -65, 42,
            -68, 11
        )

        shape(body, green)

        oval(-54, -14, 8, 6, "#d4fa5b")
        oval(-59, -6, 5, 4, "#d4fa5b")

        # Рот

        mouth = QPainterPath()

        mouth.moveTo(-58, 4)

        mouth.cubicTo(
            -34, 11,
            34, 11,
            58, 4
        )

        mouth.cubicTo(
            45, 54,
            -44, 54,
            -58, 4
        )

        shape(
            mouth,
            QColor("#331424"),
            QColor("#2c220c")
        )

        p.save()

        p.setClipPath(mouth)

        oval(-36, 25, 72, 29, "#ec4f62")
        oval(-25, 26, 34, 12, "#ff8290")

        # Зубы

        for x, y, h in [
            (-44, 6, 16),
            (-23, 8, 10),
            (23, 8, 10),
            (44, 6, 16)
        ]:
            tooth = QPainterPath()

            tooth.moveTo(
                x - 7,
                y - 3
            )

            tooth.lineTo(
                x + 7,
                y - 3
            )

            tooth.quadTo(
                x,
                y + h + 5,
                x - 7,
                y - 3
            )

            shape(
                tooth,
                QColor("white"),
                QColor("#dfdfda"),
                1
            )

        p.restore()

        # Глаза

        for x in (-18, 18):
            oval(x - 21, -46, 42, 51, "#41600d")
            oval(x - 19, -44, 38, 48, "#e4ece9")
            oval(x - 18, -44, 36, 44, "#ffffff")

            pupil = -10 if x < 0 else 10

            oval(pupil - 9, -31, 18, 25, "#18181b")
            oval(pupil - 5, -29, 6, 7, "#ffffff")

        p.restore()

        # Надписи

        p.setPen(QColor("white"))

        p.setFont(
            QFont("Segoe UI", 13, QFont.Bold)
        )

        p.drawText(
            0, 12,
            410, 31,
            Qt.AlignCenter,
            APP_NAME
        )

        p.drawText(
            0, 177,
            410, 27,
            Qt.AlignCenter,
            "Ам Ням на связи"
        )

        # Полоса загрузки

        t = min(
            1,
            (time.monotonic() - self.start) / 0.9
        )

        p.fillRect(
            115, 214,
            180, 2,
            QColor("#343439")
        )

        p.fillRect(
            115,
            214,
            int(180 * (1 - (1 - t) ** 3)),
            2,
            QColor("#baff48")
        )

        p.setFont(
            QFont("Segoe UI", 9)
        )

        p.setPen(
            QColor("#a1a1ab")
        )

        p.drawText(
            0, 221,
            410, 23,
            Qt.AlignCenter,
            "Запуск редактора…"
            if t < 0.9
            else "Готово"
        )

        p.setFont(
            QFont("Consolas", 8)
        )

        p.setPen(
            QColor("#62626b")
        )

        p.drawText(
            310, 237,
            90, 18,
            Qt.AlignRight,
            f"Build {VERSION}"
        )


# ============================================================
# ПОДСВЕТКА СИНТАКСИСА
# ============================================================

class Syntax(QSyntaxHighlighter):
    tokens = re.compile(
        r'(?P<comment>//.*|^\s*;.*|^\s*#.*)|'
        r'(?P<string>"(?:\\.|[^"\\])*")|'
        r'(?P<keyword>\b(?:using|class|static|void|public|private|internal|struct|const|'
        r'int|byte|string|return|new|bool|long|unsigned|if|else|while|for|switch|case|'
        r'break|namespace|var|true|false|null|throw|try|catch|call|mov|push|pop|ret)\b)|'
        r'(?P<number>\b(?:0x[\da-fA-F]+|\d+)\b)|'
        r'(?P<func>\b\w+(?=\())'
    )

    colors = {
        "comment": "#737d82",
        "string": "#bbcb89",
        "keyword": "#9fafeb",
        "number": "#e7ad89",
        "func": "#d2b2e9"
    }

    enabled = True

    def highlightBlock(self, text):
        if len(text) > 2500 or not self.enabled:
            return

        for match in self.tokens.finditer(text):
            self.setFormat(
                match.start(),
                len(match[0]),
                QColor(
                    self.colors[match.lastgroup]
                )
            )


# ============================================================
# РЕДАКТОР КОДА
# ============================================================

class Editor(QPlainTextEdit):
    def __init__(self):
        super().__init__()

        self.setReadOnly(True)

        self.setLineWrapMode(
            QPlainTextEdit.NoWrap
        )

        self.setAcceptDrops(False)

        self.syntax = Syntax(
            self.document()
        )

        self.gutter = QWidget(self)

        self.gutter.paintEvent = self.numbers

        self.setViewportMargins(
            62, 8, 0, 0
        )

        self.updateRequest.connect(
            lambda *_: self.gutter.update()
        )

        self.cursorPositionChanged.connect(
            self.mark
        )

        self.setStyleSheet(
            "font:14px Consolas, monospace;"
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)

        self.gutter.setGeometry(
            0,
            8,
            55,
            self.viewport().height()
        )

    def numbers(self, event):
        p = QPainter(self.gutter)

        p.setFont(self.font())

        block = self.firstVisibleBlock()

        while block.isValid():
            y = int(
                self.blockBoundingGeometry(block)
                .translated(self.contentOffset())
                .top()
            )

            if y > self.height():
                break

            active = (
                block.blockNumber()
                == self.textCursor().blockNumber()
            )

            p.setPen(
                QColor(
                    "#c1c1c7"
                    if active
                    else "#60606c"
                )
            )

            p.drawText(
                0,
                y,
                50,
                self.fontMetrics().height(),
                Qt.AlignRight,
                str(block.blockNumber() + 1)
            )

            block = block.next()

    def mark(self):
        selection = QTextEdit.ExtraSelection()

        selection.cursor = self.textCursor()

        selection.cursor.clearSelection()

        selection.format.setBackground(
            QColor("#17171c")
        )

        selection.format.setProperty(
            QTextFormat.FullWidthSelection,
            True
        )

        self.setExtraSelections(
            [selection]
        )

        self.gutter.update()


# ============================================================
# ПЕРЕТАСКИВАНИЕ ОКНА
# ============================================================

class Title(QFrame):
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, event):
        self.window().maximize()


# ============================================================
# ГЛАВНОЕ ОКНО ПРОГРАММЫ
# ============================================================

class Window(QMainWindow):
    def __init__(self):
        super().__init__()

        self.cfg = QSettings(
            APP_NAME,
            "Studio"
        )

        self.job = None
        self.folder = None
        self.paths = []
        self.pending_close = False

        self.setWindowTitle(APP_NAME)

        self.setWindowFlags(
            Qt.Window
            | Qt.FramelessWindowHint
            | Qt.WindowMinMaxButtonsHint
        )

        self.setAcceptDrops(True)

        self.resize(1060, 620)

        self.setMinimumSize(780, 475)

        body = QWidget()

        self.setCentralWidget(body)

        layout = row(
            body,
            True,
            0,
            0
        )

        # Верхняя панель

        header = Title(objectName="bar")

        top = row(
            header,
            False,
            6
        )

        top.addSpacing(8)

        badge = QLabel()

        badge.setPixmap(
            QApplication.windowIcon().pixmap(
                24, 24
            )
        )

        top.addWidget(badge)

        logo = QLabel(
            APP_NAME,
            objectName="logo"
        )

        logo.setFixedWidth(130)

        top.addWidget(logo)

        top.addStretch()

        self.code_btn = button(
            top,
            "{ }",
            lambda: self.page(0),
            "nav",
            "Редактор"
        )

        self.settings_btn = button(
            top,
            "⚙",
            lambda: self.page(1),
            "nav",
            "Настройки"
        )

        for b in (
            self.code_btn,
            self.settings_btn
        ):
            b.setCheckable(True)

        top.addStretch()

        button(
            top,
            "−",
            self.showMinimized
        )

        button(
            top,
            "□",
            self.maximize
        )

        button(
            top,
            "×",
            self.close,
            "quit"
        )

        layout.addWidget(header)

        # Страницы

        self.pages = QStackedWidget()

        layout.addWidget(self.pages)

        main = QWidget()

        self.pages.addWidget(main)

        content = row(
            main,
            True,
            0,
            0
        )

        # Вкладки

        self.tabs = QTabBar()

        self.tabs.setExpanding(False)

        self.tabs.setUsesScrollButtons(True)

        self.tabs.setElideMode(Qt.ElideNone)

        self.tabs.setDrawBase(False)

        self.tabs.tabBarClicked.connect(
            lambda _: click()
        )

        self.tabs.currentChanged.connect(
            self.preview
        )

        content.addWidget(self.tabs)

        # Панель инструментов

        tools = QWidget()

        toolbar = row(
            tools,
            False,
            6,
            2
        )

        self.open_btn = button(
            toolbar,
            "＋  Открыть",
            self.pick,
            tip="Ctrl+O"
        )

        self.copy_btn = button(
            toolbar,
            "Копировать",
            self.copy
        )

        self.search_btn = button(
            toolbar,
            "Найти",
            self.search,
            tip="Ctrl+F"
        )

        self.folder_btn = button(
            toolbar,
            "Папка результата",
            self.open_folder
        )

        toolbar.addStretch()

        self.stop_btn = button(
            toolbar,
            "Остановить",
            self.cancel
        )

        self.stop_btn.hide()

        content.addWidget(tools)

        # Полоса загрузки

        self.progress = QProgressBar()

        self.progress.setFixedHeight(2)

        self.progress.setTextVisible(False)

        self.progress.setRange(0, 0)

        self.progress.hide()

        content.addWidget(self.progress)

        # Поиск

        self.query = QLineEdit(
            placeholderText=(
                "Поиск по коду   ·   "
                "Enter — далее, Esc — закрыть"
            )
        )

        self.query.returnPressed.connect(
            self.find_next
        )

        self.query.hide()

        content.addWidget(self.query)

        self.viewer = QStackedWidget()

        content.addWidget(
            self.viewer,
            1
        )

        # Начальный экран

        intro = QWidget()

        welcome = row(
            intro,
            True,
            20,
            12
        )

        welcome.addStretch()

        for text, style in [
            (
                "{  }",
                "font: bold 38px Consolas; color:#c7c9d5"
            ),
            (
                "Перетащите EXE или DLL",
                "font:600 20px 'Segoe UI'"
            ),
            (
                "C# для .NET   ·   C-псевдокод и ассемблер для машинного кода",
                "color:#91919b"
            )
        ]:
            label = QLabel(text)

            label.setStyleSheet(style)

            welcome.addWidget(
                label,
                0,
                Qt.AlignCenter
            )

        welcome.addSpacing(6)

        self.choose = button(
            welcome,
            "Выбрать файл",
            self.pick,
            "primary"
        )

        welcome.setAlignment(
            self.choose,
            Qt.AlignHCenter
        )

        welcome.addStretch()

        self.viewer.addWidget(intro)

        # Редактор

        self.editor = Editor()

        self.viewer.addWidget(self.editor)

        self.editor.cursorPositionChanged.connect(
            self.position
        )

        # Нижняя панель

        self.bottom = QLabel(
            "    ВЫВОД     /     Готов к работе",
            objectName="muted"
        )

        self.bottom.setTextFormat(
            Qt.PlainText
        )

        self.bottom.setMinimumWidth(0)

        self.bottom.setSizePolicy(
            QSizePolicy.Ignored,
            QSizePolicy.Fixed
        )

        self.bottom.setFixedHeight(30)

        self.bottom.setStyleSheet(
            "background:#111114;"
            "border-top:1px solid #202026;"
        )

        content.addWidget(self.bottom)

        self.coords = QLabel(
            "",
            objectName="muted"
        )

        self.statusBar().addPermanentWidget(
            self.coords
        )

        self.statusBar().showMessage(
            "  ●   Локальный анализ"
        )

        # Инициализация настроек

        self.settings()

        self.page(0)

        self.busy(False)

        # Горячие клавиши

        self.keys = []

        for key, action in [
            ("Ctrl+O", self.pick),
            ("Ctrl+F", self.search),
            ("Escape", self.escape),
            ("F3", self.find_next)
        ]:
            shortcut = QShortcut(
                QKeySequence(key),
                self
            )

            shortcut.activated.connect(
                action
            )

            self.keys.append(shortcut)

    # ========================================================
    # НАСТРОЙКИ
    # ========================================================

    def settings(self):
        pane = QWidget()

        self.pages.addWidget(pane)

        grid = row(
            pane,
            False,
            0,
            0
        )

        side = QFrame(objectName="side")

        side.setFixedWidth(206)

        nav = row(
            side,
            True,
            13,
            7
        )

        nav.addWidget(
            QLabel(
                " Настройки",
                objectName="heading"
            )
        )

        nav.addSpacing(10)

        forms = QStackedWidget()

        grid.addWidget(side)

        grid.addWidget(forms, 1)

        group = QButtonGroup(self)

        self.options = {}

        sections = [
            (
                "Общие",
                [
                    (
                        "sound",
                        "Звуки интерфейса",
                        "Короткий щелчок при нажатии",
                        True
                    ),
                    (
                        "motion",
                        "Плавные переходы",
                        "Анимации страниц, вкладок и переключателей",
                        True
                    ),
                    (
                        "splash",
                        "Заставка с Ам Нямом",
                        "Показывать при запуске",
                        True
                    ),
                    (
                        "top",
                        "Поверх окон",
                        "Закрепить окно над другими приложениями",
                        False
                    )
                ]
            ),

            (
                "Редактор",
                [
                    (
                        "syntax",
                        "Подсветка синтаксиса",
                        "Выделять ключевые слова и строки",
                        True
                    ),
                    (
                        "large",
                        "Крупный шрифт",
                        "Увеличить текст в редакторе",
                        False
                    )
                ]
            ),

            (
                "Разбор",
                [
                    (
                        "cache",
                        "Использовать кэш",
                        "Мгновенно открывать сохранённые результаты",
                        True
                    ),
                    (
                        "auto",
                        "Открывать папку",
                        "После успешного разбора",
                        False
                    )
                ]
            )
        ]

        for n, (title, items) in enumerate(sections):
            b = button(
                nav,
                title,
                lambda i=n: forms.setCurrentIndex(i)
            )

            b.setCheckable(True)

            b.setStyleSheet(
                "text-align:left;"
            )

            group.addButton(b)

            b.setChecked(n == 0)

            form = QWidget()

            forms.addWidget(form)

            area = row(
                form,
                True,
                30,
                18
            )

            area.addWidget(
                QLabel(
                    title,
                    objectName="heading"
                )
            )

            card = QFrame(objectName="card")

            box = row(
                card,
                True,
                12,
                12
            )

            for key, name, note, default in items:
                line = QHBoxLayout()

                labels = QVBoxLayout()

                labels.addWidget(
                    QLabel(name)
                )

                labels.addWidget(
                    QLabel(
                        note,
                        objectName="muted",
                        wordWrap=True
                    )
                )

                line.addLayout(
                    labels,
                    1
                )

                switch = Switch(
                    self.cfg.value(
                        key,
                        default,
                        type=bool
                    )
                )

                self.options[key] = switch

                switch.toggled.connect(
                    lambda v, k=key: self.setting(
                        k,
                        v
                    )
                )

                line.addWidget(switch)

                box.addLayout(line)

            area.addWidget(card)

            area.addStretch()

        nav.addStretch()

        version_label = QLabel(
            f"  {APP_NAME} v{VERSION}",
            objectName="muted"
        )

        nav.addWidget(version_label)

        button(
            nav,
            "←  В редактор",
            lambda: self.page(0)
        )

        for key in (
            "sound",
            "motion",
            "syntax",
            "large",
            "top"
        ):
            self.setting(
                key,
                self.enabled(key)
            )

    def enabled(self, key):
        return self.options[key].isChecked()

    def setting(self, key, value):
        global SOUND_ENABLED
        global ANIMATIONS_ENABLED

        self.cfg.setValue(
            key,
            value
        )

        if key == "sound":
            SOUND_ENABLED = value

        elif key == "motion":
            ANIMATIONS_ENABLED = value

        elif key == "top":
            visible = self.isVisible()

            self.setWindowFlag(
                Qt.WindowStaysOnTopHint,
                value
            )

            if visible:
                self.show()

        elif key == "large":
            size = 17 if value else 14

            self.editor.setStyleSheet(
                f"font:{size}px Consolas, monospace;"
            )

        elif key == "syntax":
            self.editor.syntax.enabled = value

            self.editor.syntax.rehighlight()

    # ========================================================
    # УПРАВЛЕНИЕ ОКНОМ
    # ========================================================

    def maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def page(self, index):
        changed = (
            self.pages.currentIndex()
            != index
        )

        self.pages.setCurrentIndex(index)

        self.code_btn.setChecked(
            index == 0
        )

        self.settings_btn.setChecked(
            index == 1
        )

        if changed:
            fade(self.pages, 210)

    def busy(self, state):
        self.open_btn.setEnabled(
            not state
        )

        self.choose.setEnabled(
            not state
        )

        self.stop_btn.setVisible(state)

        self.progress.setVisible(state)

        self.choose.setText(
            "Идёт разбор…"
            if state
            else "Выбрать файл"
        )

        for b in (
            self.copy_btn,
            self.search_btn,
            self.folder_btn
        ):
            b.setEnabled(
                bool(self.paths)
            )

    # ========================================================
    # ВЫБОР И ПЕРЕТАСКИВАНИЕ ФАЙЛОВ
    # ========================================================

    def pick(self):
        if self.job:
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Выберите программу",
            "",
            "Windows (*.exe *.dll)"
        )

        if path:
            self.start(Path(path))

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()

        if (
            not self.job
            and len(urls) == 1
            and urls[0].isLocalFile()
        ):
            path = Path(
                urls[0].toLocalFile()
            )

            if path.suffix.lower() in (
                ".exe",
                ".dll"
            ):
                event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()

        if len(urls) != 1:
            return

        self.start(
            Path(
                urls[0].toLocalFile()
            )
        )

        event.acceptProposedAction()

    # ========================================================
    # ЗАПУСК РАЗБОРА
    # ========================================================

    def start(self, path):
        if self.job:
            return

        self.page(0)

        self.busy(True)

        self.query.hide()

        self.started = time.perf_counter()

        self.statusBar().showMessage(
            "  ●   " + path.name
        )

        self.report(
            "Подготовка к разбору..."
        )

        self.job = Job(
            path,
            self.enabled("cache")
        )

        self.job.status.connect(
            self.report
        )

        self.job.ready.connect(
            self.done
        )

        self.job.error.connect(
            self.failed
        )

        self.job.finished.connect(
            self.finished
        )

        self.job.start()

    def report(self, text):
        self.bottom.setText(
            "    ВЫВОД     /     "
            + text.replace("\n", " ")[:115]
        )

    def cancel(self):
        if self.job:
            self.job.stop.set()

            self.report("Остановка…")

    def finished(self):
        self.job.deleteLater()

        self.job = None

        self.busy(False)

        if self.pending_close:
            self.close()

    def failed(self, text):
        self.report(text)

        if not self.job.stop.is_set():
            msg = QMessageBox(
                QMessageBox.Warning,
                APP_NAME,
                "",
                parent=self
            )

            msg.setTextFormat(
                Qt.PlainText
            )

            msg.setText(text)

            msg.exec()

    def done(self, folder, kind):
        self.folder = folder

        self.paths = sources(folder)

        self.tabs.blockSignals(True)

        while self.tabs.count():
            self.tabs.removeTab(0)

        for file in self.paths:
            title = (
                file.name
                .removeprefix("program_")
                .replace(
                    "program.globals.c",
                    "globals.c"
                )
            )

            tab = self.tabs.addTab(title)

            self.tabs.setTabToolTip(
                tab,
                file.name
            )

        self.tabs.setCurrentIndex(0)

        self.tabs.blockSignals(False)

        self.viewer.setCurrentIndex(1)

        self.preview(0)

        elapsed = (
            time.perf_counter()
            - self.started
        )

        self.report(
            f"{kind}    ·    "
            f"{elapsed:.2f} с    ·    "
            f"Файлов: {len(self.paths)}"
        )

        if self.enabled("auto"):
            self.open_folder()

    # ========================================================
    # ПРЕДВАРИТЕЛЬНЫЙ ПРОСМОТР
    # ========================================================

    def preview(self, index):
        if (
            index < 0
            or index >= len(self.paths)
        ):
            return

        try:
            with self.paths[index].open("rb") as f:
                data = f.read(
                    MAX_PREVIEW_SIZE + 1
                )

            text = data[:MAX_PREVIEW_SIZE].decode(
                "utf-8-sig",
                "replace"
            )

            if len(data) > MAX_PREVIEW_SIZE:
                text += (
                    "\n\n"
                    "[… Полный файл находится "
                    "в папке результата …]"
                )

            self.editor.setPlainText(text)

            self.editor.mark()

            self.position()

            fade(self.pages, 160)

        except OSError as error:
            self.editor.setPlainText(
                str(error)
            )

    def position(self):
        cursor = self.editor.textCursor()

        self.coords.setText(
            f"Стр. {cursor.blockNumber() + 1}"
            f"    Стлб. {cursor.columnNumber() + 1}"
            f"      UTF-8   "
        )

    def copy(self):
        cursor = self.editor.textCursor()

        if cursor.hasSelection():
            self.editor.copy()

        else:
            QApplication.clipboard().setText(
                self.editor.toPlainText()
            )

        self.report(
            "Скопировано в буфер обмена"
        )

    # ========================================================
    # ПОИСК ПО КОДУ
    # ========================================================

    def search(self):
        if self.paths:
            self.page(0)

            self.query.show()

            self.query.setFocus()

            self.query.selectAll()

    def find_next(self):
        query = self.query.text()

        if query and not self.editor.find(query):
            self.editor.moveCursor(
                QTextCursor.Start
            )

            if not self.editor.find(query):
                self.report(
                    "В предпросмотре совпадений нет"
                )

    def escape(self):
        if self.pages.currentIndex():
            self.page(0)

        elif self.query.isVisible():
            self.query.hide()

            self.editor.setFocus()

        else:
            self.cancel()

    def open_folder(self):
        if (
            self.folder
            and self.folder.exists()
        ):
            try:
                os.startfile(
                    str(self.folder)
                )

            except OSError as error:
                self.report(str(error))

    def closeEvent(self, event):
        if self.job:
            self.pending_close = True

            self.cancel()

            event.ignore()

        else:
            event.accept()


# ============================================================
# ЗАПУСК ПРОГРАММЫ
# ============================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)

    app.setApplicationName(APP_NAME)

    app.setApplicationVersion(VERSION)

    app.setStyle("Fusion")

    app.setStyleSheet(STYLE)

    icon = app_icon()

    app.setWindowIcon(icon)

    # Сборка через python main.py --build

    if (
        sys.argv[1:] == ["--build"]
        and not getattr(sys, "frozen", False)
    ):
        sys.exit(
            build(icon)
        )

    # Иконка в панели задач Windows

    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "razborCODE.Studio.2"
            )

        except Exception:
            pass

    win = Window()

    win.setWindowIcon(icon)

    def launch():
        win.show()

        animate_window(win)

        if len(sys.argv) == 2:
            win.start(
                Path(sys.argv[1]).absolute()
            )

    # Заставка при запуске

    if (
        win.enabled("splash")
        and len(sys.argv) == 1
    ):
        splash = Splash()

        splash.setWindowIcon(icon)

        splash.show()

        QTimer.singleShot(
            1000,
            launch
        )

        QTimer.singleShot(
            1010,
            splash.timer.stop
        )

        QTimer.singleShot(
            1010,
            splash.close
        )

    else:
        launch()

    sys.exit(app.exec())