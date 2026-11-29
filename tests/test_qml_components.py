from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent, QQmlEngine

from monobrowser import utils


class FakeBridge(QObject):
    bookmarksChanged = pyqtSignal(arguments=())

    def __init__(self, entries: list[dict[str, Any]]) -> None:
        super().__init__()
        self.entries = entries

    @pyqtSlot(result="QVariantList")
    def bookmarkEntries(self) -> list[dict[str, Any]]:
        return self.entries

    @pyqtSlot(str, str, result="QString")
    def iconUrl(self, name: str, color: str) -> str:
        return f"icon:{name}"


@pytest.fixture
def bookmark_bar(
    qml_app: QGuiApplication, qml_engine: QQmlEngine
) -> Iterator[tuple[QObject, FakeBridge]]:
    path = Path(utils.qml_path("chrome/BookmarkBar.qml"))
    component = QQmlComponent(qml_engine, QUrl.fromLocalFile(str(path)))
    assert not component.isError(), [error.toString() for error in component.errors()]
    item = component.beginCreate(qml_engine.rootContext())
    assert item is not None
    bridge = FakeBridge(
        [{"id": "1", "url": "https://example.com/", "title": "Example", "icon": ""}]
    )
    item.setProperty("bridge", bridge)
    component.completeCreate()
    yield item, bridge
    item.deleteLater()
    bridge.deleteLater()


def test_bookmark_bar_reads_entries_from_bridge(
    bookmark_bar: tuple[QObject, FakeBridge],
) -> None:
    item, _ = bookmark_bar
    assert item.property("count") == 1
    entries = item.property("entries")
    assert entries[0]["url"] == "https://example.com/"
    assert entries[0]["title"] == "Example"


def test_bookmark_bar_refreshes_on_bookmarks_changed(
    bookmark_bar: tuple[QObject, FakeBridge],
) -> None:
    item, bridge = bookmark_bar
    bridge.entries = []
    bridge.bookmarksChanged.emit()
    assert item.property("count") == 0

    bridge.entries = [
        {"id": "2", "url": "https://other.example/", "title": "Other", "icon": ""},
        {"id": "3", "url": "https://third.example/", "title": "Third", "icon": ""},
    ]
    bridge.bookmarksChanged.emit()
    assert item.property("count") == 2
