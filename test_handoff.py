"""Drive the real Qt update dialog and event loop without touching the network."""

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

with tempfile.TemporaryDirectory() as d:
    os.environ["APPDATA"] = d
    import desktop as ui

    app = ui.QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w = ui.Studio()
    w.show()
    w.check = lambda *_: None
    w.hide_on_close.setChecked(True)
    w.quit_action.setEnabled(True)
    setup = Path(d) / "installer.exe"
    prompts = []
    launches = []

    def respond():
        dialog = app.activeModalWidget()
        assert isinstance(dialog, ui.QMessageBox)
        next(
            b
            for b in dialog.buttons()
            if dialog.buttonRole(b) == ui.QMessageBox.AcceptRole
        ).click()

    def attempt():
        ui.QTimer.singleShot(50, respond)
        w.offer("v9.0.0")

    def blocked(*args):
        prompts.append(args[2])
        return ui.QMessageBox.Yes

    def launch(path):
        launches.append(path)

    with (
        patch.object(ui.updater, "fetch_installer", return_value=setup),
        patch.object(ui.updater, "install", launch),
        patch.object(ui.QMessageBox, "question", blocked),
    ):
        ui.QTimer.singleShot(20, attempt)
        ui.QTimer.singleShot(4000, lambda: app.exit(9))
        result = app.exec()
    assert not prompts, prompts
    assert launches == [setup] and not w.updating and w.exiting and result == 0, (
        launches,
        result,
    )
    print("Confirmed update exits cleanly without a cancellation dialog")
