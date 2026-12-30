import sys

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QLineEdit,
    QPlainTextEdit,
)

from src.inputs.mapping import BINDABLE
from src.inputs.model import InputPort, InputStatus, Press
from src.outcome import Outcome

FIELDS = (QLineEdit, QPlainTextEdit, QAbstractSpinBox, QComboBox)
MODIFIERS = (
    Qt.KeyboardModifier.ControlModifier
    | Qt.KeyboardModifier.AltModifier
    | Qt.KeyboardModifier.MetaModifier
)


def key_name(event):
    return QKeySequence(event.key()).toString()


def typing():
    widget = QApplication.focusWidget()
    if isinstance(widget, QComboBox):
        return widget.isEditable()
    return isinstance(widget, FIELDS)


def connect(input_request, on_press):
    now = input_request.now
    offset = None
    last_moment = None
    listener = QObject()

    def stamp(event):
        nonlocal offset
        timestamp = event.timestamp() / 1000
        if sys.platform == "win32" or not timestamp:
            return now()
        delay = now() - timestamp
        offset = delay if offset is None else min(offset, delay)
        return timestamp + offset

    def event_filter(watched, event):
        nonlocal last_moment
        if event.type() not in (QEvent.Type.KeyPress, QEvent.Type.ShortcutOverride):
            return False
        name = key_name(event)
        if name not in BINDABLE or event.modifiers() & MODIFIERS or typing():
            return False
        if event.type() == QEvent.Type.ShortcutOverride:
            return False
        if not event.isAutoRepeat():
            last_moment = stamp(event)
            on_press(Press("keyboard", name, None, last_moment))
        event.accept()
        return True

    listener.eventFilter = event_filter
    QApplication.instance().installEventFilter(listener)

    def close():
        QApplication.instance().removeEventFilter(listener)

    def status():
        return InputStatus("Computer keyboard", True, last_moment)

    return Outcome(InputPort(status, lambda: Outcome(False), close))
