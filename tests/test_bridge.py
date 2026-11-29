from pathlib import Path

import pytest
from PyQt6.QtCore import QByteArray, QProcess, QSettings
from PyQt6.QtNetwork import QNetworkReply

from monobrowser import adblock, bookmarks, history, session, utils
from monobrowser.bridge import Bridge


@pytest.fixture(autouse=True)
def isolated_bookmarks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "bookmarks.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)


def test_resolve_address_uses_search_engine() -> None:
    bridge = Bridge()
    assert bridge.resolveAddress("example.com") == "https://example.com"
    assert (
        bridge.resolveAddress("chat mignon")
        == "https://duckduckgo.com/?q=chat%20mignon"
    )
    setattr(bridge, "searchEngine", "google")
    assert getattr(bridge, "searchEngine") == "google"
    assert bridge.resolveAddress("chat mignon").startswith(
        "https://www.google.com/search?q="
    )


def test_suggest_matches_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "history.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(history, "_SETTINGS", settings)
    history.record("https://github.com/foo", "GitHub")

    bridge = Bridge()
    matches = bridge.suggestMatches("git", 5)
    assert len(matches) == 1
    assert matches[0]["url"] == "https://github.com/foo"
    assert bridge.suggestMatches("", 5) == []


def test_request_suggestions_is_gated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    monkeypatch.setattr(session, "_antitrack_enabled_cache", None)

    class FakeManager:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def get(self, request: object) -> None:
            self.calls.append(request.url().toString())  # type: ignore[attr-defined]
            return None

    bridge = Bridge()
    manager = FakeManager()
    setattr(bridge, "_suggestions_manager", manager)

    bridge.requestSuggestions("git")
    assert len(manager.calls) == 1
    assert manager.calls[0] == "https://duckduckgo.com/ac/?q=git&type=list"

    setattr(bridge, "suggestionsEnabled", False)
    bridge.requestSuggestions("git")
    assert len(manager.calls) == 1

    setattr(bridge, "suggestionsEnabled", True)
    setattr(bridge, "searchEngine", "google")
    bridge.requestSuggestions("git")
    assert len(manager.calls) == 1

    setattr(bridge, "searchEngine", "duckduckgo")
    bridge.requestSuggestions("github.com")
    assert len(manager.calls) == 1


def test_popup_slots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    bridge = Bridge()

    assert bridge.popupBlocking is True
    assert bridge.popupHost("https://Example.com/page") == "example.com"
    assert bridge.popupAllowed("https://example.com/page") is False
    bridge.setPopupAllowed("https://example.com/page")
    assert bridge.popupAllowed("https://example.com/page") is True
    bridge.removePopupHost("example.com")
    assert bridge.popupAllowed("https://example.com/page") is False
    setattr(bridge, "popupBlocking", False)
    assert bridge.popupBlocking is False


def test_permission_slots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    bridge = Bridge()

    assert bridge.permissionDecision("https://example.com", 2) == ""
    bridge.setPermissionDecision("https://example.com", 2, True)
    assert bridge.permissionDecision("https://example.com", 2) == "allow"
    assert bridge.permissionDecisions() == [
        {"origin": "https://example.com", "type": 2, "allow": True}
    ]
    bridge.revokePermission("https://example.com", 2)
    assert bridge.permissionDecision("https://example.com", 2) == ""


def test_input_intent_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "history.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(history, "_SETTINGS", settings)
    history.record("https://github.com/foo", "GitHub")
    history.record("https://myserver.local/page", "Intranet")

    bridge = Bridge()
    assert bridge.inputIntent("git") == "query"
    assert bridge.inputIntent("github.com/foo") == "url"
    assert bridge.inputIntent("myserver.local") == "url"
    assert bridge.inputIntent("myserver") == "query"
    assert bridge.resolveAddress("myserver.local") == "https://myserver.local"


def test_external_url_slots() -> None:
    bridge = Bridge()
    assert bridge.isExternalUrl("mailto:foo@bar") is True
    assert bridge.isExternalUrl("magnet:?xt=urn:btih:abc") is True
    assert bridge.isExternalUrl("https://example.com/") is False
    assert bridge.isExternalUrl("javascript:alert(1)") is False
    assert bridge.isExternalUrl("file:///tmp/a.html") is False


def test_internal_route() -> None:
    bridge = Bridge()
    assert bridge.internalRoute("https://monobrowser.internal/set-search?google") == [
        "set-search",
        "google",
    ]
    assert bridge.internalRoute(
        "https://monobrowser.internal/search?q=hello%20world"
    ) == ["search", "hello world"]
    assert bridge.internalRoute("https://example.com/") == ["", ""]


def test_icon_url_replaces_current_color() -> None:
    bridge = Bridge()
    url = bridge.iconUrl("svg/lock/lock.svg", "#123456")
    assert url.startswith("data:image/svg+xml;base64,")


