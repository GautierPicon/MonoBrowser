import base64
import tomllib
from pathlib import Path
from urllib.parse import quote

import pytest
from PyQt6.QtCore import QUrl

from monobrowser import utils
from monobrowser.utils import (
    build_url,
    get_version,
    input_intent,
    internal_url_action,
    is_external_url,
    is_likely_url,
    resolve_address_text,
)


@pytest.mark.parametrize(
    "text",
    [
        "https://example.com",
        "http://example.com/path?q=1",
        "google.com",
        "example.com/search?q=x",
        "localhost:8000",
        "127.0.0.1:5000",
        "192.168.1.1",
        "about:version",
        "ftp://files.example.com",
    ],
)
def test_is_likely_url_true(text: str) -> None:
    assert is_likely_url(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "bonjour le monde",
        "quelle heure est-il",
        "chat mignon",
    ],
)
def test_is_likely_url_false(text: str) -> None:
    assert is_likely_url(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "https://example.com",
        "example.com",
        "github.com/foo/bar",
        "localhost:8000",
        "127.0.0.1:5000",
        "about:version",
        "mailto:foo@bar",
        "ftp://files.example.com",
    ],
)
def test_input_intent_url(text: str) -> None:
    assert input_intent(text) == "url"


@pytest.mark.parametrize(
    "text",
    ["git", "git hub", "chat mignon", "git.commit", "github", "hello.invalidtld"],
)
def test_input_intent_query(text: str) -> None:
    assert input_intent(text) == "query"


def test_input_intent_uses_known_hosts() -> None:
    assert input_intent("myhost", {"myhost"}) == "url"
    assert input_intent("sub.myhost", {"myhost"}) == "url"
    assert input_intent("myhost", set()) == "query"


def test_build_url_adds_https() -> None:
    url = build_url("example.com")
    assert isinstance(url, QUrl)
    assert url.toString() == "https://example.com"


def test_build_url_keeps_scheme() -> None:
    assert build_url("http://example.com").toString() == "http://example.com"


def test_build_url_keeps_chrome_scheme() -> None:
    assert build_url("chrome://settings").toString() == "chrome://settings"


@pytest.mark.parametrize(
    "text",
    [
        "mailto:foo@bar",
        "MAILTO:foo@bar?subject=Hi",
        "magnet:?xt=urn:btih:abc",
        "webcal://example.com/cal.ics",
        "slack://channel?id=C1",
        "tel:+33123456789",
        "ftp://files.example.com",
    ],
)
def test_is_external_url_true(text: str) -> None:
    assert is_external_url(text) is True
    assert is_likely_url(text) is True


@pytest.mark.parametrize(
    "text",
    [
        "https://example.com",
        "file:///Users/me/a.html",
        "about:settings",
        "chrome://settings",
        "javascript:alert(1)",
        "data:text/html,hi",
    ],
)
def test_is_external_url_false(text: str) -> None:
    assert is_external_url(text) is False


def test_ftp_removed_from_known_schemes() -> None:
    assert "ftp://" not in utils.KNOWN_SCHEMES


def test_build_url_preserves_external_scheme() -> None:
    assert build_url("mailto:foo@bar").toString() == "mailto:foo@bar"
    assert build_url("magnet:?xt=urn:btih:abc").toString() == "magnet:?xt=urn:btih:abc"


def test_resolve_address_text_external_scheme() -> None:
    assert resolve_address_text("mailto:foo@bar") == "mailto:foo@bar"
    assert resolve_address_text("ftp://files.example.com") == "ftp://files.example.com"


def test_get_version_matches_pyproject() -> None:
    utils.get_version.cache_clear()
    data = tomllib.loads(utils.TOML_PATH.read_text())
    assert get_version() == data["project"]["version"]


def test_get_version_fallback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(utils, "TOML_PATH", tmp_path / "missing.toml")
    utils.get_version.cache_clear()
    assert get_version() == "0.0.0"
    utils.get_version.cache_clear()


def test_resolve_address_text_url() -> None:
    assert resolve_address_text("example.com") == "https://example.com"
    assert resolve_address_text("http://example.com/a") == "http://example.com/a"


def test_resolve_address_text_search() -> None:
    assert (
        resolve_address_text("chat mignon") == "https://duckduckgo.com/?q=chat%20mignon"
    )
    assert resolve_address_text("chat mignon", "google").startswith(
        "https://www.google.com/search?q="
    )


def test_resolve_address_text_unknown_engine_falls_back() -> None:
    assert resolve_address_text("hello world", "nope").startswith(
        "https://duckduckgo.com/"
    )


def test_internal_url_action_set_search() -> None:
    assert internal_url_action("https://monobrowser.internal/set-search?google") == (
        "set-search",
        "google",
    )
    assert internal_url_action("https://monobrowser.internal/set-search?nope") == (
        "",
        "",
    )


def test_internal_url_action_search() -> None:
    assert internal_url_action(
        "https://monobrowser.internal/search?q=hello%20world"
    ) == ("search", "hello world")


def test_internal_url_action_other() -> None:
    assert internal_url_action("https://example.com/") == ("", "")


def test_internal_url_action_retry() -> None:
    target = "https://example.com/?a=b&c=d"
    encoded = quote(target, safe="")
    assert internal_url_action(f"https://monobrowser.internal/retry?url={encoded}") == (
        "retry",
        target,
    )
    assert internal_url_action("https://monobrowser.internal/retry?url=") == ("", "")


