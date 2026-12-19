"""Render the main window off-screen to PNG files (for checking the layout).

    QT_QPA_PLATFORM=offscreen python tools/screenshot.py out_dir [width height]
"""

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication

from museum360.services import MuseumSystem
from museum360.ui import theme
from museum360.ui.main_window import MainWindow, PAGES


def main():
    out = sys.argv[1]
    w, h = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1440, 900)
    os.makedirs(out, exist_ok=True)
    app = QApplication(sys.argv)
    theme.load_fonts()
    app.setFont(theme.body_font(14))
    app.setStyleSheet(theme.stylesheet())
    tmp = tempfile.mkdtemp()
    system = MuseumSystem(os.path.join(tmp, "museum.json"))
    win = MainWindow(system)
    win.resize(w, h)
    win.show()
    keys = sys.argv[4].split(",") if len(sys.argv) > 4 else [p[0] for p in PAGES]
    for key in keys:
        win.show_page(key)
        app.processEvents()
        win.grab().save(os.path.join(out, f"{key}_{w}x{h}.png"))
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
