from PySide6.QtWidgets import QApplication, QComboBox, QSlider

from src.context import Route
from src.store import settings, users
from tests.support.play import shows


def open_settings(harness, name):
    harness.context.go(Route("settings", name))


def find(harness, kind, name):
    QApplication.processEvents()
    return harness.screen().widget.findChild(kind, name)


def test_volumes_kit_and_click_apply_and_are_kept(harness):
    open_settings(harness, "audio")
    find(harness, QSlider, "click").setValue(30)
    harness.press("Electronic")
    harness.press("Beep")
    harness.press("Test")
    kept = settings.load_audio(harness.context.profile.database)
    assert (kept.buses.click, kept.kit, kept.click) == (0.3, "electronic", "beep")
    harness.press("Reset to defaults")
    kept = settings.load_audio(harness.context.profile.database)
    assert (kept.buses.click, kept.kit, kept.click) == (0.7, "acoustic", "wood")


def test_output_can_be_chosen(harness):
    open_settings(harness, "audio")
    picker = harness.screen().widget.findChildren(QComboBox)[0]
    picker.setCurrentIndex(picker.count() - 1)
    picker.activated.emit(picker.count() - 1)
    assert harness.context.profile.audio().output == picker.currentData()


def preferences(harness):
    profile = harness.context.profile
    return users.load_preferences(profile.database, profile.user())


def test_display_changes_apply_at_once_and_reset(harness):
    open_settings(harness, "display")
    harness.press("Light")
    harness.press("Heads only")
    harness.press("6")
    find(harness, QSlider, "interface_scale").setValue(150)
    assert preferences(harness).theme == "light"
    assert preferences(harness).notation_style == "heads"
    assert preferences(harness).bars_per_line == 6
    assert preferences(harness).interface_scale == 150
    assert "font-size: 20px" in QApplication.instance().styleSheet()
    harness.press("1280")
    assert harness.context.shell.window.width() == 1280
    harness.press("Reset to defaults")
    assert preferences(harness).theme == "dark"
    assert preferences(harness).interface_scale == 100


def test_shortcuts_and_about_are_listed(harness):
    open_settings(harness, "shortcuts")
    assert shows(harness, "Speed trainer")
    open_settings(harness, "about")
    assert shows(harness, "never connects to the network")