def test_icon_data_url_replaces_current_color() -> None:
    url = utils.icon_data_url("svg/lock/lock.svg", "#123456")
    assert url.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(url.split(",", 1)[1]).decode()
    assert "#123456" in svg
    assert "currentColor" not in svg


def test_internal_url_action_set_cosmetic_rules() -> None:
    assert internal_url_action(
        "https://monobrowser.internal/set-cosmetic-rules?toggle"
    ) == ("set-cosmetic-rules", "toggle")
    assert internal_url_action("https://monobrowser.internal/set-cosmetic-rules?") == (
        "",
        "",
    )


def test_internal_url_action_set_antitrack() -> None:
    assert internal_url_action("https://monobrowser.internal/set-antitrack?toggle") == (
        "set-antitrack",
        "toggle",
    )
    assert internal_url_action("https://monobrowser.internal/set-antitrack?") == (
        "",
        "",
    )
    assert internal_url_action("https://monobrowser.internal/set-antitrack?on") == (
        "",
        "",
    )


def test_internal_url_action_set_suggestions() -> None:
    assert internal_url_action(
        "https://monobrowser.internal/set-suggestions?toggle"
    ) == ("set-suggestions", "toggle")
    assert internal_url_action("https://monobrowser.internal/set-suggestions?") == (
        "",
        "",
    )
    assert internal_url_action("https://monobrowser.internal/set-suggestions?on") == (
        "",
        "",
    )


def test_internal_url_action_set_theme() -> None:
    assert internal_url_action("https://monobrowser.internal/set-theme?light") == (
        "set-theme",
        "light",
    )
    assert internal_url_action("https://monobrowser.internal/set-theme?dark") == (
        "set-theme",
        "dark",
    )
    assert internal_url_action("https://monobrowser.internal/set-theme?system") == (
        "set-theme",
        "system",
    )
    assert internal_url_action("https://monobrowser.internal/set-theme?banana") == (
        "",
        "",
    )
    assert internal_url_action("https://monobrowser.internal/set-theme?") == ("", "")


def test_svg_favicon_data_uri_decodes() -> None:
    raw = (
        "image://favicon/data:image/svg+xml,"
        "%253Csvg xmlns='http://www.w3.org/2000/svg' width='73' height='63' "
        "viewBox='0 0 73 63' fill='none'%253E"
        "%253Cpath d='M36.5 0L28.2524Z' fill='%252300b898' /%253E%253C/svg%253E"
    )
    src = utils.svg_favicon_data_uri(raw)
    assert src is not None
    assert src.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(src.split(",", 1)[1]).decode()
    assert "<svg" in svg
    assert "#00b898" in svg


def test_svg_favicon_data_uri_base64_passthrough() -> None:
    raw = "image://favicon/data:image/svg+xml;base64,PHN2Zy8+"
    assert utils.svg_favicon_data_uri(raw) == "data:image/svg+xml;base64,PHN2Zy8+"


def test_svg_favicon_data_uri_rejects_unmatched() -> None:
    assert utils.svg_favicon_data_uri("image://favicon/https://x/f.ico") is None
    assert utils.svg_favicon_data_uri("data:image/png;base64,PHN2Zy8+") is None
    assert utils.svg_favicon_data_uri("") is None


def test_svg_favicon_data_uri_raw_link_href() -> None:
    raw = (
        "data:image/svg+xml,"
        "%3Csvg xmlns='http://www.w3.org/2000/svg'%3E"
        "%3Cpath fill='%2300b898'/%3E%3C/svg%3E"
    )
    src = utils.svg_favicon_data_uri(raw)
    assert src is not None
    assert src.startswith("data:image/svg+xml;base64,")
    svg = base64.b64decode(src.split(",", 1)[1]).decode()
    assert "<svg" in svg
    assert "#00b898" in svg


def test_unique_download_path_no_collision(tmp_path: Path) -> None:
    assert utils.unique_download_path(tmp_path, "file.pdf") == tmp_path / "file.pdf"


def test_unique_download_path_deduplicates(tmp_path: Path) -> None:
    (tmp_path / "file.pdf").write_bytes(b"")
    assert utils.unique_download_path(tmp_path, "file.pdf") == tmp_path / "file (1).pdf"
    (tmp_path / "file (1).pdf").write_bytes(b"")
    assert utils.unique_download_path(tmp_path, "file.pdf") == tmp_path / "file (2).pdf"


def test_unique_download_path_without_extension(tmp_path: Path) -> None:
    (tmp_path / "archive").write_bytes(b"")
    assert utils.unique_download_path(tmp_path, "archive") == tmp_path / "archive (1)"


def test_unique_download_path_dotfile(tmp_path: Path) -> None:
    (tmp_path / ".dmg").write_bytes(b"")
    assert utils.unique_download_path(tmp_path, ".dmg") == tmp_path / ".dmg (1)"


def test_unique_download_path_strips_directories_and_blank(tmp_path: Path) -> None:
    assert utils.unique_download_path(tmp_path, "/etc/passwd") == tmp_path / "passwd"
    assert utils.unique_download_path(tmp_path, "") == tmp_path / "download"
    assert utils.unique_download_path(tmp_path, "   ") == tmp_path / "download"


def test_popup_internal_routes() -> None:
    assert utils.internal_url_action(
        "https://monobrowser.internal/set-popup-blocking?toggle"
    ) == ("set-popup-blocking", "toggle")
    assert utils.internal_url_action(
        "https://monobrowser.internal/remove-popup-host?host=example.com"
    ) == ("remove-popup-host", "example.com")
    assert utils.internal_url_action(
        "https://monobrowser.internal/remove-popup-host?host="
    ) == ("", "")
