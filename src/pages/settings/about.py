from importlib.metadata import version

from src.pages.settings.page import SettingsPage
from src.ui.settings.about import about_panel
from src.ui.widgets import Screen


def open_page(context, reload):
    lines = [
        f"My Drum Tutor {version('my-drum-tutor')}",
        "Practise drums with a computer keyboard or an electronic kit.",
        "The built-in pieces and the drum, click and instrument sounds were made for this app.",
        "Built with PySide6, NumPy, PortAudio, rtmidi, mido, FFmpeg (PyAV) and "
        "Signalsmith Stretch.",
        "Everything stays on this computer. The app never connects to the network.",
    ]
    return SettingsPage(Screen(about_panel(lines)), "About this app.")
