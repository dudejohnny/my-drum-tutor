from dataclasses import make_dataclass
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

ConfirmRequest = make_dataclass(
    "ConfirmRequest", ["parent", "title", "text", "action"], frozen=True, slots=True
)
PathRequest = make_dataclass(
    "PathRequest", ["parent", "title", "pattern", "name"], frozen=True, slots=True
)
TextRequest = make_dataclass(
    "TextRequest", ["parent", "title", "label", "value"], frozen=True, slots=True
)


def confirm(confirm_request):
    box = QMessageBox(confirm_request.parent)
    box.setWindowTitle(confirm_request.title)
    box.setText(confirm_request.title)
    box.setInformativeText(confirm_request.text)
    yes = box.addButton(confirm_request.action, QMessageBox.ButtonRole.DestructiveRole)
    box.setDefaultButton(box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole))
    box.exec()
    return box.clickedButton() is yes


def ask_open_path(path_request):
    path, _ = QFileDialog.getOpenFileName(
        path_request.parent, path_request.title, path_request.name, path_request.pattern
    )
    return Path(path) if path else None


def ask_save_path(path_request):
    path, _ = QFileDialog.getSaveFileName(
        path_request.parent, path_request.title, path_request.name, path_request.pattern
    )
    return Path(path) if path else None


def ask_folder(path_request):
    path = QFileDialog.getExistingDirectory(path_request.parent, path_request.title)
    return Path(path) if path else None


def ask_text(text_request):
    text, accepted = QInputDialog.getText(
        text_request.parent,
        text_request.title,
        text_request.label,
        text=text_request.value,
    )
    return text.strip() if accepted and text.strip() else None


def inform(confirm_request):
    box = QMessageBox(confirm_request.parent)
    box.setWindowTitle(confirm_request.title)
    box.setText(confirm_request.title)
    box.setInformativeText(confirm_request.text)
    box.addButton(confirm_request.action, QMessageBox.ButtonRole.AcceptRole)
    box.exec()
