"""Click through every page off-screen: run each action, undo it, and save a
screenshot of every page. Dialogs are filled automatically.

    QT_QPA_PLATFORM=offscreen python tools/ui_smoke_test.py out_dir
"""

import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QTextEdit, QPlainTextEdit

from museum360.services import MuseumSystem
from museum360.ui import theme, common
from museum360.ui.main_window import MainWindow, PAGES
from museum360.ui.pages import artifacts as artifacts_page, time_capsule as tc_page, \
    galleries as galleries_page


def auto_exec(dialog):
    """Fill every empty text field with 'Test' and press Save."""
    for w in dialog.findChildren(QLineEdit):
        if not w.text() and w.isEnabled() and w.parent() is dialog:
            w.setText("Test 10:00" if "time" in w.placeholderText().lower() else "Test")
    for kind in (QTextEdit, QPlainTextEdit):
        for w in dialog.findChildren(kind):
            if not w.toPlainText():
                w.setPlainText("Test text")
    dialog.accept()
    if dialog.error.isVisible():
        print("   dialog error:", dialog.error.text())
    return dialog.result()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    app = QApplication(sys.argv)
    theme.load_fonts()
    app.setFont(theme.body_font(14))
    app.setStyleSheet(theme.stylesheet())
    common.FormDialog.exec = auto_exec
    for mod in (artifacts_page, tc_page, galleries_page):
        mod.confirm = lambda *a: True
    tmp = tempfile.mkdtemp()
    system = MuseumSystem(os.path.join(tmp, "museum.json"))
    win = MainWindow(system)
    win.resize(1440, 900)
    win.show()
    p = {k: win.pages[k][0] for k in win.pages}
    base = system.to_dict()
    steps = 0

    def check(label, before_hist):
        nonlocal steps
        app.processEvents()
        grew = system.history.size() - before_hist
        assert grew == 1, f"{label}: history grew by {grew} (toast: {win.toast.text()})"
        steps += 1
        print(f"ok  {label:34s} -> {system.history.peek().description}")

    def act(page_key, label, fn):
        win.show_page(page_key)
        h = system.history.size()
        fn()
        check(label, h)

    act("artifacts", "add artifact", p["artifacts"].add)
    act("artifacts", "edit artifact", p["artifacts"].edit)
    act("artifacts", "move to hall", p["artifacts"].move_to_hall)
    act("artifacts", "move to storage", p["artifacts"].move_to_storage)
    act("artifacts", "delete artifact", p["artifacts"].delete)
    act("galleries", "create hall", p["galleries"].add)
    act("galleries", "edit hall", p["galleries"].edit)
    win.show_page("galleries")
    p["galleries"].table.selectRow(0)
    free = next(t for t in p["galleries"].tiles if t.artifact is None)
    act("galleries", "place on free showcase", lambda: p["galleries"].tile_clicked(free))
    win.show_page("galleries")
    p["galleries"].table.selectRow(system.galleries.size() - 1)
    act("galleries", "remove empty hall", p["galleries"].remove)
    win.show_page("visitors")
    p["visitors"].name.setText("Smoke Tester")
    act("visitors", "register visitor", p["visitors"].register)
    act("visitors", "admit next", p["visitors"].admit)
    act("visitors", "add tour", p["visitors"].add_tour)
    act("visitors", "run next tour", p["visitors"].run_tour)
    win.show_page("restoration")
    p["restoration"].issue.setPlainText("Smoke test crack")
    act("restoration", "submit restoration", p["restoration"].submit)
    act("restoration", "start next", p["restoration"].start_next)
    act("restoration", "complete", p["restoration"].complete)
    win.show_page("storage")
    empty = next(t for t in p["storage"].tiles if t.artifact is None)
    act("storage", "store on free shelf", lambda: p["storage"].tile_clicked(empty))
    act("time_capsule", "archive story", p["time_capsule"].add)
    act("time_capsule", "delete story", p["time_capsule"].delete)

    # screenshots with the extra data on screen
    for key, *_ in PAGES:
        win.show_page(key)
        app.processEvents()
        win.grab().save(os.path.join(out, f"{key}.png"))

    # undo everything from the History page and compare with the start
    win.show_page("history")
    while system.can_undo():
        win.undo()
    app.processEvents()
    assert system.to_dict()["artifacts"] == base["artifacts"], "artifacts differ after undo"
    assert system.to_dict()["galleries"] == base["galleries"], "galleries differ after undo"
    assert system.to_dict()["storage"] == base["storage"], "storage differs after undo"
    assert system.to_dict()["visitors"] == base["visitors"], "visitors differ after undo"
    assert system.to_dict()["restoration"] == base["restoration"], "restoration differs"
    assert system.to_dict()["time_capsule"] == base["time_capsule"], "time capsule differs"
    assert system.to_dict()["tours"] == base["tours"], "tours differ after undo"
    print(f"\n{steps} actions done through the UI, all undone -> data identical to the start")
    shutil.rmtree(tmp)


if __name__ == "__main__":
    main()
