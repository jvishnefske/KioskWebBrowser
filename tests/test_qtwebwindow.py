"""Tests for the Qt kiosk (qtwebwindow.py) on real PySide2 widgets."""
import logging
import signal

import pytest
from PySide2.QtCore import QEvent, Qt, QUrl
from PySide2.QtGui import QKeyEvent

import qtwebwindow


@pytest.fixture
def kiosk(qapp, monkeypatch):
    handlers = {}
    monkeypatch.setattr(qtwebwindow.signal, "signal", handlers.__setitem__)
    view = qtwebwindow.MyQtKiosk()
    view.sigint_handlers = handlers
    yield view
    view.close()
    view.deleteLater()
    qapp.processEvents()


def _key(key):
    return QKeyEvent(QEvent.KeyPress, key, Qt.NoModifier)


def test_window_shows_the_web_view(kiosk):
    assert kiosk.isVisible()
    assert kiosk.centralWidget() is kiosk.webview


def test_load_passes_a_qurl_to_the_view(kiosk):
    kiosk.load("https://example.com/page")
    assert kiosk.webview.loaded == [QUrl("https://example.com/page")]


def test_escape_closes_the_window(kiosk):
    kiosk.keyPressEvent(_key(Qt.Key_A))
    assert kiosk.isVisible()
    kiosk.keyPressEvent(_key(Qt.Key_Escape))
    assert not kiosk.isVisible()


def test_sigint_closes_the_window(kiosk):
    kiosk.sigint_handlers[signal.SIGINT](signal.SIGINT, None)
    assert not kiosk.isVisible()


def test_load_finished_is_logged(kiosk, caplog):
    with caplog.at_level(logging.INFO):
        kiosk.on_load_finished(True)
    assert caplog.messages == ["on_load_finished"]


class FakeApp:
    instances = []

    def __init__(self, argv):
        self.argv = argv
        self.quit_on_last = None
        FakeApp.instances.append(self)

    def setQuitOnLastWindowClosed(self, value):
        self.quit_on_last = value

    def exec_(self):
        return 4


@pytest.fixture
def run_main(qapp, monkeypatch):
    views = []

    load = qtwebwindow.MyQtKiosk.load

    def recording_load(self, url):
        views.append(self)
        load(self, url)

    monkeypatch.setattr(qtwebwindow, "QApplication", FakeApp)
    monkeypatch.setattr(qtwebwindow.MyQtKiosk, "load", recording_load)
    monkeypatch.setattr(qtwebwindow.signal, "signal", lambda *args: None)
    levels = []
    monkeypatch.setattr(qtwebwindow.logging, "basicConfig", lambda level: levels.append(level))
    FakeApp.instances.clear()

    def run(argv):
        with pytest.raises(SystemExit) as exc:
            qtwebwindow.main(argv)
        assert exc.value.code == 4
        assert FakeApp.instances[-1].quit_on_last is True
        view = views[-1]
        url = view.webview.loaded[-1].toString()
        view.close()
        return url, levels[-1]

    return run


def test_main_loads_the_given_url(run_main):
    assert run_main(["--url", "https://example.com"]) == ("https://example.com", logging.INFO)


def test_main_adds_https_to_a_host_name(run_main):
    assert run_main(["--url", "example.com", "--debug"]) == ("https://example.com", logging.DEBUG)


def test_main_defaults_to_kiosk_html_in_the_working_directory(run_main, tmp_path, monkeypatch):
    (tmp_path / "kiosk.html").write_text("<html></html>")
    monkeypatch.chdir(tmp_path)
    url, _level = run_main([])
    assert url == f"file://{tmp_path.absolute()}/kiosk.html"
