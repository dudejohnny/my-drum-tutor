import os
from pathlib import Path
from tempfile import mkdtemp

import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["MY_DRUM_TUTOR_HOME"] = mkdtemp(prefix="my-drum-tutor-tests-")


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = Path(tmp_path, "home")
    monkeypatch.setenv("MY_DRUM_TUTOR_HOME", str(folder))
    return folder


@pytest.fixture(scope="session")
def qt_application():
    from src.app import application

    return application()
