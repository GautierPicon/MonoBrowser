import json
from pathlib import Path
from typing import Any

import pytest
from PyQt6.QtCore import QSettings

from monobrowser import bookmarks, history
from monobrowser.utils import internal_url_action


@pytest.fixture()
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> QSettings:
    ini = tmp_path / "bookmarks.ini"
    settings = QSettings(str(ini), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    return settings


def test_add_and_entries_roundtrip(store: QSettings) -> None:
    assert bookmarks.add("https://example.com/", "Example") is True
    items = bookmarks.entries()
    assert len(items) == 1
    assert items[0]["url"] == "https://example.com/"
    assert items[0]["title"] == "Example"
    assert items[0]["ts"] > 0
    assert items[0]["icon"] == ""
    assert items[0]["id"]


def test_entries_newest_first(store: QSettings) -> None:
    bookmarks.add("https://a.example/", "A")
    bookmarks.add("https://b.example/", "B")
    assert [item["url"] for item in bookmarks.entries()] == [
        "https://b.example/",
        "https://a.example/",
    ]


def test_add_skips_about_and_internal_urls(store: QSettings) -> None:
    assert bookmarks.add("about:newtab", "New Tab") is False
    assert bookmarks.add("https://monobrowser.internal/search?q=x") is False
    assert bookmarks.add("", "Empty") is False
    assert bookmarks.entries() == []


def test_add_dedupes_by_url_and_refreshes_metadata(store: QSettings) -> None:
    assert bookmarks.add("https://example.com/", "Old") is True
    assert bookmarks.add("https://example.com/", "New", "https://x/icon.png") is False
    items = bookmarks.entries()
    assert len(items) == 1
    assert items[0]["title"] == "New"
    assert items[0]["icon"] == "https://x/icon.png"


def test_add_rejects_non_http_icon(store: QSettings) -> None:
    bookmarks.add("https://example.com/", "Example", "javascript:alert(1)")
    assert bookmarks.entries()[0]["icon"] == ""


def test_is_bookmarked(store: QSettings) -> None:
    assert bookmarks.is_bookmarked("https://example.com/") is False
    bookmarks.add("https://example.com/", "Example")
    assert bookmarks.is_bookmarked("https://example.com/") is True
    assert bookmarks.is_bookmarked(" https://example.com/ ") is True
    assert bookmarks.is_bookmarked("https://other.example/") is False
    assert bookmarks.is_bookmarked(123) is False


def test_toggle_adds_then_removes(store: QSettings) -> None:
    assert bookmarks.toggle("https://example.com/", "Example") is True
    assert bookmarks.is_bookmarked("https://example.com/") is True
    assert bookmarks.toggle("https://example.com/", "Example") is False
    assert bookmarks.entries() == []
    assert bookmarks.toggle("about:blank") is False


def test_remove_deletes_only_the_targeted_entry(store: QSettings) -> None:
    bookmarks.add("https://a.example/", "A")
    bookmarks.add("https://b.example/", "B")
    target = bookmarks.entries()[1]["id"]
    assert bookmarks.remove(target) is True
    assert [item["url"] for item in bookmarks.entries()] == ["https://b.example/"]
    assert bookmarks.remove(target) is False
    assert bookmarks.remove("") is False
    assert bookmarks.remove(123) is False


def test_clear_removes_all_entries(store: QSettings) -> None:
    bookmarks.add("https://example.com/", "Example")
    bookmarks.clear()
    assert bookmarks.entries() == []


def test_caps_at_max_bookmarks(store: QSettings) -> None:
    for i in range(bookmarks.MAX_BOOKMARKS + 20):
        bookmarks.add(f"https://example.com/{i}", f"Page {i}")
    items = bookmarks.entries()
    assert len(items) == bookmarks.MAX_BOOKMARKS
    assert items[0]["url"] == f"https://example.com/{bookmarks.MAX_BOOKMARKS + 19}"


def test_load_corrupted_json_returns_empty(store: QSettings) -> None:
    store.setValue(bookmarks.BOOKMARKS_KEY, "{not json")
    assert bookmarks.entries() == []
    store.setValue(bookmarks.BOOKMARKS_KEY, json.dumps({"not": "a list"}))
    assert bookmarks.entries() == []


def test_load_drops_invalid_entries_and_migrates_ids(store: QSettings) -> None:
    store.setValue(
        bookmarks.BOOKMARKS_KEY,
        json.dumps(
            [
                {"url": "https://ok.example/", "title": "OK", "ts": 100},
                {"url": 42, "title": "Nope", "ts": 100},
                "garbage",
                {"url": "about:blank", "title": "about", "ts": 100},
            ]
        ),
    )
    items = bookmarks.entries()
    assert [item["url"] for item in items] == ["https://ok.example/"]
    assert items[0]["id"]


def test_icon_sources_prefers_host_favicon() -> None:
    assert bookmarks.icon_sources(
        "https://gautierpicon.com/page", "https://gautierpicon.com/favicon.svg"
    ) == [
        "https://gautierpicon.com/favicon.ico",
        "https://gautierpicon.com/favicon.svg",
    ]


def test_icon_sources_keeps_data_uri() -> None:
    icon = "data:image/svg+xml;base64,PHN2Zz48L3N2Zz4="
    assert bookmarks.icon_sources("https://example.com/", icon) == [icon]


def test_icon_sources_without_icon_or_host() -> None:
    assert bookmarks.icon_sources("https://example.com/") == [
        "https://example.com/favicon.ico"
    ]
    assert bookmarks.icon_sources("") == []


def test_suggest_tags_bookmark_source(store: QSettings) -> None:
    bookmarks.add("https://github.com/foo", "GitHub")
    bookmarks.add("https://example.com/", "Unrelated")
    matches = bookmarks.suggest("git")
    assert [match["url"] for match in matches] == ["https://github.com/foo"]
    assert matches[0]["source"] == "bookmark"
    assert matches[0]["matched"] == "url"
    assert bookmarks.suggest("") == []


def test_history_suggest_keeps_history_source() -> None:
    items: list[dict[str, Any]] = [
        {
            "url": "https://github.com/foo",
            "title": "GitHub",
            "ts": 0,
            "icon": "",
            "id": "x",
        }
    ]
    assert history.rank_matches(items, "git")[0]["source"] == "history"


def test_internal_url_action_clear_bookmarks() -> None:
    assert internal_url_action(
        "https://monobrowser.internal/clear-bookmarks?confirm"
    ) == ("clear-bookmarks", "")
    assert internal_url_action("https://monobrowser.internal/clear-bookmarks?") == (
        "clear-bookmarks",
        "",
    )


def test_internal_url_action_remove_bookmark() -> None:
    assert internal_url_action(
        "https://monobrowser.internal/remove-bookmark?id=abc123"
    ) == ("remove-bookmark", "abc123")
    assert internal_url_action("https://monobrowser.internal/remove-bookmark?") == (
        "",
        "",
    )
    assert internal_url_action("https://monobrowser.internal/remove-bookmark?id=") == (
        "",
        "",
    )
