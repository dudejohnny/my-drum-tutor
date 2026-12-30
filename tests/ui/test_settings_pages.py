import pytest
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QSlider

from src.context import PracticeRoute, Route
from src.store import settings, users
from src.ui.scale import ScaleRequest, WindowSize, current_scale, scale_for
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
    assert current_scale().interface == pytest.approx(1.5 * 900 / 1280)
    assert "font-size: 14px" in QApplication.instance().styleSheet()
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


@pytest.mark.parametrize(
    ("size", "percent", "window", "interface"),
    [
        (WindowSize(1920, 1280), 100, 1.0, 1.0),
        (WindowSize(1920, 1280), 150, 1.0, 1.5),
        (WindowSize(2880, 1920), 100, 1.5, 1.5),
        (WindowSize(1440, 960), 200, 0.75, 1.5),
        (WindowSize(1920, 960), 100, 0.75, 0.75),
        (WindowSize(960, 640), 100, 0.5, 8 / 13),
    ],
)
def test_the_window_size_and_the_setting_multiply(size, percent, window, interface):
    scale = scale_for(ScaleRequest(size, percent))
    assert (scale.window, scale.interface) == (window, interface)


def test_resizing_rescales_the_open_screen_in_place(harness):
    harness.context.go(Route("practice", PracticeRoute("beat01")))
    screen = harness.screen()
    for size in [WindowSize(1280, 800), WindowSize(1920, 1280)]:
        harness.context.shell.window.resize(size.width, size.height)
        wanted = scale_for(ScaleRequest(size, 100))
        QTest.qWait(300)
        assert current_scale() == wanted
        margins = screen.widget.layout().itemAt(1).layout().contentsMargins()
        assert margins.left() == round(14 * wanted.interface)
    assert harness.screen() is screen
