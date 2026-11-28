import json
import math
from typing import Any

from PyQt6.QtCore import QSettings

ORG = "MonoBrowser"
APP = "MonoBrowser"
STATE_KEY = "session"
RESTORE_KEY = "restore_session"
THEME_KEY = "theme_mode"
ADBLOCK_KEY = "adblock_enabled"
ADBLOCK_COSMETIC_KEY = "adblock_cosmetic"
COSMETIC_RULES_KEY = "cosmetic_rules_enabled"
ANTITRACK_KEY = "antitrack_enabled"
SUGGESTIONS_KEY = "search_suggestions"
POPUP_BLOCKING_KEY = "popup_blocking"
POPUP_HOSTS_KEY = "popup_allowed_hosts"
PERMISSIONS_KEY = "permissions"
PERMISSION_LABELS: dict[int, str] = {
    1: "Microphone",
    2: "Camera",
    3: "Microphone and camera",
    7: "Notifications",
    8: "Location",
}
THEME_MODES = ("system", "light", "dark")
MAX_URLS = 50
MAX_URL_LENGTH = 4096
MIN_WIDTH = 480
MIN_HEIGHT = 320


_SETTINGS = QSettings(ORG, APP)

_adblock_enabled_cache: bool | None = None
_antitrack_enabled_cache: bool | None = None


def restore_enabled() -> bool:
    return _bool_flag(_SETTINGS.value(RESTORE_KEY, True), True)


def set_restore_enabled(enabled: bool) -> None:
    _SETTINGS.setValue(RESTORE_KEY, bool(enabled))


def _finite_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    return float(value)


def _validate(state: Any) -> dict[str, Any] | None:
    if not isinstance(state, dict):
        return None
    urls = state.get("urls")
    if not isinstance(urls, list):
        return None
    clean_urls: list[str] = []
    for entry in urls[:MAX_URLS]:
        if not isinstance(entry, str):
            return None
        entry = entry.strip()
        if not entry or len(entry) > MAX_URL_LENGTH:
            return None
        clean_urls.append(entry)
    if not clean_urls:
        return None
    index = state.get("current_index", 0)
    if isinstance(index, bool) or not isinstance(index, int):
        index = 0
    index = max(0, min(index, len(clean_urls) - 1))
    geometry = None
    geo = state.get("geometry")
    if isinstance(geo, dict):
        x = _finite_number(geo.get("x"))
        y = _finite_number(geo.get("y"))
        width = _finite_number(geo.get("width"))
        height = _finite_number(geo.get("height"))
        if (
            x is not None
            and y is not None
            and width is not None
            and height is not None
            and width >= MIN_WIDTH
            and height >= MIN_HEIGHT
        ):
            geometry = {
                "x": int(x),
                "y": int(y),
                "width": int(width),
                "height": int(height),
                "maximized": bool(geo.get("maximized", False)),
            }
    return {"urls": clean_urls, "current_index": index, "geometry": geometry}


