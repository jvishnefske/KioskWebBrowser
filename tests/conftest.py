"""Test doubles for the two browser toolkits.

qtwebwindow.py runs on the real PySide2 widgets (Qt's offscreen platform);
only QtWebEngine, whose Chromium can't start on a headless runner, is replaced
by a QWidget that records loads.

window.py needs PyGObject with GTK 3 and WebKit2GTK, which pip can't install
as a wheel, so ``gi`` is replaced by small fakes that record what the window
asks the toolkit to do and let the tests emit its signals.
"""
import os
import sys
import types

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide2.QtWidgets import QApplication, QWidget


class RecordingWebEngineView(QWidget):
    """QWebEngineView stand-in."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.loaded = []

    def load(self, url):
        self.loaded.append(url)


_web_engine = types.ModuleType("PySide2.QtWebEngineWidgets")
_web_engine.QWebEngineView = RecordingWebEngineView
sys.modules["PySide2.QtWebEngineWidgets"] = _web_engine


class FakeGObject:
    """Signal connection and emission like GObject."""

    def __init__(self):
        self.handlers = {}

    def connect(self, name, callback):
        self.handlers.setdefault(name, []).append(callback)

    def emit(self, name, *args):
        for callback in self.handlers.get(name, []):
            callback(self, *args)


class FakeSettings:
    """WebKit2.Settings: remembers every set_* call."""

    def __init__(self):
        self.values = {}

    def __getattr__(self, name):
        if not name.startswith("set_"):
            raise AttributeError(name)
        key = name[len("set_"):]
        return lambda value: self.values.__setitem__(key, value)


class FakeWebView(FakeGObject):
    def __init__(self):
        super().__init__()
        self.settings = FakeSettings()
        self.uri = None
        self.html = None
        self.focused = False
        self.zoom = None

    def load_uri(self, uri):
        self.uri = uri

    def load_html(self, html, base_uri):
        self.html = (html, base_uri)

    def grab_focus(self):
        self.focused = True

    def set_zoom_level(self, zoom):
        self.zoom = zoom

    def get_settings(self):
        return self.settings

    def set_settings(self, settings):
        self.settings = settings


class FakeWindow(FakeGObject):
    def __init__(self):
        super().__init__()
        self.state = {"children": [], "events": 0, "destroyed": False}

    def set_default_size(self, width, height):
        self.state["size"] = (width, height)

    def set_title(self, title):
        self.state["title"] = title

    def set_position(self, position):
        self.state["position"] = position

    def add_events(self, mask):
        self.state["events"] |= mask

    def add(self, child):
        self.state["children"].append(child)

    def show_all(self):
        self.state["shown"] = True

    def fullscreen(self):
        self.state["fullscreen"] = True

    def destroy(self):
        self.state["destroyed"] = True
        self.emit("destroy")


class FakeGtk(types.ModuleType):
    Window = FakeWindow
    WindowPosition = types.SimpleNamespace(CENTER="center")

    def __init__(self):
        super().__init__("Gtk")
        self.main_calls = 0
        self.quit_calls = 0

    def main(self):
        self.main_calls += 1

    def main_quit(self, *args):
        self.quit_calls += 1


def _install_fake_gi():
    gi = types.ModuleType("gi")
    gi.required = {}
    gi.require_version = gi.required.__setitem__
    repository = types.ModuleType("gi.repository")
    repository.Gtk = FakeGtk()
    repository.Gdk = types.SimpleNamespace(
        EventMask=types.SimpleNamespace(KEY_PRESS_MASK=1 << 10),
        KEY_Escape=0xFF1B,
    )
    repository.WebKit2 = types.SimpleNamespace(WebView=FakeWebView)
    gi.repository = repository
    sys.modules["gi"] = gi
    sys.modules["gi.repository"] = repository


_install_fake_gi()


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])
