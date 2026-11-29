import base64
import re
import sys
import tomllib
from collections.abc import Collection
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, unquote_to_bytes, urlsplit

from PyQt6.QtCore import QStandardPaths, QUrl


def is_bundled() -> bool:
    return getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")


def _bundle_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", "."))


def _bundled_file(name: Path | str) -> Path:
    return (_bundle_root() / name).resolve()


def resource_path(name: str) -> Path:
    if is_bundled():
        return _bundled_file(name)
    return Path(__file__).parent / name


def assets_path(name: str) -> Path:
    if is_bundled():
        return _bundled_file(name)
    return Path(__file__).parent.parent / "assets" / name


def _project_root() -> Path:
    if is_bundled():
        return _bundle_root()
    return Path(__file__).parent.parent.parent


def qml_path(name: str) -> Path:
    if is_bundled():
        return _bundled_file(Path("qml") / name)
    return Path(__file__).parent / "qml" / name


@lru_cache(maxsize=64)
def icon_data_url(name: str, color: str) -> str:
    try:
        svg = assets_path(name).read_text(encoding="utf-8")
    except OSError:
        return ""
    svg = svg.replace("currentColor", color)
    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


ICON_PATH = assets_path("icons/icon.icns")
if not ICON_PATH.exists():
    ICON_PATH = assets_path("icons/icon.png")
TOML_PATH = _project_root() / "pyproject.toml"

KNOWN_SCHEMES = ("http://", "https://", "file://", "about:", "chrome://")

EXTERNAL_SCHEMES = frozenset(
    {
        "mailto",
        "magnet",
        "webcal",
        "webcals",
        "slack",
        "tel",
        "sms",
        "facetime",
        "skype",
        "discord",
        "spotify",
        "steam",
        "ftp",
        "sftp",
    }
)
_SCHEME_RE = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*):")
_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
COMMON_TLDS = frozenset(
    {
        "com",
        "org",
        "net",
        "edu",
        "gov",
        "mil",
        "int",
        "io",
        "dev",
        "app",
        "ai",
        "co",
        "me",
        "tv",
        "xyz",
        "info",
        "biz",
        "online",
        "site",
        "tech",
        "cloud",
        "blog",
        "shop",
        "store",
        "news",
        "wiki",
        "health",
        "space",
        "fun",
        "live",
        "world",
        "top",
        "club",
        "vip",
        "fr",
        "uk",
        "de",
        "es",
        "it",
        "nl",
        "be",
        "ch",
        "at",
        "se",
        "no",
        "fi",
        "pl",
        "ru",
        "ua",
        "jp",
        "kr",
        "cn",
        "in",
        "br",
        "mx",
        "ca",
        "au",
        "nz",
        "za",
        "eu",
    }
)


def url_scheme(text: str) -> str:
    match = _SCHEME_RE.match(text.strip())
    return match.group(1).lower() if match else ""


def is_external_url(text: str) -> bool:
    return url_scheme(text) in EXTERNAL_SCHEMES


def url_host(text: str) -> str:
    value = text.strip()
    if " " in value:
        return ""
    if "://" in value:
        value = value.split("://", 1)[1]
    elif value.startswith("//"):
        value = value[2:]
    host = value.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if "@" in host:
        host = host.rsplit("@", 1)[1]
    if host.startswith("["):
        closing = host.find("]")
        if closing != -1:
            return host[1:closing]
    if ":" in host and host.rsplit(":", 1)[1].isdigit():
        host = host.rsplit(":", 1)[0]
    return host.lower().rstrip(".")


def input_intent(text: str, known_hosts: Collection[str] = ()) -> str:
    value = text.strip()
    if not value:
        return "query"
    scheme = url_scheme(value)
    if scheme in ("http", "https", "file", "ftp", "sftp", "about", "chrome"):
        return "url"
    if is_external_url(value):
        return "url"
    host = url_host(value)
    if not host:
        return "query"
    if host == "localhost" or _IPV4_RE.match(host):
        return "url"
    for known in known_hosts:
        known = known.lower().rstrip(".")
        if host == known or host.endswith("." + known) or known.endswith("." + host):
            return "url"
    labels = host.split(".")
    if len(labels) < 2:
        return "query"
    if labels[-1] in COMMON_TLDS:
        return "url"
    return "query"


