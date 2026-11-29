import re
from collections.abc import Iterator
from pathlib import Path

from PyQt6.QtCore import QMetaMethod, QUrl
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlComponent, QQmlEngine

from monobrowser import utils
from monobrowser.bridge import Bridge

REFERENCE = re.compile(r"bridge\.([A-Za-z_]\w*)")
CALL = re.compile(r"bridge\.([A-Za-z_]\w*)\s*\(")


def qml_files() -> list[Path]:
    return sorted(utils.qml_path("").rglob("*.qml"))


def bridge_names() -> set[str]:
    meta = Bridge.staticMetaObject
    methods = {meta.method(i).name().data().decode() for i in range(meta.methodCount())}
    properties = {
        name
        for i in range(meta.propertyCount())
        if (name := meta.property(i).name()) is not None
    }
    return methods | properties


def slot_arities() -> dict[str, set[int]]:
    meta = Bridge.staticMetaObject
    arities: dict[str, set[int]] = {}
    for i in range(meta.methodCount()):
        method = meta.method(i)
        if method.methodType() != QMetaMethod.MethodType.Slot:
            continue
        arities.setdefault(method.name().data().decode(), set()).add(
            method.parameterCount()
        )
    return arities


def call_arities(text: str) -> Iterator[tuple[str, int]]:
    for call in CALL.finditer(text):
        depth = 1
        commas = 0
        index = call.end()
        quote = ""
        escaped = False
        while index < len(text) and depth:
            char = text[index]
            if quote:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == quote:
                    quote = ""
            elif char in ("'", '"'):
                quote = char
            elif char == "(":
                depth += 1
            elif char == ")":
                depth -= 1
            elif char == "," and depth == 1:
                commas += 1
            index += 1
        arguments = text[call.end() : index - 1]
        yield call.group(1), 0 if not arguments.strip() else commas + 1


def test_qml_bridge_references_exist() -> None:
    known = bridge_names()
    for path in qml_files():
        for name in REFERENCE.findall(path.read_text(encoding="utf-8")):
            assert name in known, f"{path}: unknown bridge member {name}"


def test_qml_bridge_call_arities_match_slots() -> None:
    arities = slot_arities()
    for path in qml_files():
        for name, count in call_arities(path.read_text(encoding="utf-8")):
            if name not in arities:
                continue
            assert count in arities[name], (
                f"{path}: bridge.{name} called with {count} arguments, "
                f"expected {sorted(arities[name])}"
            )


def test_qml_files_compile(qml_app: QGuiApplication, qml_engine: QQmlEngine) -> None:
    for path in qml_files():
        component = QQmlComponent(qml_engine, QUrl.fromLocalFile(str(path)))
        assert not component.isError(), (
            f"{path}: {[e.toString() for e in component.errors()]}"
        )
        component.deleteLater()


def test_contract_checks_cover_all_qml_files() -> None:
    assert len(qml_files()) >= 20
