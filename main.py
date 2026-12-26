import os
import sys

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QApplication

from config import settings
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(settings.APP_NAME)
    window = MainWindow()
    window.show()
    window.start()
    code = app.exec()
    if not QThreadPool.globalInstance().waitForDone(2000):
        os._exit(code)  # do not hang on a slow network request
    sys.exit(code)


if __name__ == "__main__":
    main()
