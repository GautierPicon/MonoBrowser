import os
import signal
import sys

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QGuiApplication, QIcon
from PyQt6.QtQml import QQmlApplicationEngine
from PyQt6.QtWebEngineQuick import QQuickWebEngineProfile

from monobrowser.adblock import AdblockInterceptor
from monobrowser.bridge import Bridge
from monobrowser.titlebar import attach
from monobrowser.utils import ICON_PATH, get_version, is_bundled, qml_path

QML_DIR = qml_path("")


def main():
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    os.environ.setdefault("QTWEBENGINE_UI_DELEGATE_MODULE", "MonoBrowserWebEngine")

    app = QGuiApplication(sys.argv)
    app.setApplicationName("MonoBrowser")
    app.setApplicationVersion(get_version())
    if not is_bundled():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    profile = QQuickWebEngineProfile.defaultProfile()
    profile.setPersistentPermissionsPolicy(
        QQuickWebEngineProfile.PersistentPermissionsPolicy.AskEveryTime
    )
    interceptor = AdblockInterceptor(app)
    profile.setUrlRequestInterceptor(interceptor)

    signalWakeup = QTimer()
    signalWakeup.timeout.connect(lambda: None)
    signalWakeup.start(200)

    def handleSigint(*_):
        signalWakeup.stop()
        app.quit()

    signal.signal(signal.SIGINT, handleSigint)

    engine = QQmlApplicationEngine()
    engine.warnings.connect(
        lambda errors: print("QML warnings:", errors, file=sys.stderr)
    )
    engine.addImportPath(str(QML_DIR))
    bridge = Bridge()
    bridge.setPrivateProfileInterceptor(interceptor)
    engine.setInitialProperties({"bridge": bridge})

    main_qml = qml_path("Main.qml")
    if not main_qml.exists():
        print(f"missing QML entrypoint: {main_qml}", file=sys.stderr)
        sys.exit(1)

    engine.load(QUrl.fromLocalFile(str(main_qml)))
    if not engine.rootObjects():
        print(f"failed to load {main_qml}", file=sys.stderr)
        sys.exit(1)

    engine.rootObjects()[0].setProperty("bridge", bridge)
    attach(engine.rootObjects()[0])

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