def is_likely_url(text: str) -> bool:
    return input_intent(text) == "url"


@lru_cache(maxsize=1)
def get_version() -> str:
    try:
        data = tomllib.loads(TOML_PATH.read_text())
        return data["project"]["version"]
    except OSError, KeyError, tomllib.TOMLDecodeError:
        return "0.0.0"


def build_url(text: str) -> QUrl:
    if not text.lower().startswith(KNOWN_SCHEMES) and not is_external_url(text):
        text = "https://" + text
    return QUrl(text)


SEARCH_ENGINES = {
    "google": "https://www.google.com/search?q={}",
    "duckduckgo": "https://duckduckgo.com/?q={}",
}
DEFAULT_SEARCH_ENGINE = "duckduckgo"

INTERNAL_SEARCH_BASE = "https://monobrowser.internal/search?"
INTERNAL_SET_SEARCH_BASE = "https://monobrowser.internal/set-search?"
INTERNAL_SET_RESTORE_BASE = "https://monobrowser.internal/set-restore?"
INTERNAL_SET_THEME_BASE = "https://monobrowser.internal/set-theme?"
INTERNAL_SET_ADBLOCK_BASE = "https://monobrowser.internal/set-adblock?"
INTERNAL_SET_ADBLOCK_COSMETIC_BASE = (
    "https://monobrowser.internal/set-adblock-cosmetic?"
)
INTERNAL_SET_COSMETIC_RULES_BASE = "https://monobrowser.internal/set-cosmetic-rules?"
INTERNAL_SET_ANTITRACK_BASE = "https://monobrowser.internal/set-antitrack?"
INTERNAL_SET_SUGGESTIONS_BASE = "https://monobrowser.internal/set-suggestions?"
INTERNAL_CLEAR_HISTORY_BASE = "https://monobrowser.internal/clear-history?"
INTERNAL_REMOVE_HISTORY_BASE = "https://monobrowser.internal/remove-history?id="
INTERNAL_CLEAR_BOOKMARKS_BASE = "https://monobrowser.internal/clear-bookmarks?"
INTERNAL_REMOVE_BOOKMARK_BASE = "https://monobrowser.internal/remove-bookmark?id="
INTERNAL_RETRY_BASE = "https://monobrowser.internal/retry?url="
INTERNAL_REVOKE_PERMISSION_BASE = "https://monobrowser.internal/revoke-permission?"
INTERNAL_SET_POPUP_BLOCKING_BASE = "https://monobrowser.internal/set-popup-blocking?"
INTERNAL_REMOVE_POPUP_HOST_BASE = "https://monobrowser.internal/remove-popup-host?"


_SVG_DATA_URI_CACHE_MAX = 512_000


def _svg_favicon_data_uri_cached(icon: str) -> str | None:
    marker = "data:image/svg+xml"
    body = (
        icon[len("image://favicon/") :] if icon.startswith("image://favicon/") else icon
    )
    if not body.startswith(marker):
        return None
    decoded = unquote(body)
    if decoded.startswith(marker + ";base64,"):
        b64 = decoded.split(",", 1)[1]
        try:
            base64.b64decode(b64, validate=True)
        except Exception:
            return None
        return "data:image/svg+xml;base64," + b64
    if not decoded.startswith(marker + ","):
        return None
    payload = decoded[len(marker + ",") :]
    svg = unquote_to_bytes(payload)
    return "data:image/svg+xml;base64," + base64.b64encode(svg).decode()


@lru_cache(maxsize=128)
def _svg_favicon_data_uri_small(icon: str) -> str | None:
    return _svg_favicon_data_uri_cached(icon)