def test_cosmetic_css_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    path = tmp_path / "filters.txt"
    path.write_text("example.com##.ad-banner\n", encoding="utf-8")
    monkeypatch.setattr(adblock, "ADBLOCK_FILTER_PATHS", (path,))
    adblock.filters.cache_clear()

    bridge = Bridge()
    assert bridge.cosmeticCss("https://example.com/") == ""
    setattr(bridge, "cosmeticRulesEnabled", True)
    assert ".ad-banner" in bridge.cosmeticCss("https://example.com/")
    adblock.filters.cache_clear()


def test_cosmetic_rules_enabled_roundtrip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)

    bridge = Bridge()
    assert bridge.cosmeticRulesEnabled is False
    setattr(bridge, "cosmeticRulesEnabled", True)
    assert bridge.cosmeticRulesEnabled is True
    marker = 'href="https://monobrowser.internal/set-cosmetic-rules?toggle"'
    i = bridge.settingsHtml().index(marker)
    assert 'aria-checked="true"' in bridge.settingsHtml()[max(0, i - 250) : i + 120]


def test_antitrack_enabled_roundtrip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    monkeypatch.setattr(session, "_antitrack_enabled_cache", None)

    bridge = Bridge()
    assert bridge.antitrackEnabled is True
    setattr(bridge, "antitrackEnabled", False)
    assert bridge.antitrackEnabled is False
    html = bridge.settingsHtml()
    marker = 'href="https://monobrowser.internal/set-antitrack?toggle"'
    i = html.index(marker)
    assert 'aria-checked="false"' in html[max(0, i - 250) : i + 120]

    setattr(bridge, "antitrackEnabled", True)
    assert bridge.antitrackEnabled is True


def test_html_helpers() -> None:
    bridge = Bridge()
    assert "monobrowser.internal/search" in bridge.newtabHtml()
    setattr(bridge, "searchEngine", "google")
    assert 'class="segment selected"' in bridge.settingsHtml()
    assert utils.get_version() in bridge.versionHtml()


def test_bookmark_slots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "bookmarks.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    bridge = Bridge()

    assert bridge.toggleBookmark("https://github.com/foo", "GitHub") is True
    assert bridge.isBookmarked("https://github.com/foo") is True
    assert bridge.isBookmarked("https://other.example/") is False
    matches = bridge.bookmarkMatches("git", 5)
    assert len(matches) == 1
    assert matches[0]["source"] == "bookmark"
    assert matches[0]["url"] == "https://github.com/foo"

    entry_id = bookmarks.entries()[0]["id"]
    bridge.removeBookmark(entry_id)
    assert bridge.isBookmarked("https://github.com/foo") is False

    bridge.toggleBookmark("https://example.com/", "Example")
    assert bridge.isBookmarked("https://example.com/") is True
    bridge.clearBookmarks()
    assert bridge.bookmarkMatches("example", 5) == []


def test_bookmark_hosts_feed_input_intent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "bookmarks.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    bookmarks.add("https://intranet.local/page", "Intranet")
    bridge = Bridge()
    assert bridge.inputIntent("intranet.local") == "url"


def test_bookmark_entries_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "bookmarks.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    bridge = Bridge()

    assert bridge.bookmarkEntries() == []
    bookmarks.add("https://example.com/page", "Example")
    entries = bridge.bookmarkEntries()
    assert len(entries) == 1
    assert entries[0]["url"] == "https://example.com/page"
    assert entries[0]["title"] == "Example"
    assert entries[0]["icon"] == "https://example.com/favicon.ico"
    assert entries[0]["fallbackIcon"] == ""
    assert entries[0]["id"]

    bookmarks.add("https://other.example/", "Other", "https://other.example/icon.png")
    others = {entry["url"]: entry for entry in bridge.bookmarkEntries()}[
        "https://other.example/"
    ]
    assert others["icon"] == "https://other.example/favicon.ico"
    assert others["fallbackIcon"] == "https://other.example/icon.png"


def test_release_private_profile_without_profile() -> None:
    bridge = Bridge()
    assert getattr(bridge, "_private_profile") is None
    bridge.releasePrivateProfile()
    assert getattr(bridge, "_private_profile") is None