def _bool_flag(value: Any, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    if isinstance(value, (int, float)):
        return value != 0
    return default


def adblock_enabled() -> bool:
    global _adblock_enabled_cache
    if _adblock_enabled_cache is None:
        _adblock_enabled_cache = _bool_flag(_SETTINGS.value(ADBLOCK_KEY, True), True)
    return _adblock_enabled_cache


def set_adblock_enabled(enabled: bool) -> None:
    global _adblock_enabled_cache
    enabled = bool(enabled)
    _SETTINGS.setValue(ADBLOCK_KEY, enabled)
    _adblock_enabled_cache = enabled


def cosmetic_rules_enabled() -> bool:
    return _bool_flag(_SETTINGS.value(COSMETIC_RULES_KEY, False), False)


def set_cosmetic_rules_enabled(enabled: bool) -> None:
    _SETTINGS.setValue(COSMETIC_RULES_KEY, bool(enabled))


def antitrack_enabled() -> bool:
    global _antitrack_enabled_cache
    if _antitrack_enabled_cache is None:
        _antitrack_enabled_cache = _bool_flag(
            _SETTINGS.value(ANTITRACK_KEY, True), True
        )
    return _antitrack_enabled_cache


def set_antitrack_enabled(enabled: bool) -> None:
    global _antitrack_enabled_cache
    enabled = bool(enabled)
    _SETTINGS.setValue(ANTITRACK_KEY, enabled)
    _antitrack_enabled_cache = enabled


def suggestions_enabled() -> bool:
    return _bool_flag(_SETTINGS.value(SUGGESTIONS_KEY, True), True)


def set_suggestions_enabled(enabled: bool) -> None:
    _SETTINGS.setValue(SUGGESTIONS_KEY, bool(enabled))


def popup_blocking_enabled() -> bool:
    return _bool_flag(_SETTINGS.value(POPUP_BLOCKING_KEY, True), True)


def set_popup_blocking(enabled: bool) -> None:
    _SETTINGS.setValue(POPUP_BLOCKING_KEY, bool(enabled))


def popup_allowed_hosts() -> list[str]:
    try:
        raw: Any = _SETTINGS.value(POPUP_HOSTS_KEY, None)
        if not isinstance(raw, str) or not raw.strip():
            return []
        value = json.loads(raw)
        if not isinstance(value, list):
            return []
        hosts: list[str] = []
        for item in value:
            if isinstance(item, str) and item and item not in hosts:
                hosts.append(item.lower())
        return hosts[:200]
    except Exception:
        return []


def is_popup_allowed(host: str) -> bool:
    return bool(host) and host.lower() in popup_allowed_hosts()


def set_popup_allowed(host: str, allowed: bool = True) -> None:
    host = host.strip().lower()
    if not host:
        return
    hosts = [item for item in popup_allowed_hosts() if item != host]
    if allowed:
        hosts.append(host)
    _SETTINGS.setValue(POPUP_HOSTS_KEY, json.dumps(hosts[:200]))


def _clean_permissions(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    clean: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for item in value:
        if not isinstance(item, dict):
            continue
        origin = item.get("origin")
        permission_type = item.get("type")
        allow = item.get("allow")
        if not isinstance(origin, str) or not origin:
            continue
        if (
            isinstance(permission_type, bool)
            or not isinstance(permission_type, int)
            or permission_type not in PERMISSION_LABELS
        ):
            continue
        if not isinstance(allow, bool):
            continue
        key = (origin, permission_type)
        if key in seen:
            continue
        seen.add(key)
        clean.append({"origin": origin, "type": permission_type, "allow": allow})
    return clean[-200:]


def permission_decisions() -> list[dict[str, Any]]:
    try:
        raw: Any = _SETTINGS.value(PERMISSIONS_KEY, None)
        if not isinstance(raw, str) or not raw.strip():
            return []
        return _clean_permissions(json.loads(raw))
    except Exception:
        return []


def permission_decision(origin: str, permission_type: int) -> bool | None:
    for item in permission_decisions():
        if item["origin"] == origin and item["type"] == permission_type:
            return bool(item["allow"])
    return None


def set_permission_decision(origin: str, permission_type: int, allow: bool) -> None:
    if not origin or permission_type not in PERMISSION_LABELS:
        return
    items = [
        item
        for item in permission_decisions()
        if not (item["origin"] == origin and item["type"] == permission_type)
    ]
    items.append({"origin": origin, "type": permission_type, "allow": bool(allow)})
    _SETTINGS.setValue(PERMISSIONS_KEY, json.dumps(items[-200:]))


def revoke_permission(origin: str, permission_type: int) -> None:
    items = [
        item
        for item in permission_decisions()
        if not (item["origin"] == origin and item["type"] == permission_type)
    ]
    _SETTINGS.setValue(PERMISSIONS_KEY, json.dumps(items))


def adblock_cosmetic() -> bool:
    return _bool_flag(_SETTINGS.value(ADBLOCK_COSMETIC_KEY, False), False)


def set_adblock_cosmetic(enabled: bool) -> None:
    _SETTINGS.setValue(ADBLOCK_COSMETIC_KEY, bool(enabled))


def theme_mode() -> str:
    value: Any = _SETTINGS.value(THEME_KEY, "system")
    mode = value.strip().lower() if isinstance(value, str) else "system"
    return mode if mode in THEME_MODES else "system"


def set_theme_mode(mode: str) -> None:
    mode = mode.strip().lower()
    if mode in THEME_MODES:
        _SETTINGS.setValue(THEME_KEY, mode)


def load_state() -> dict[str, Any] | None:
    try:
        raw: Any = _SETTINGS.value(STATE_KEY, None)
        if not isinstance(raw, str) or not raw.strip():
            return None
        return _validate(json.loads(raw))
    except Exception:
        return None


def save_state(
    urls: Any,
    current_index: Any,
    x: Any,
    y: Any,
    width: Any,
    height: Any,
    maximized: Any,
) -> None:
    try:
        clean_urls: list[str] = []
        if isinstance(urls, (list, tuple)):
            for entry in list(urls)[:MAX_URLS]:
                if isinstance(entry, str):
                    entry = entry.strip()
                    if entry and len(entry) <= MAX_URL_LENGTH:
                        clean_urls.append(entry)
        if not clean_urls:
            return
        index = current_index
        if isinstance(index, bool) or not isinstance(index, int):
            index = 0
        index = max(0, min(index, len(clean_urls) - 1))
        geo_x = _finite_number(x) or 0.0
        geo_y = _finite_number(y) or 0.0
        geo_width = _finite_number(width) or 1200.0
        geo_height = _finite_number(height) or 800.0
        state = {
            "urls": clean_urls,
            "current_index": index,
            "geometry": {
                "x": int(geo_x),
                "y": int(geo_y),
                "width": int(geo_width),
                "height": int(geo_height),
                "maximized": bool(maximized),
            },
        }
        _SETTINGS.setValue(STATE_KEY, json.dumps(state))
        _SETTINGS.sync()
    except Exception:
        return
