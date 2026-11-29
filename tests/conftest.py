import os
import sys
from collections.abc import Iterator
from typing import cast

import pytest
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtQml import QQmlEngine

from monobrowser import utils


@pytest.fixture(scope="session")
def qml_app() -> Iterator[QGuiApplication]:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = cast(QGuiApplication | None, QGuiApplication.instance())
    if app is None:
        app = QGuiApplication(sys.argv)
    yield app


@pytest.fixture(scope="session")
def qml_engine(qml_app: QGuiApplication) -> QQmlEngine:
    engine = QQmlEngine()
    engine.addImportPath(str(utils.qml_path("")))
    return engine
