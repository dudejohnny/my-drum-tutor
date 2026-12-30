from PySide6.QtWidgets import QApplication, QSpinBox

from src.context import PracticeRoute, Route
from tests.support.play import load_chart, play_notes, shows


def visible_spins(harness):
    QApplication.processEvents()
    spins = harness.screen().widget.findChildren(QSpinBox)
    return [spin for spin in spins if spin.isVisible()]


def trainer_shows(harness, text):
    return lambda: shows(harness, text)


def test_the_trainer_steps_up_on_success_and_stays_on_failure(harness):
    harness.context.go(Route("trainer", PracticeRoute("beat01")))
    visible_spins(harness)[0].setValue(70)
    assert [spin.value() for spin in visible_spins(harness)] == [70, 80, 4]
    visible_spins(harness)[1].setValue(150)
    visible_spins(harness)[0].setValue(140)
    visible_spins(harness)[2].setValue(10)
    harness.press("1")
    harness.press("Start trainer")
    chart = load_chart(harness, "beat01")
    assert shows(harness, "step 1 of 2")
    play_notes(
        harness, chart, bpm=140, offset=None, until=trainer_shows(harness, "last pass 0%")
    )
    assert shows(harness, "step 1 of 2")
    play_notes(harness, chart, bpm=140, offset=0.0, until=trainer_shows(harness, "step 2 of 2"))
    play_notes(
        harness, chart, bpm=150, offset=0.0, until=trainer_shows(harness, "TRAINER COMPLETE")
    )
