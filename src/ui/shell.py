from dataclasses import make_dataclass
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QVBoxLayout, QWidget

from src.inputs.mapping import SHORTCUTS
from src.ui.widgets import label

ShellSetup = make_dataclass(
    "ShellSetup",
    ["on_tick", "on_drop", "on_close", "on_action", "on_resize"],
    frozen=True,
    slots=True,
)
Shell = make_dataclass(
    "Shell",
    ["window", "show_screen", "screen", "toast", "start", "toggle_full_screen", "perform"],
    frozen=True,
    slots=True,
)
Tick = make_dataclass("Tick", ["strokes", "elapsed"], frozen=True, slots=True)

FRAME_MILLISECONDS = 7
TOAST_MILLISECONDS = 4000
RESIZE_MILLISECONDS = 100
DROPPABLE = {".mid", ".midi", ".drumsong"}


def dropped_paths(event):
    paths = [Path(url.toLocalFile()) for url in event.mimeData().urls()]
    return [path for path in paths if path.suffix.lower() in DROPPABLE]


def make_shell(shell_setup):
    window = QWidget()
    window.setWindowTitle("My Drum Tutor")
    window.setAcceptDrops(True)
    window.setMinimumSize(960, 600)
    layout = QVBoxLayout(window)
    layout.setContentsMargins(0, 0, 0, 0)
    toast_label = label("", role="toast")
    toast_label.setParent(window)
    toast_label.hide()
    toast_timer = QTimer(window)
    toast_timer.setSingleShot(True)
    toast_timer.timeout.connect(toast_label.hide)
    resize_timer = QTimer(window)
    resize_timer.setSingleShot(True)
    resize_timer.setInterval(RESIZE_MILLISECONDS)
    resize_timer.timeout.connect(shell_setup.on_resize)
    frame_timer = QTimer(window)
    frame_timer.setTimerType(Qt.TimerType.PreciseTimer)
    frame_timer.setInterval(FRAME_MILLISECONDS)
    elapsed = QElapsedTimer()
    current = None

    def show_screen(screen):
        nonlocal current
        if current:
            if current.close:
                current.close()
            layout.removeWidget(current.widget)
            current.widget.setParent(None)
            current.widget.deleteLater()
        current = screen
        layout.addWidget(screen.widget)
        screen.widget.show()
        toast_label.raise_()

    def toast(text):
        toast_label.setText(text)
        toast_label.adjustSize()
        x = max(0, (window.width() - toast_label.width()) // 2)
        toast_label.move(x, max(0, window.height() - toast_label.height() - 24))
        toast_label.show()
        toast_label.raise_()
        toast_timer.start(TOAST_MILLISECONDS)

    def tick():
        shell_setup.on_tick(elapsed.restart() / 1000)

    def start():
        elapsed.start()
        frame_timer.start()

    def toggle_full_screen():
        window.showNormal() if window.isFullScreen() else window.showFullScreen()

    def perform(action):
        screen_actions = current.actions if current and current.actions else {}
        if action in screen_actions:
            screen_actions[action]()
        else:
            shell_setup.on_action(action)

    for shortcut in SHORTCUTS:
        made = QShortcut(QKeySequence(shortcut.keys), window)
        made.setAutoRepeat(shortcut.action.startswith("tempo"))
        name = shortcut.action.removesuffix("_2")
        made.activated.connect(lambda name=name: perform(name))
    enter = QShortcut(QKeySequence("Enter"), window)
    enter.activated.connect(lambda: perform("enter"))

    listener = QObject(window)

    def event_filter(watched, event):
        if event.type() == QEvent.Type.DragEnter and dropped_paths(event):
            event.acceptProposedAction()
            return True
        if event.type() == QEvent.Type.Drop and dropped_paths(event):
            event.acceptProposedAction()
            shell_setup.on_drop(dropped_paths(event))
            return True
        if event.type() == QEvent.Type.Resize:
            resize_timer.start()
        if event.type() == QEvent.Type.Close:
            frame_timer.stop()
            resize_timer.stop()
            shell_setup.on_close()
        return False

    listener.eventFilter = event_filter
    window.installEventFilter(listener)
    frame_timer.timeout.connect(tick)
    return Shell(
        window, show_screen, lambda: current, toast, start, toggle_full_screen, perform
    )
