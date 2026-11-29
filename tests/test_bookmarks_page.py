from pathlib import Path

import pytest
from PyQt6.QtCore import QSettings

from monobrowser import about_pages, bookmarks, utils


@pytest.fixture()
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> QSettings:
    ini = tmp_path / "bookmarks.ini"
    settings = QSettings(str(ini), QSettings.Format.IniFormat)
    monkeypatch.setattr(bookmarks, "_SETTINGS", settings)
    return settings


def test_bookmarks_html_empty_state(store: QSettings) -> None:
    html = about_pages.bookmarks_html("dark")
    assert "0 bookmarks" in html
    assert "No bookmarks yet." in html
    assert "{{" not in html
    assert '<html lang="en" class="theme-dark">' in html
    assert utils.INTERNAL_CLEAR_BOOKMARKS_BASE in html


def test_bookmarks_html_lists_entries(store: QSettings) -> None:
    bookmarks.add("https://example.com/", "Example Site")
    html = about_pages.bookmarks_html()
    assert "1 bookmark" in html
    assert "Example Site" in html
    assert "https://example.com/" in html
    assert "Clear bookmarks" in html
    assert "{{" not in html


def test_bookmarks_html_escapes_url_and_title(store: QSettings) -> None:
    bookmarks.add(
        "https://example.com/?a=<script>alert(1)</script>",
        '<img src=x onerror="alert(2)">',
    )
    html = about_pages.bookmarks_html()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
    assert 'onerror="alert(2)">' not in html


def test_bookmarks_html_renders_favicon_and_remove_button(store: QSettings) -> None:
    bookmarks.add(
        "https://example.com/", "Example Site", "https://example.com/favicon.ico"
    )
    html = about_pages.bookmarks_html()
    assert 'class="favicon"' in html
    assert 'src="https://example.com/favicon.ico"' in html
    assert 'class="remove"' in html
    entry_id = bookmarks.entries()[0]["id"]
    assert f"remove-bookmark?id={entry_id}" in html
    assert 'title="Remove bookmark"' in html


def test_bookmarks_html_falls_back_to_host_favicon(store: QSettings) -> None:
    bookmarks.add("https://example.com/", "Example Site")
    html = about_pages.bookmarks_html()
    assert 'class="favicon"' in html
    assert 'src="https://example.com/favicon.ico"' in html
    assert 'class="monogram"' in html


def test_bookmarks_html_falls_back_from_broken_declared_icon(store: QSettings) -> None:
    bookmarks.add(
        "https://gautierpicon.com/", "Gautier", "https://gautierpicon.com/favicon.svg"
    )
    html = about_pages.bookmarks_html()
    assert 'src="https://gautierpicon.com/favicon.ico"' in html
    assert 'data-fallback="https://gautierpicon.com/favicon.svg"' in html
    assert "this.dataset.fallback" in html


def test_bookmarks_html_keeps_monogram_without_host(store: QSettings) -> None:
    bookmarks.add("https:///path", "No Host")
    html = about_pages.bookmarks_html()
    assert 'class="favicon"' not in html
    assert 'class="monogram"' in html


def test_bookmarks_html_search_data_attribute(store: QSettings) -> None:
    bookmarks.add("https://Example.com/Path", "My Title")
    html = about_pages.bookmarks_html()
    assert 'data-search="my title https://example.com/path"' in html
