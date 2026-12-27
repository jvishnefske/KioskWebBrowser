"""Tests for urls.normalize_url, the URL handling both kiosk browsers use."""

from urllib.parse import urlparse

from urls import normalize_url


class TestUrlNormalization:
    """Test URL normalization logic."""

    def test_url_with_http_scheme_unchanged(self):
        """URLs with http scheme should be returned unchanged."""
        url = "http://example.com"
        result = normalize_url(url)
        assert result == url

    def test_url_with_https_scheme_unchanged(self):
        """URLs with https scheme should be returned unchanged."""
        url = "https://example.com"
        result = normalize_url(url)
        assert result == url

    def test_url_without_scheme_gets_https_prefix(self):
        """URLs without scheme should get https:// prepended."""
        url = "example.com"
        result = normalize_url(url)
        assert result == "https://example.com"

    def test_none_url_returns_none(self):
        """None URL should return None."""
        result = normalize_url(None)
        assert result is None

    def test_empty_url_returns_none(self):
        """Empty URL should return None."""
        result = normalize_url("")
        assert result is None

    def test_file_scheme_unchanged(self):
        """URLs with file scheme should be returned unchanged."""
        url = "file:///path/to/file.html"
        result = normalize_url(url)
        assert result == url

    def test_local_file_gets_file_scheme(self, tmp_path):
        """Existing local files should get file:// scheme."""
        test_file = tmp_path / "test.html"
        test_file.write_text("<html></html>")

        result = normalize_url(str(test_file))
        assert result == f"file://{test_file.absolute()}"

    def test_relative_file_is_made_absolute(self, tmp_path, monkeypatch):
        """A file named relative to the working directory gets its absolute path."""
        (tmp_path / "kiosk.html").write_text("<html></html>")
        monkeypatch.chdir(tmp_path)
        assert normalize_url("kiosk.html") == f"file://{tmp_path.absolute()}/kiosk.html"

    def test_missing_file_is_treated_as_a_host(self, tmp_path, monkeypatch):
        """A name that is not an existing file is taken as a host name."""
        monkeypatch.chdir(tmp_path)
        assert normalize_url("kiosk.html") == "https://kiosk.html"


class TestUrlParsing:
    """Test URL parsing behavior from standard library."""

    def test_parse_http_url(self):
        """HTTP URLs should parse correctly."""
        parsed = urlparse("http://example.com/path")
        assert parsed.scheme == "http"
        assert parsed.netloc == "example.com"
        assert parsed.path == "/path"

    def test_parse_file_url(self):
        """File URLs should parse correctly."""
        parsed = urlparse("file:///home/user/file.html")
        assert parsed.scheme == "file"
        assert parsed.path == "/home/user/file.html"

    def test_parse_url_without_scheme(self):
        """URLs without scheme should have empty scheme."""
        parsed = urlparse("example.com")
        assert parsed.scheme == ""
