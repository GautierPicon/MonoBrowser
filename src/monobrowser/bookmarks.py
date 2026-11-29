import json
import math
import time
import uuid
from typing import Any

from PyQt6.QtCore import QSettings

from monobrowser import history, utils

ORG = "MonoBrowser"
APP = "MonoBrowser"
BOOKMARKS_KEY = "bookmarks"
MAX_BOOKMARKS = 100
MAX_URL_LENGTH = 4096
MAX_TITLE_LENGTH = 512
MAX_ICON_LENGTH = 16384
ICON_SCHEMES = ("https://", "http://", "data:image/")
MIN_TS = 0
MAX_SUGGESTIONS = 8

_SETTINGS = QSettings(ORG, APP)


def _is_bookmarkable(url: str) -> bool:
    if not url or len(url) > MAX_URL_LENGTH:
        return False
    lowered = url.lower()
    return not (
        lowered.startswith("about:")
        or lowered.startswith("https://monobrowser.internal")
    )


def _valid_icon(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    icon = value.strip()
    if not icon or len(icon) > MAX_ICON_LENGTH:
        return ""
    for scheme in ICON_SCHEMES:
        if icon.startswith(scheme):
            return icon
    return ""


def _valid_entry(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    url = item.get("url")
    if not isinstance(url, str):
        return None
    url = url.strip()
    if not _is_bookmarkable(url):
        return None
    title = item.get("title")
    title = title.strip()[:MAX_TITLE_LENGTH] if isinstance(title, str) else ""
    icon = _valid_icon(item.get("icon"))
    ts = item.get("ts")
    if isinstance(ts, bool) or not isinstance(ts, (int, float)):
        ts = 0
    if not math.isfinite(float(ts)):
        ts = 0
    ts = int(max(MIN_TS, float(ts)))
    entry_id = item.get("id")
    entry_id = entry_id.strip() if isinstance(entry_id, str) else ""
    if not entry_id or len(entry_id) > 64:
        entry_id = uuid.uuid4().hex
    return {"url": url, "title": title or url, "ts": ts, "icon": icon, "id": entry_id}


def _load() -> list[dict[str, Any]]:
    try:
        raw: Any = _SETTINGS.value(BOOKMARKS_KEY, None)
        if not isinstance(raw, str) or not raw.strip():
            return []
        data = json.loads(raw)
        if not isinstance(data, list):
            return []
        items: list[dict[str, Any]] = []
        migrated = False
        for entry in data[:MAX_BOOKMARKS]:
            had_id = isinstance(entry, dict) and isinstance(entry.get("id"), str)
            clean = _valid_entry(entry)
            if clean is not None:
                items.append(clean)
                if not had_id or not entry["id"].strip() or len(entry["id"]) > 64:
                    migrated = True
        if migrated:
            _save(items)
        return items
    except Exception:
        return []


def _save(items: list[dict[str, Any]]) -> None:
    try:
        _SETTINGS.setValue(BOOKMARKS_KEY, json.dumps(items[:MAX_BOOKMARKS]))
        _SETTINGS.sync()
    except Exception:
        return


def entries() -> list[dict[str, Any]]:
    return _load()


def is_bookmarked(url: Any) -> bool:
    if not isinstance(url, str):
        return False
    target = url.strip()
    if not target:
        return False
    return any(item["url"] == target for item in _load())


def add(url: Any, title: Any = "", icon: Any = "") -> bool:
    if not isinstance(url, str):
        return False
    clean = url.strip()
    if not _is_bookmarkable(clean):
        return False
    clean_title = title.strip()[:MAX_TITLE_LENGTH] if isinstance(title, str) else ""
    clean_icon = _valid_icon(icon)
    items = _load()
    for item in items:
        if item["url"] == clean:
            if clean_title:
                item["title"] = clean_title
            if clean_icon:
                item["icon"] = clean_icon
            _save(items)
            return False
    items.insert(
        0,
        {
            "url": clean,
            "title": clean_title or clean,
            "ts": int(time.time()),
            "icon": clean_icon,
            "id": uuid.uuid4().hex,
        },
    )
    _save(items)
    return True


def remove(entry_id: Any) -> bool:
    if not isinstance(entry_id, str):
        return False
    target = entry_id.strip()
    if not target:
        return False
    items = _load()
    kept = [item for item in items if item.get("id") != target]
    if len(kept) == len(items):
        return False
    _save(kept)
    return True


def toggle(url: Any, title: Any = "", icon: Any = "") -> bool:
    if not isinstance(url, str):
        return False
    clean = url.strip()
    if not _is_bookmarkable(clean):
        return False
    if is_bookmarked(clean):
        items = [item for item in _load() if item["url"] != clean]
        _save(items)
        return False
    return add(clean, title, icon)


def clear() -> None:
    _SETTINGS.remove(BOOKMARKS_KEY)
    _SETTINGS.sync()


def icon_sources(url: Any, icon: Any = "") -> list[str]:
    declared = icon.strip() if isinstance(icon, str) else ""
    if declared.startswith("data:image/"):
        return [declared]
    host = utils.url_host(str(url) if url is not None else "")
    host_icon = f"https://{host}/favicon.ico" if host else ""
    sources: list[str] = []
    if host_icon:
        sources.append(host_icon)
    if declared and declared not in sources:
        sources.append(declared)
    return sources


def suggest(text: str, limit: int = MAX_SUGGESTIONS) -> list[dict[str, Any]]:
    return history.rank_matches(entries(), text, limit, source="bookmark")
