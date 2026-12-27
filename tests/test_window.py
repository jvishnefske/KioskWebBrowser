"""Tests for the GTK/WebKit2 kiosk (window.py) against recording toolkit fakes."""
import logging
import signal
import types

import pytest
from gi.repository import Gdk, Gtk

import gi
import window


@pytest.fixture
def browser(monkeypatch):
    # Keep the test process's own SIGINT handler.
    monkeypatch.setattr(window.signal, "signal", _record_signal)
    _record_signal.handlers.clear()
    return window.FullScreenBrowser(url="https://example.com", closeKey=Gdk.KEY_Escape)


def _record_signal(signum, handler):
    _record_signal.handlers[signum] = handler


_record_signal.handlers = {}


def test_requires_gtk3_and_webkit2():
    assert gi.required == {"Gdk": "3.0", "WebKit2": "4.0", "Gtk": "3.0"}


def test_window_is_a_centred_fullscreen_browser(browser):
    assert browser.state["title"] == "Fullscreen Browser"
    assert browser.state["size"] == (800, 600)
    assert browser.state["position"] == Gtk.WindowPosition.CENTER
    assert browser.state["shown"]
    assert browser.state["fullscreen"]
    assert browser.state["children"] == [browser.webkit]
    assert browser.state["events"] & Gdk.EventMask.KEY_PRESS_MASK
    assert browser.webkit.focused
    assert browser.webkit.zoom == 1.0


def test_url_is_loaded(browser):
    assert browser.webkit.uri == "https://example.com"
    assert browser.webkit.html is None


def test_without_url_a_hello_page_is_shown(monkeypatch):
    monkeypatch.setattr(window.signal, "signal", _record_signal)
    browser = window.FullScreenBrowser()
    assert browser.webkit.uri is None
    html, base = browser.webkit.html
    assert "<title>Hello World</title>" in html
    assert base == "file:///"


@pytest.mark.parametrize("developer", [False, True])
def test_webkit_settings(monkeypatch, developer):
    monkeypatch.setattr(window.signal, "signal", _record_signal)
    values = window.FullScreenBrowser(isDeveloper=developer).webkit.settings.values
    assert values["enable_developer_extras"] is developer
    assert values["enable_javascript"] is True
    assert values["enable_java"] is False
    assert values["enable_page_cache"] is False
    assert values["enable_fullscreen"] is True
    assert values["enable_webgl"] is True


def test_destroying_the_window_quits_gtk(browser):
    before = Gtk.quit_calls
    browser.close()
    assert browser.state["destroyed"]
    assert Gtk.quit_calls == before + 1


def test_close_key_destroys_the_window_once(browser):
    assert len(browser.handlers["key-press-event"]) == 1
    browser.emit("key-press-event", types.SimpleNamespace(keyval=ord("a")))
    assert not browser.state["destroyed"]
    before = Gtk.quit_calls
    browser.emit("key-press-event", types.SimpleNamespace(keyval=Gdk.KEY_Escape))
    assert browser.state["destroyed"]
    assert Gtk.quit_calls == before + 1


def test_no_close_key_means_keys_never_close(monkeypatch):
    monkeypatch.setattr(window.signal, "signal", _record_signal)
    browser = window.FullScreenBrowser()
    browser.emit("key-press-event", types.SimpleNamespace(keyval=Gdk.KEY_Escape))
    assert not browser.state["destroyed"]


def test_sigint_closes_the_window(browser):
    handler = _record_signal.handlers[signal.SIGINT]
    handler(signal.SIGINT, None)
    assert browser.state["destroyed"]


WINDOW_EVENTS = {
    "button-press-event": ("on_button_press", (object(),)),
    "realize": ("on_realize", ()),
    "unrealize": ("on_unrealize", ()),
}

WEBVIEW_EVENTS = {
    "load-changed": ("on_load_changed", (1,)),
    "load-failed": ("on_load_failed", (1, "https://x", "error")),
    "resource-load-started": ("on_resource_load_started", ("res", "req")),
    "create": ("on_create", ()),
    "context-menu": ("on_context_menu", ("menu", "event", "hit")),
    "notify::title": ("on_title_changed", ("title",)),
    "notify::uri": ("on_uri_changed", ("uri",)),
    "notify::estimated-load-progress": ("on_estimated_load_progress_changed", (0.5,)),
}


@pytest.mark.parametrize("name", sorted(WINDOW_EVENTS))
def test_window_events_are_logged(browser, caplog, name):
    method, args = WINDOW_EVENTS[name]
    with caplog.at_level(logging.INFO):
        browser.emit(name, *args)
    assert caplog.messages == [method]


@pytest.mark.parametrize("name", sorted(WEBVIEW_EVENTS))
def test_webview_events_are_logged(browser, caplog, name):
    method, args = WEBVIEW_EVENTS[name]
    with caplog.at_level(logging.INFO):
        browser.webkit.emit(name, *args)
    assert caplog.messages == [method]


@pytest.mark.parametrize(
    "method, args",
    [
        ("on_resource_load_finished", ("res", "req")),
        ("on_resource_load_failed", ("res", "req", "error")),
        ("on_resource_response_received", ("res", "response")),
    ],
)
def test_resource_callbacks_log(browser, caplog, method, args):
    with caplog.at_level(logging.INFO):
        getattr(browser, method)(browser.webkit, *args)
    assert caplog.messages == [method]


@pytest.fixture
def created(monkeypatch):
    made = []

    def fake_browser(**kwargs):
        made.append(kwargs)
        return kwargs

    monkeypatch.setattr(window, "FullScreenBrowser", fake_browser)
    return made


def test_main_opens_the_url_and_runs_gtk(created):
    before = Gtk.main_calls
    window.main(["--url", "example.com"])
    assert created == [
        {"url": "https://example.com", "isDeveloper": False, "closeKey": Gdk.KEY_Escape}
    ]
    assert Gtk.main_calls == before + 1


def test_main_turns_a_local_file_into_a_file_url(created, tmp_path):
    page = tmp_path / "page.html"
    page.write_text("<html></html>")
    window.main(["--url", str(page), "--developer"])
    assert created[0]["url"] == f"file://{page.absolute()}"
    assert created[0]["isDeveloper"] is True


def test_main_without_url_shows_the_default_page(created):
    window.main([])
    assert created[0]["url"] is None
