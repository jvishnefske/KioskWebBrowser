"""Command-line URL handling shared by the GTK (window.py) and Qt (qtwebwindow.py) kiosks."""
import pathlib
from urllib.parse import urlparse


def normalize_url(url):
    """Turn a URL given on the command line into one a browser can load.

    - ``None`` or an empty string gives ``None`` (no URL).
    - A URL that already has a scheme (``https:``, ``file:`` ...) is returned unchanged.
    - A path to an existing file becomes a ``file://`` URL with its absolute path.
    - Anything else is taken as a host name and gets ``https://`` prepended.
    """
    if not url:
        return None
    if urlparse(url).scheme:
        return url
    path = pathlib.Path(url)
    if path.is_file():
        return f"file://{path.absolute()}"
    return "https://" + url