def test_bookmarks_html_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = QSettings(str(tmp_path / "bookmarks.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    bridge = Bridge()
    assert "0 bookmarks" in bridge.bookmarksHtml()
    bookmarks.add("https://example.com/", "Example")
    assert "Example" in bridge.bookmarksHtml()


def test_settings_properties_roundtrip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    monkeypatch.setattr(session, "_adblock_enabled_cache", None)
    monkeypatch.setattr(session, "_antitrack_enabled_cache", None)
    bridge = Bridge()

    assert bridge.restoreSession is True
    setattr(bridge, "restoreSession", False)
    assert bridge.restoreSession is False
    assert session.restore_enabled() is False

    assert bridge.themeMode == "system"
    setattr(bridge, "themeMode", "DARK")
    assert bridge.themeMode == "dark"
    setattr(bridge, "themeMode", "unknown")
    assert bridge.themeMode == "dark"

    assert bridge.adblockEnabled is True
    setattr(bridge, "adblockEnabled", False)
    assert bridge.adblockEnabled is False

    assert bridge.adblockCosmetic is False
    setattr(bridge, "adblockCosmetic", True)
    assert bridge.adblockCosmetic is True

    assert bridge.version == utils.get_version()


def test_internal_routes_for_settings_rows() -> None:
    bridge = Bridge()
    assert bridge.internalRoute(
        "https://monobrowser.internal/remove-popup-host?host=example.com"
    ) == ["remove-popup-host", "example.com"]
    assert bridge.internalRoute(
        "https://monobrowser.internal/revoke-permission"
        "?origin=https%3A%2F%2Fexample.com&type=2"
    ) == ["revoke-permission", "https://example.com|2"]


def test_download_destination_slot(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(utils, "download_directory", lambda: tmp_path)
    bridge = Bridge()

    assert bridge.downloadDestination("report.pdf", "https://example.com/") == [
        str(tmp_path),
        "report.pdf",
    ]
    assert bridge.downloadDestination("", "https://example.com/files/archive.zip") == [
        str(tmp_path),
        "archive.zip",
    ]

    (tmp_path / "report.pdf").write_bytes(b"x")
    assert bridge.downloadDestination("report.pdf", "https://example.com/")[1] == (
        "report (1).pdf"
    )


def test_reveal_download_slot(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, list[str]]] = []
    monkeypatch.setattr(
        QProcess,
        "startDetached",
        lambda program, arguments: calls.append((program, arguments)),
    )
    bridge = Bridge()

    bridge.revealDownload("")
    assert calls == []
    bridge.revealDownload("/tmp/report.pdf")
    assert calls == [("open", ["-R", "/tmp/report.pdf"])]


def test_session_slots_via_bridge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = QSettings(str(tmp_path / "session.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(session, "_SETTINGS", settings)
    bridge = Bridge()

    assert bridge.loadSessionState() == {}
    bridge.saveSession(
        ["https://a.example", "https://b.example"], 5, 10, 20, 1200, 800, False
    )
    assert bridge.loadSessionState() == {
        "urls": ["https://a.example", "https://b.example"],
        "current_index": 1,
        "geometry": {
            "x": 10,
            "y": 20,
            "width": 1200,
            "height": 800,
            "maximized": False,
        },
    }


class FakeReply:
    def __init__(
        self,
        payload: str = "",
        error: QNetworkReply.NetworkError = QNetworkReply.NetworkError.NoError,
    ) -> None:
        self.payload = payload
        self.error_code = error
        self.deleted = False

    def error(self) -> QNetworkReply.NetworkError:
        return self.error_code

    def readAll(self) -> QByteArray:
        return QByteArray(self.payload.encode("utf-8"))

    def deleteLater(self) -> None:
        self.deleted = True


def test_suggestions_finished_emits_parsed_payload() -> None:
    bridge = Bridge()
    reply = FakeReply('["git", ["git status", "git log"]]')
    setattr(bridge, "_suggestions_reply", reply)
    received: list[tuple[str, list[str]]] = []
    bridge.suggestionsReady.connect(
        lambda query, values: received.append((query, list(values)))
    )

    bridge._onSuggestionsFinished(reply, "git")  # type: ignore[arg-type]

    assert received == [("git", ["git status", "git log"])]
    assert reply.deleted
    assert getattr(bridge, "_suggestions_reply") is None


@pytest.mark.parametrize(
    "error",
    [
        QNetworkReply.NetworkError.ContentNotFoundError,
        QNetworkReply.NetworkError.OperationCanceledError,
    ],
)
def test_suggestions_finished_stays_silent_on_error(
    error: QNetworkReply.NetworkError,
) -> None:
    bridge = Bridge()
    reply = FakeReply('["git", ["git status"]]', error)
    setattr(bridge, "_suggestions_reply", reply)
    received: list[tuple[str, list[str]]] = []
    bridge.suggestionsReady.connect(
        lambda query, values: received.append((query, list(values)))
    )

    bridge._onSuggestionsFinished(reply, "git")  # type: ignore[arg-type]

    assert received == []
    assert reply.deleted


def test_suggestions_finished_ignores_stale_reply() -> None:
    bridge = Bridge()
    reply = FakeReply('["git", ["git status"]]')
    received: list[tuple[str, list[str]]] = []
    bridge.suggestionsReady.connect(
        lambda query, values: received.append((query, list(values)))
    )

    bridge._onSuggestionsFinished(reply, "git")  # type: ignore[arg-type]

    assert received == []
    assert reply.deleted
    assert getattr(bridge, "_suggestions_reply") is None


def test_error_html_slot_uses_theme() -> None:
    bridge = Bridge()
    html = bridge.errorHtml("https://example.com/", "boom")
    assert "boom" in html
    assert utils.INTERNAL_RETRY_BASE in html
    assert "{{" not in html
