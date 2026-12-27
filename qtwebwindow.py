"""
1. use qt5 to create a fullscreen web browser
2. allow specifying url from command line
this sort of works, but does not have a way to exit in fullscreen mode.
"""
import sys
import logging
import argparse
# use QWebEngineView instead of from pyside2
# https://stackoverflow.com/questions/52709871/how-to-use-qwebengineview-in-pyqt5
import signal
from PySide2 import QtGui
from PySide2 import QtCore
from PySide2.QtCore import QUrl, QEventLoop, QTimer, Qt, SIGNAL, SLOT, Slot
from PySide2.QtWidgets import QApplication, QMainWindow
from PySide2.QtWebEngineWidgets import QWebEngineView

from urls import normalize_url
print("using PySide2")
# except ImportError:
#     from PyQt5 import Qt
#     from PyQt5.QtWidgets import QApplication
#     from PyQt5.QtCore import QUrl, pyqtSignal as SIGNAL
#     from PyQt5.QtWebEngineWidgets import QWebEngineView
#     print("using PyQt5")

class MyQtKiosk(QMainWindow):
    def __init__(self) -> None:
        super(MyQtKiosk, self).__init__()
        # self.showFullScreen()
        self.webview = QWebEngineView()
        self.setCentralWidget(self.webview)
        self.connect(SIGNAL("closeEvent(QCloseEvent)"), self.close)
        # not sure why this does not work
        # self.connect(SIGNAL("keyPressEvent(QKeyEvent)"), self.key_press_handler)
        self.connect(SIGNAL("loadFinished(bool)"), self.on_load_finished)
        # close if close key is pressed
        # self.connect(SIGNAL("keyPressEvent(QKeyEvent)"), self.key_press_handler)
        # a signal handler gets signum and frame; QMainWindow.close takes neither
        signal.signal(signal.SIGINT, lambda _signum, _frame: self.close())
        self.show()


    def keyPressEvent(self, event):
        """ override keyPressEvent to handle key events"""
        logging.info(f"keyPressEvent{event.key()}")
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def on_load_finished(self, ok):
        logging.info("on_load_finished")
    
    def load(self, url):
        self.webview.load(QUrl(url))

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', help='url to open', required=False)
    parser.add_argument('--debug', action='store_true', help='enable debug logging')
    args = parser.parse_args(argv)


    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)

    logging.info("starting")
    if not args.url:
        logging.info("no url specified, opening default")
        args.url = 'kiosk.html'

    # a bare host name gets https://, an existing file a file:// URL
    args.url = normalize_url(args.url)
    logging.info(f"url: {args.url}")

    app = QApplication(sys.argv)
    # close app when browser window is closed
    app.setQuitOnLastWindowClosed(True)
    view = MyQtKiosk()
    view.load(QUrl(args.url))
    # view.showFullScreen()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()