def svg_favicon_data_uri(icon: str) -> str | None:
    if len(icon) > _SVG_DATA_URI_CACHE_MAX:
        return _svg_favicon_data_uri_cached(icon)
    return _svg_favicon_data_uri_small(icon)


def resolve_address_text(
    text: str,
    engine: str = DEFAULT_SEARCH_ENGINE,
    known_hosts: Collection[str] = (),
) -> str:
    text = text.strip()
    if " " in text or input_intent(text, known_hosts) != "url":
        template = SEARCH_ENGINES.get(engine, SEARCH_ENGINES[DEFAULT_SEARCH_ENGINE])
        return template.format(quote(text))
    return build_url(text).toString()


def internal_url_action(url: str) -> tuple[str, str]:
    if url.startswith(INTERNAL_SET_SEARCH_BASE):
        _, _, name = url.partition("?")
        if name in SEARCH_ENGINES:
            return ("set-search", name)
        return ("", "")
    if url.startswith(INTERNAL_SET_RESTORE_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-restore", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_SET_THEME_BASE):
        mode = url.partition("?")[2].strip()
        if mode in ("system", "light", "dark"):
            return ("set-theme", mode)
        return ("", "")
    if url.startswith(INTERNAL_SET_ADBLOCK_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-adblock", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_SET_ADBLOCK_COSMETIC_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-adblock-cosmetic", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_SET_COSMETIC_RULES_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-cosmetic-rules", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_SET_ANTITRACK_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-antitrack", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_SET_SUGGESTIONS_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-suggestions", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_CLEAR_HISTORY_BASE):
        return ("clear-history", "")
    if url.startswith(INTERNAL_REMOVE_HISTORY_BASE):
        entry_id = parse_qs(urlsplit(url).query).get("id", [""])[0].strip()
        if entry_id:
            return ("remove-history", entry_id)
        return ("", "")
    if url.startswith(INTERNAL_CLEAR_BOOKMARKS_BASE):
        return ("clear-bookmarks", "")
    if url.startswith(INTERNAL_REMOVE_BOOKMARK_BASE):
        entry_id = parse_qs(urlsplit(url).query).get("id", [""])[0].strip()
        if entry_id:
            return ("remove-bookmark", entry_id)
        return ("", "")
    if url.startswith(INTERNAL_SET_POPUP_BLOCKING_BASE):
        if url.partition("?")[2].strip() == "toggle":
            return ("set-popup-blocking", "toggle")
        return ("", "")
    if url.startswith(INTERNAL_REMOVE_POPUP_HOST_BASE):
        host = parse_qs(urlsplit(url).query).get("host", [""])[0].strip()
        if host:
            return ("remove-popup-host", host)
        return ("", "")
    if url.startswith(INTERNAL_REVOKE_PERMISSION_BASE):
        params = parse_qs(urlsplit(url).query)
        origin = params.get("origin", [""])[0].strip()
        raw_type = params.get("type", [""])[0].strip()
        if origin and raw_type.isdigit():
            return ("revoke-permission", origin + "|" + raw_type)
        return ("", "")
    if url.startswith(INTERNAL_SEARCH_BASE):
        query = parse_qs(urlsplit(url).query).get("q", [""])[0].strip()
        return ("search", query)
    if url.startswith(INTERNAL_RETRY_BASE):
        target = parse_qs(urlsplit(url).query).get("url", [""])[0].strip()
        if target:
            return ("retry", target)
        return ("", "")
    return ("", "")


def download_directory() -> Path:
    location = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.DownloadLocation
    )
    directory = Path(location) if location else Path.home() / "Downloads"
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        directory = Path.home()
    return directory


def unique_download_path(directory: Path, filename: str) -> Path:
    name = Path(filename.replace("\\", "/")).name.strip()
    if not name or name in (".", ".."):
        name = "download"
    candidate = directory / name
    if not candidate.exists():
        return candidate
    stem = Path(name).stem
    suffix = Path(name).suffix
    index = 1
    while True:
        candidate = directory / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
        index += 1
