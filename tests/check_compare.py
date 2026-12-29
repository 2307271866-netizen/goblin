"""Run the built-in pages with Qt WebEngine, off screen and in a temporary profile."""
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def tasks(home):
    from benchmarks import measure, report, turns

    trial = report.load("exploration.json")["board"]
    cases = report.load("dialogues/protocol.json")["cases"]
    dialogs = turns.review_page(cases, {k: report.load(f"dialogues/{k}.json")
                                      for k in turns.ARM_NAMES}, turns.ARM_NAMES, "dialogues-0.2.0")
    reviews = {
        "blind": (report.blind(), 19, 4), "dialogues": (dialogs, 12, 4),
        "decisions": (report.decisions(), 9, 3), "judgment": (measure.review(), 7, 2),
        "current": (report.blind("v100"), 19, 4)
    }
    compare = (ROOT / "tests/compare.browser.js").read_text(encoding="utf8")
    blind = (ROOT / "tests/blind.browser.js").read_text(encoding="utf8")
    pages = [(ROOT / "goblin/assets/compare.html", compare, trial, {"postersChecked": 27, "textChecked": 27})]
    for name, (page, rounds, arms) in reviews.items():
        path = home / f"{name}.html"
        path.write_bytes(page.encode())
        expected = {"rounds": rounds, "arms": arms}
        pages.append((path, blind, expected, expected))
    for path, code, arg, expected in pages:
        for width in (1280, 360):
            yield path, width, code + "(" + json.dumps(arg) + ")", dict(width=width, **expected)


def check(home):
    from PySide6.QtCore import QTimer, QUrl
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWebEngineWidgets import QWebEngineView

    todo = iter(tasks(home))
    app = QApplication(["goblin-preview-test"])
    view = QWebEngineView()
    current = None

    def run():
        nonlocal current
        current = next(todo, None)
        if current is None:
            app.exit(0)
            return
        path, width = current[:2]
        print(path.name, width, end="  ", flush=True)
        view.resize(width, 840)
        view.show()
        view.load(QUrl.fromLocalFile(str(path)))

    def done(result):
        actual = json.loads(result) if result else {}
        print(actual, flush=True)
        if not current[3].items() <= actual.items():
            app.exit(1)
            return
        QTimer.singleShot(20, run)

    def loaded(ok):
        if ok:
            QTimer.singleShot(160, lambda: view.page().runJavaScript(current[2], done))
        else:
            app.exit(1)

    view.loadFinished.connect(loaded)
    QTimer.singleShot(45000, lambda: app.exit(2))
    QTimer.singleShot(0, run)
    code = app.exec()
    view.close()
    return code


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="goblin-view-") as profile:
        os.environ.update(HOME=profile, USERPROFILE=profile, APPDATA=profile, LOCALAPPDATA=profile,
                          QT_QPA_PLATFORM="offscreen", QT_OPENGL="software")
        sys.exit(check(Path(profile)))
